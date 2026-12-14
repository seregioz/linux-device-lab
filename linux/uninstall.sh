#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Execute com sudo.' >&2; exit 2; }
systemctl disable --now linux-device-lab.service linux-device-lab-demo.service || true
rm -f /etc/systemd/system/linux-device-lab.service /etc/systemd/system/linux-device-lab-demo.service /etc/sudoers.d/linux-device-lab-demo
systemctl daemon-reload
echo 'Serviços e permissão de reinício removidos. Dados preservados em /opt/linux-device-lab.'
