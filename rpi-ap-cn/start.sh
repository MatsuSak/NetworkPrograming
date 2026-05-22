#!/usr/bin/env bash
# AP-CN: サービス起動
set -euo pipefail

echo "=== Starting AP-CN services ==="

# wlan0 の rfkill ソフトブロックを解除
sudo rfkill unblock wlan || true

# wlan0 に固定 IP を付与（再起動後やデバイス再認識時にも安全）
sudo systemctl restart ap-cn-net.service

# DHCP + DNS
sudo systemctl restart dnsmasq

# Wi-Fi AP
sudo systemctl restart hostapd

echo "=== AP-CN running ==="
echo "Connect your PC to the group Wi-Fi, then:"
echo "  ping <教員指示の AP-P アドレス>   # reach AP-P"
echo "  traceroute 8.8.8.8               # check routing"
