#!/usr/bin/env bash
# AP-CN: NAPT wlan0 (downstream from PCs) → eth0 (upstream to AP-P)
set -euo pipefail

sudo nft flush ruleset

sudo nft add table ip nat
sudo nft add chain ip nat postrouting '{ type nat hook postrouting priority 100; policy accept; }'
sudo nft add rule ip nat postrouting oifname "eth0" masquerade

sudo nft add table ip filter
sudo nft add chain ip filter forward '{ type filter hook forward priority 0; policy drop; }'
sudo nft add rule ip filter forward iifname "wlan0" oifname "eth0" accept
sudo nft add rule ip filter forward iifname "eth0" oifname "wlan0" ct state related,established accept

echo "nftables rules applied (AP-CN: wlan0 ↔ eth0)"
