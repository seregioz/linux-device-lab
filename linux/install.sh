#!/usr/bin/env bash
# Ubuntu/systemd x86_64 installer. Build dependencies before switching services.
set -Eeuo pipefail
NODE_VERSION=24.24.0
ROOT=/opt/linux-device-lab
SOURCE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
if [[ $EUID -ne 0 || $# -ne 2 || $1 != --user ]]; then
  echo "Uso: sudo bash linux/install.sh --user USUARIO_LINUX" >&2; exit 2
fi
LAB_USER=$2
[[ $LAB_USER =~ ^[a-z_][a-z0-9_-]*$ ]] || { echo 'Usuário inválido.' >&2; exit 2; }
id "$LAB_USER" >/dev/null
[[ $(id -u "$LAB_USER") -ne 0 ]] || { echo 'Escolha um usuário de serviço que não seja root.' >&2; exit 2; }
LAB_GROUP=$(id -gn "$LAB_USER")
[[ $(uname -m) == x86_64 ]] || { echo 'Esta versão foi preparada para x86_64.' >&2; exit 2; }
for tool in python3 curl tar sha256sum systemctl runuser visudo flock; do
  command -v "$tool" >/dev/null || { echo "Requisito ausente: $tool" >&2; exit 2; }
done
[[ -f "$SOURCE/node-red/package-lock.json" ]] || { echo 'package-lock.json ausente.' >&2; exit 2; }
[[ -f "$SOURCE/VERSION" ]] || { echo 'VERSION ausente.' >&2; exit 2; }
exec 9>/run/lock/linux-device-lab-install.lock
flock -n 9 || { echo 'Outra instalação está em andamento.' >&2; exit 1; }
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
BACKUP=/var/backups/linux-device-lab/install-$STAMP
mkdir -p "$BACKUP"
for item in /etc/systemd/system/linux-device-lab.service /etc/systemd/system/linux-device-lab-demo.service /etc/sudoers.d/linux-device-lab-demo; do
  [[ ! -f $item ]] || cp --parents "$item" "$BACKUP"
done
if [[ -d $ROOT ]]; then
  tar --exclude=runtime --exclude=state/node-red/node_modules -czf "$BACKUP/previous.tgz" -C "$ROOT" .
fi
STAGE=$(mktemp -d /var/tmp/linux-device-lab.XXXXXX)
trap 'rm -rf -- "$STAGE"' EXIT
SWITCHED=0
WAS_ACTIVE=$(systemctl is-active linux-device-lab.service || true)
DEMO_WAS_ACTIVE=$(systemctl is-active linux-device-lab-demo.service || true)
WAS_ENABLED=$(systemctl is-enabled linux-device-lab.service 2>/dev/null || true)
DEMO_WAS_ENABLED=$(systemctl is-enabled linux-device-lab-demo.service 2>/dev/null || true)
rollback() {
  local result=$?
  trap - ERR
  if [[ $SWITCHED == 1 ]]; then
    echo "Restaurando instalação anterior a partir de $BACKUP…" >&2
    systemctl stop linux-device-lab.service linux-device-lab-demo.service 2>/dev/null || true
    if [[ -f $BACKUP/previous.tgz ]]; then tar --exclude=./state -xzf "$BACKUP/previous.tgz" -C "$ROOT"; fi
    for item in /etc/systemd/system/linux-device-lab.service /etc/systemd/system/linux-device-lab-demo.service /etc/sudoers.d/linux-device-lab-demo; do
      if [[ -f $BACKUP$item ]]; then cp "$BACKUP$item" "$item"; else rm -f "$item"; fi
    done
    if [[ -n $PREVIOUS ]]; then ln -sfn "$PREVIOUS" "$ROOT/runtime/current"; else rm -f "$ROOT/runtime/current"; fi
    systemctl daemon-reload
    if [[ $WAS_ENABLED == enabled ]]; then systemctl enable linux-device-lab.service; else systemctl disable linux-device-lab.service 2>/dev/null || true; fi
    if [[ $DEMO_WAS_ENABLED == enabled ]]; then systemctl enable linux-device-lab-demo.service; else systemctl disable linux-device-lab-demo.service 2>/dev/null || true; fi
    [[ $WAS_ACTIVE != active ]] || systemctl start linux-device-lab.service
    [[ $DEMO_WAS_ACTIVE != active ]] || systemctl start linux-device-lab-demo.service
  fi
  exit "$result"
}
trap rollback ERR
chmod 755 "$STAGE"
ARCHIVE=node-v$NODE_VERSION-linux-x64.tar.xz
echo 'Baixando runtime independente e verificando SHA-256…'
curl --fail --location --silent --show-error --max-time 180 "https://nodejs.org/dist/v$NODE_VERSION/$ARCHIVE" -o "$STAGE/$ARCHIVE"
curl --fail --location --silent --show-error --max-time 30 "https://nodejs.org/dist/v$NODE_VERSION/SHASUMS256.txt" -o "$STAGE/SHASUMS256.txt"
(cd "$STAGE"; awk -v f="$ARCHIVE" '$2==f {print}' SHASUMS256.txt > selected.sha256; [[ -s selected.sha256 ]]; sha256sum -c selected.sha256)
mkdir "$STAGE/node" "$STAGE/nodered"
tar -xJf "$STAGE/$ARCHIVE" -C "$STAGE/node" --strip-components=1
cp "$SOURCE/node-red/package.json" "$SOURCE/node-red/package-lock.json" "$STAGE/nodered/"
chown -R "$LAB_USER:$LAB_GROUP" "$STAGE/nodered"
echo 'Instalando dependências fixadas no lockfile…'
runuser -u "$LAB_USER" -- env "PATH=$STAGE/node/bin:$PATH" npm ci --prefix "$STAGE/nodered" --omit=dev --ignore-scripts --no-audit --no-fund
"$STAGE/node/bin/node" --version
test -f "$STAGE/nodered/node_modules/node-red/red.js"
mkdir -p "$ROOT/runtime" "$ROOT/linux" "$ROOT/node-red" "$ROOT/state"
RUNTIME=$ROOT/runtime/$STAMP
mkdir "$RUNTIME"
mv "$STAGE/node" "$RUNTIME/node"
mv "$STAGE/nodered" "$RUNTIME/nodered"
# Prepare all files before briefly stopping only the laboratory services.
cat > "$STAGE/lab.service" <<EOF
[Unit]
Description=Linux Device Lab - isolated diagnostics
After=network.target
[Service]
Type=simple
User=$LAB_USER
Group=$LAB_GROUP
WorkingDirectory=$ROOT
ExecStart=$ROOT/runtime/current/node/bin/node $ROOT/runtime/current/nodered/node_modules/node-red/red.js --settings $ROOT/node-red/settings.js
Restart=on-failure
RestartSec=5
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=$ROOT/state
[Install]
WantedBy=multi-user.target
EOF
sed -e "s/^User=.*/User=$LAB_USER/" -e "s/^Group=.*/Group=$LAB_GROUP/" "$SOURCE/linux/systemd/linux-device-lab-demo.service" > "$STAGE/demo.service"
printf '%s ALL=(root) NOPASSWD: /usr/bin/systemctl restart linux-device-lab-demo.service\n' "$LAB_USER" > "$STAGE/demo.sudoers"
visudo -cf "$STAGE/demo.sudoers"
PREVIOUS=$(readlink "$ROOT/runtime/current" || true)
printf '%s\n' "$PREVIOUS" > "$BACKUP/previous-runtime.txt"
systemctl stop linux-device-lab.service linux-device-lab-demo.service 2>/dev/null || true
SWITCHED=1
for file in diagnostics.py demo.py service_action.py read_state.py; do
  install -o root -g root -m 0644 "$SOURCE/linux/$file" "$ROOT/linux/$file"
done
install -o root -g root -m 0644 "$SOURCE/node-red/settings.js" "$ROOT/node-red/settings.js"
install -o root -g root -m 0644 "$SOURCE/node-red/flows.json" "$ROOT/node-red/flows.json"
install -o root -g root -m 0644 "$SOURCE/VERSION" "$ROOT/VERSION"
install -o root -g root -m 0644 "$STAGE/lab.service" /etc/systemd/system/linux-device-lab.service
install -o root -g root -m 0644 "$STAGE/demo.service" /etc/systemd/system/linux-device-lab-demo.service
install -o root -g root -m 0440 "$STAGE/demo.sudoers" /etc/sudoers.d/linux-device-lab-demo
chown -R root:root "$RUNTIME"
chown root:root "$ROOT" "$ROOT/linux" "$ROOT/node-red" "$ROOT/runtime"
chown -R "$LAB_USER:$LAB_GROUP" "$ROOT/state"
chmod 0750 "$ROOT/state"
ln -sfn "$RUNTIME" "$ROOT/runtime/current"
systemctl daemon-reload
VALIDATE_AFTER=$(date +%s.%N)
systemctl enable --now linux-device-lab-demo.service linux-device-lab.service
echo 'Aguardando uma coleta nova do runtime instalado…'
for attempt in {1..20}; do
  if systemctl is-active --quiet linux-device-lab.service && python3 - "$ROOT/state/latest.json" "$VALIDATE_AFTER" 2>/dev/null <<'PY'
import json, pathlib, sys, time
p=pathlib.Path(sys.argv[1])
assert p.exists() and p.stat().st_mtime >= float(sys.argv[2]) and time.time()-p.stat().st_mtime < 10
assert json.loads(p.read_text())['lab_service']=='active'
PY
  then
    echo "Instalação validada. Backup: $BACKUP"
    exit 0
  fi
  sleep 1
done
echo "Falha na validação. Consulte journalctl -u linux-device-lab e o backup em $BACKUP." >&2
false
