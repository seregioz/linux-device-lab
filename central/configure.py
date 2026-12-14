#!/usr/bin/env python3
"""Interactive configuration. Stores private data outside the source tree."""
import argparse
import base64
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import socket

import paramiko


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--directory', type=Path, default=Path.home() / '.linux-device-lab')
    parser.add_argument('--ssh-key', type=Path, help='Existing SSH private key; otherwise prompt for password')
    parser.add_argument('--ssh-port', type=int, default=22)
    parser.add_argument('--device-id', default='lab-01')
    args = parser.parse_args()
    if not 1 <= args.ssh_port <= 65535:
        raise SystemExit('Porta SSH inválida.')
    key_file = args.ssh_key.expanduser().resolve() if args.ssh_key else None
    if key_file and not key_file.is_file():
        raise SystemExit('Chave SSH não encontrada.')
    folder = args.directory.expanduser().resolve()
    source = Path(__file__).resolve().parent.parent
    try:
        folder.relative_to(source)
        inside_source = True
    except ValueError:
        inside_source = False
    if inside_source:
        raise SystemExit('Escolha um diretório privado fora da pasta do projeto.')
    if (folder / 'config.private.json').exists():
        raise SystemExit('Configuração já existe. Escolha outro diretório ou faça backup antes de substituir.')
    host = input('IP ou hostname do Linux: ').strip()
    user = input('Usuário SSH do Linux: ').strip()
    ssh_password = None if key_file else getpass.getpass('Senha SSH (armazenada no arquivo privado local): ')
    panel_user = input('Usuário do painel [admin]: ').strip() or 'admin'
    if not re.fullmatch(r'[A-Za-z0-9_.@-]{1,64}', panel_user):
        raise SystemExit('Use até 64 letras, números ou os caracteres _.@- no usuário do painel.')
    password = getpass.getpass('Crie a senha do painel (mínimo 12 caracteres): ')
    if len(password) < 12 or password != getpass.getpass('Repita a senha do painel: '):
        raise SystemExit('Senha curta ou confirmação diferente.')
    with socket.create_connection((host, args.ssh_port), timeout=8) as sock:
        transport = paramiko.Transport(sock)
        try:
            transport.start_client(timeout=8)
            key = transport.get_remote_server_key()
        finally:
            transport.close()
    fingerprint = 'SHA256:' + base64.b64encode(hashlib.sha256(key.asbytes()).digest()).decode().rstrip('=')
    print('Chave do equipamento:', fingerprint)
    print('Compare com a chave SSH do equipamento por um canal confiável.')
    if input('Confirmar esta chave? Digite SIM: ').strip() != 'SIM':
        raise SystemExit('Nenhuma configuração foi salva.')
    folder.mkdir(parents=True, exist_ok=True)
    if os.name != 'nt':
        folder.chmod(0o700)
    hosts = paramiko.HostKeys()
    hosts.add(host if args.ssh_port == 22 else '[' + host + ']:' + str(args.ssh_port), key.get_name(), key)
    hosts.save(str(folder / 'known_hosts'))
    client = paramiko.SSHClient()
    client.load_host_keys(str(folder / 'known_hosts'))
    try:
        client.connect(host, port=args.ssh_port, username=user, password=ssh_password, key_filename=str(key_file) if key_file else None, timeout=8,
                       look_for_keys=False, allow_agent=False)
        _, stdout, _ = client.exec_command('test -f /opt/linux-device-lab/state/latest.json', timeout=8)
        if stdout.channel.recv_exit_status() != 0:
            raise SystemExit('SSH funcionou, mas a coleta não existe. Instale e valide o componente Linux primeiro.')
    finally:
        client.close()
    salt = os.urandom(16)
    config = {'device_id': args.device_id, 'device_host': host, 'ssh_port': args.ssh_port, 'ssh_user': user,
              'known_hosts': str(folder / 'known_hosts'), 'username': panel_user,
              'salt': salt.hex(), 'password_hash': hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 250000).hex(), 'port': 8765}
    if key_file:
        config['ssh_key'] = str(key_file)
    else:
        config['ssh_password'] = ssh_password
    target = folder / 'config.private.json'
    with target.open('x', encoding='utf-8') as stream:
        json.dump(config, stream, indent=2)
    if os.name != 'nt':
        target.chmod(0o600)
    print('Configuração salva em:', target)
    print('Inicie: python central/server.py --config "' + str(target) + '"')
    print('Abra http://127.0.0.1:8765 no mesmo computador.')


if __name__ == '__main__':
    main()
