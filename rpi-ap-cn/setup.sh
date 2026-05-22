#!/usr/bin/env bash
# AP-CN (子RPi) セットアップスクリプト
# Raspberry Pi OS Bookworm (Debian 12) 対応
# Usage: bash setup.sh <N> [AP_P_IP]
#   N:       グループ番号 (1-10)
#   AP_P_IP: AP-P の IP アドレス (デフォルト: 10.0.0.1)
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "Usage: bash setup.sh <N> [AP_P_IP]"
    echo "  N:       group number (1-10)"
    echo "  AP_P_IP: AP-P IP address (default: 10.0.0.1)"
    exit 1
fi

N="$1"
AP_P_IP="${2:-10.0.0.1}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== AP-CN Setup (Group $N) ==="

# ── 1. パッケージ導入 ──────────────────────────────────────
sudo apt-get update
sudo apt-get install -y \
    hostapd \
    dnsmasq \
    nftables

# ── 2. テンプレートから設定生成 ─────────────────────────────
sed "s/{{N}}/$N/g" "$SCRIPT_DIR/configs/hostapd.conf.template" \
    | sudo tee /etc/hostapd/hostapd.conf > /dev/null

sed "s/{{N}}/$N/g" "$SCRIPT_DIR/configs/dnsmasq.conf.template" \
    | sudo tee /etc/dnsmasq.d/ap-cn.conf > /dev/null

sudo cp "$SCRIPT_DIR/configs/sysctl.conf" /etc/sysctl.d/99-ap-cn.conf
sudo sysctl --system

# ── 3. wlan0 を NetworkManager 管理外にする ────────────────
# hostapd が wlan0 を直接制御するため NM から除外
sudo tee /etc/NetworkManager/conf.d/unmanaged-wlan0.conf > /dev/null <<EOF
[keyfile]
unmanaged-devices=interface-name:wlan0
EOF
sudo systemctl reload NetworkManager

# wlan0 の rfkill ソフトブロックを解除（country_code 未設定時にブロックされる）
sudo rfkill unblock wlan || true

# ── 4. 起動時に wlan0 へ固定IPを付与する systemd サービス ───
# wlan0 は unmanaged のため NM では IP を付与できない
sudo tee /etc/systemd/system/ap-cn-net.service > /dev/null <<EOF
[Unit]
Description=AP-CN wlan0 static IP
BindsTo=sys-subsystem-net-devices-wlan0.device
After=sys-subsystem-net-devices-wlan0.device
Before=hostapd.service dnsmasq.service

[Service]
Type=oneshot
ExecStart=/usr/sbin/ip link set wlan0 up
ExecStart=/usr/sbin/ip addr flush dev wlan0
ExecStart=/usr/sbin/ip addr add 192.168.${N}.1/24 dev wlan0
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF

# ── 5. nftables ルール適用 ────────────────────────────────
chmod +x "$SCRIPT_DIR/configs/nftables-rules.sh"
bash "$SCRIPT_DIR/configs/nftables-rules.sh"
sudo nft list ruleset | sudo tee /etc/nftables.conf > /dev/null
sudo systemctl enable nftables

# ── 6. サービス有効化 ─────────────────────────────────────
sudo systemctl daemon-reload
sudo systemctl enable ap-cn-net.service
sudo systemctl unmask hostapd
sudo systemctl enable hostapd
sudo systemctl enable dnsmasq

chmod +x "$SCRIPT_DIR/start.sh"

echo "=== AP-CN (Group $N) Setup Complete ==="
echo "  SSID: group-$N"
echo "  Subnet: 192.168.$N.0/24"
echo "  Gateway (wlan0): 192.168.$N.1"
echo "  Upstream (eth0): DHCP via AP-P"
echo "Run ./start.sh to start services."
