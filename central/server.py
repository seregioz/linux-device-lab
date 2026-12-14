#!/usr/bin/env python3
"""Local lab console. Credentials supplied through an external private config."""
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import hmac
import json
from pathlib import Path
import secrets
import shlex
import re
import threading
import time

import paramiko

ROOT = Path(__file__).parent
SESSIONS = {}
ATTEMPTS = deque()
GUARD = threading.Lock()
SSH_LOCK = threading.Lock()
POOL = ThreadPoolExecutor(max_workers=1)
CACHE = {'data': None, 'error': None, 'checked_at': None, 'collecting': False}
JOB = None
CONFIG = {}


def ssh(command):
    client = paramiko.SSHClient()
    client.load_host_keys(CONFIG['known_hosts'])
    client.set_missing_host_key_policy(paramiko.RejectPolicy())
    try:
        client.connect(CONFIG['device_host'], port=CONFIG.get('ssh_port', 22), username=CONFIG['ssh_user'],
                       password=CONFIG.get('ssh_password'), key_filename=CONFIG.get('ssh_key'), look_for_keys=False,
                       allow_agent=False, timeout=8, banner_timeout=8, auth_timeout=8)
        _, stdout, stderr = client.exec_command(command, timeout=35)
        output = stdout.read(262144).decode('utf-8')
        stderr.read(8192)
        status = stdout.channel.recv_exit_status()
        if status:
            raise RuntimeError('A execução remota falhou (código %s).' % status)
        return json.loads(output)
    finally:
        client.close()


def request_refresh():
    with GUARD:
        if CACHE['collecting']:
            return False
        CACHE['collecting'] = True
    POOL.submit(refresh)
    return True


def refresh():
    try:
        with SSH_LOCK:
            data = ssh('python3 /opt/linux-device-lab/linux/read_state.py')
        with GUARD:
            CACHE.update(data=data, error=None, checked_at=time.time())
    except Exception:
        with GUARD:
            CACHE.update(error='Não foi possível consultar o equipamento. Confira rede, SSH e serviço local.', checked_at=time.time())
    finally:
        with GUARD:
            CACHE['collecting'] = False


def action_worker(action, actor, job_id):
    global JOB
    try:
        with SSH_LOCK:
            result = ssh('python3 /opt/linux-device-lab/linux/service_action.py ' + action + ' --actor ' + shlex.quote(actor))
        with GUARD:
            JOB = {'id': job_id, 'state': 'completed', 'action': action, 'actor': actor, 'result': result}
    except Exception:
        with GUARD:
            JOB = {'id': job_id, 'state': 'failed', 'action': action, 'actor': actor,
                   'error': 'A ação não pôde ser confirmada. Consulte o estado antes de repetir.'}
    request_refresh()


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, format, *args):
        pass  # Do not write authentication bodies or session tokens to logs.

    def reply(self, code, body, content_type='application/json; charset=utf-8', cookie=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Content-Length', str(len(body)))
        if cookie:
            self.send_header('Set-Cookie', cookie)
        self.end_headers()
        self.wfile.write(body)

    def session(self):
        jar = cookies.SimpleCookie()
        try:
            jar.load(self.headers.get('Cookie', ''))
            token = jar['lab_session'].value if 'lab_session' in jar else ''
        except cookies.CookieError:
            return None
        with GUARD:
            value = SESSIONS.get(token)
            if value and value['expires'] > time.time():
                return value
            SESSIONS.pop(token, None)
        return None

    def do_GET(self):
        if self.path in ['/', '/app.js', '/style.css']:
            name = {'/': 'index.html', '/app.js': 'app.js', '/style.css': 'style.css'}[self.path]
            kind = {'index.html': 'text/html', 'app.js': 'text/javascript', 'style.css': 'text/css'}[name]
            return self.reply(200, (ROOT / name).read_bytes(), kind + '; charset=utf-8')
        session = self.session()
        if not session:
            return self.reply(401, {'error': 'Entre para acessar o laboratório.'})
        if self.path == '/api/session':
            return self.reply(200, {'username': session['user'], 'csrf': session['csrf']})
        if self.path == '/api/state':
            with GUARD:
                state = dict(CACHE)
                state.update(job=JOB, device={'id': CONFIG.get('device_id', 'lab-01'), 'host': CONFIG['device_host']})
            return self.reply(200, state)
        return self.reply(404, {'error': 'Recurso não encontrado.'})

    def do_POST(self):
        global JOB
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 2048:
                raise ValueError()
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise ValueError()
        except (ValueError, UnicodeDecodeError):
            return self.reply(400, {'error': 'Solicitação inválida.'})
        if self.headers.get('Origin') != CONFIG['origin']:
            return self.reply(403, {'error': 'Origem não autorizada.'})
        if self.path == '/api/login':
            with GUARD:
                now = time.time()
                while ATTEMPTS and ATTEMPTS[0] < now - 60:
                    ATTEMPTS.popleft()
                if len(ATTEMPTS) >= 10:
                    return self.reply(429, {'error': 'Aguarde um minuto antes de tentar novamente.'})
                ATTEMPTS.append(now)
            password = body.get('password', '')
            if not isinstance(password, str) or len(password) > 256:
                return self.reply(400, {'error': 'Credencial inválida.'})
            digest = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(CONFIG['salt']), 250000).hex()
            if body.get('username') != CONFIG['username'] or not hmac.compare_digest(digest, CONFIG['password_hash']):
                return self.reply(401, {'error': 'Usuário ou senha incorretos.'})
            token = secrets.token_urlsafe(32)
            with GUARD:
                for old in [key for key, value in SESSIONS.items() if value['expires'] <= time.time()]:
                    del SESSIONS[old]
                SESSIONS[token] = {'user': CONFIG['username'], 'csrf': secrets.token_urlsafe(24), 'expires': time.time() + 8 * 3600}
            return self.reply(200, {'ok': True}, cookie='lab_session=' + token + '; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800')
        session = self.session()
        if not session:
            return self.reply(401, {'error': 'Sua sessão terminou. Entre novamente.'})
        if not hmac.compare_digest(self.headers.get('X-CSRF-Token', '').encode('utf-8'), session['csrf'].encode('utf-8')):
            return self.reply(403, {'error': 'Solicitação não autorizada.'})
        if self.path == '/api/logout':
            jar = cookies.SimpleCookie(self.headers.get('Cookie', ''))
            with GUARD:
                SESSIONS.pop(jar['lab_session'].value, None)
            return self.reply(200, {'ok': True}, cookie='lab_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0')
        if self.path == '/api/refresh':
            request_refresh()
            return self.reply(202, {'ok': True})
        if self.path == '/api/action':
            action = body.get('action')
            if action not in ['status', 'restart']:
                return self.reply(400, {'error': 'Ação não permitida.'})
            with GUARD:
                if JOB and JOB['state'] == 'running':
                    return self.reply(409, {'error': 'Aguarde a ação em andamento.'})
                job_id = secrets.token_hex(12)
                JOB = {'id': job_id, 'state': 'running', 'actor': session['user'], 'action': action}
            POOL.submit(action_worker, action, session['user'], job_id)
            return self.reply(202, {'id': job_id})
        return self.reply(404, {'error': 'Recurso não encontrado.'})


def load_config(path):
    config = json.loads(path.read_text(encoding='utf-8'))
    for key in ['device_host', 'ssh_user', 'known_hosts', 'username', 'salt', 'password_hash']:
        if not isinstance(config.get(key), str) or not config[key]:
            raise ValueError('Missing or invalid configuration field: ' + key)
    if not re.fullmatch(r'[A-Za-z0-9_.@-]{1,64}', config['username']):
        raise ValueError('Invalid panel username')
    if not re.fullmatch(r'[0-9a-f]{32}', config['salt']) or not re.fullmatch(r'[0-9a-f]{64}', config['password_hash']):
        raise ValueError('Invalid password hash configuration')
    for key, default in [('port', 8765), ('ssh_port', 22)]:
        if type(config.get(key, default)) is not int or not 1 <= config.get(key, default) <= 65535:
            raise ValueError('Invalid port: ' + key)
    if not config.get('ssh_key') and not config.get('ssh_password'):
        raise ValueError('Provide ssh_key or ssh_password')
    return config


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, required=True)
    args = parser.parse_args()
    CONFIG.update(load_config(args.config))
    port = CONFIG.get('port', 8765)
    CONFIG['origin'] = 'http://127.0.0.1:' + str(port)
    request_refresh()
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
