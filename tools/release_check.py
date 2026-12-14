#!/usr/bin/env python3
"""Publication checks for the source tree, not an exhaustive security audit."""
import ast
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
DIRECTORIES = ['central', 'linux', 'node-red', 'docs', 'tools', 'tests', '.github']
ROOT_FILES = ['README.md', 'LICENSE', 'NOTICE', 'SECURITY.md', 'CONTRIBUTING.md', 'CHANGELOG.md', 'VERSION', '.gitignore', '.gitattributes']


def source_files():
    files = [ROOT / name for name in ROOT_FILES]
    for directory in DIRECTORIES:
        files.extend(path for path in (ROOT / directory).rglob('*')
                     if path.is_file() and '__pycache__' not in path.parts
                     and path.suffix not in ['.pyc', '.pyo'])
    return sorted(set(files))


def check():
    errors = []
    for path in source_files():
        if not path.is_file():
            errors.append('Missing: ' + str(path.relative_to(ROOT)))
            continue
        relative = path.relative_to(ROOT)
        if path.is_symlink():
            errors.append('Source symlink rejected: ' + str(relative))
        if path.name.endswith('.private.json') or path.name in ['known_hosts', '.env'] or path.suffix in ['.pem', '.key']:
            errors.append('Private file: ' + str(relative))
        if path.suffix == '.png':
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except UnicodeError:
            errors.append('Non-UTF8 source: ' + str(relative))
            continue
        if path.suffix == '.py':
            try:
                ast.parse(text)
            except SyntaxError:
                errors.append('Python syntax: ' + str(relative))
        if path.suffix == '.json':
            try:
                json.loads(text)
            except ValueError:
                errors.append('JSON syntax: ' + str(relative))
        if re.search(r'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----', text):
            errors.append('Private key content: ' + str(relative))
        if re.search(r'\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', text):
            errors.append('Internal address: ' + str(relative))
        if path.suffix == '.md':
            for target in re.findall(r'\]\(([^)]+)\)', text):
                if '://' not in target and not target.startswith('#'):
                    if not (path.parent / target.split('#')[0]).exists():
                        errors.append('Broken local link in ' + str(relative) + ': ' + target)
    lock = json.loads((ROOT / 'node-red/package-lock.json').read_text())
    package = json.loads((ROOT / 'node-red/package.json').read_text())
    if package['dependencies']['node-red'] != lock['packages']['node_modules/node-red']['version']:
        errors.append('Node-RED lock mismatch')
    return errors


if __name__ == '__main__':
    problems = check()
    if problems:
        print('\n'.join(problems))
        sys.exit(1)
    print('PASS: source syntax, required files, links, private-file patterns and version lock')
