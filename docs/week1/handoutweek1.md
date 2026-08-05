# Week 1: 環境構築とネットワーク理解

**環境測定実験 (2026)**

---

## 本日の概要

初回は **Raspberry Pi（RPi）のセットアップ**から始めて、開発環境を一通り構築し、**センサデータが自分たちの PC まで流れてくる**ところまでを確認します。
各グループに配布された RPi を WiFi アクセスポイントとして設定し、ネットワーク構成を理解した後、テンプレートリポジトリのクローン、Docker Compose による全サービス起動、MQTT データ受信まで、この先 3 週間の土台となる環境を整えます。

> **IP アドレスについて**: 本資料のネットワーク図やコマンド例はデフォルト構成 (AP-P: `10.0.0.1`) の例です。実際の AP-P アドレスは教員の指示に従ってください。以降、本資料では以下の表記を使います。
>
> | 表記 | 意味 | デフォルト値の例 |
> |------|------|-----------------|
> | `<AP-P-IP>` | AP-P の IP アドレス | `10.0.0.1` |
> | `<AP-P-NET>` | AP-P の IP アドレスのネットワーク部（上位 3 オクテット） | `10.0.0` |

### 本日の目標

| # | 目標 | 確認方法 |
|---|------|----------|
| 1 | RPi をセットアップし、グループ用 WiFi AP として動作させる | SSID `group-N` が表示され、PC から接続できる |
| 2 | ネットワーク構成を理解する | `ping` / `traceroute` の結果を説明できる |
| 3 | テンプレートリポジトリをクローンし、環境変数を設定する | `.env` ファイルが正しく作成されている |
| 4 | Docker Compose で全サービスを起動する | `docker compose ps` で 6 サービスが `Up` |
| 5 | MQTT ブローカーからセンサデータを受信する | `mqtt-subscriber` コンテナから `test_subscribe` でリアルタイムデータを確認 |

### グループ実験の流れ

1. **実験 1** --- RPi に SSH 接続し、セットアップスクリプトでグループ用 WiFi AP を構築する
2. **実験 2** --- WiFi に接続し、`ping` / `traceroute` でネットワーク経路を調べる
3. **実験 3** --- GitHub からテンプレートリポジトリをクローンし、`.env` を設定する
4. **実験 4** --- `docker compose up -d` で 6 サービスを起動し、動作を確認する
5. **実験 5** --- `mqtt-subscriber` コンテナのテストスクリプトで MQTT ブローカーに接続し、CO2 センサデータが届くことを確認する

---

## システム全体像

本実験では、4 週間かけて CO2 センサのデータを収集・可視化・分析する Web アプリケーションの構築とそのセキュリティ評価を実施します。


## 実験上の注意

- Windows を使用することを前提としています。
- 実験内で扱う一部コマンドは一般利用すると犯罪もしくはそれに類する罰が伴う可能性があるため、使用方法のみならずその内容やリスクを把握するように努めてください。
- 本実験環境は安全にそのようなコマンドを実行できるように配慮していますが、使用に際しては十分に注意して実行してください。
- 本実験外での使用はすべて自己責任で判断するものとし、むやみに利用しないよう心掛けてください。

### アーキテクチャ

![システムアーキテクチャ](../fig/architecture-overview.drawio.svg)

### サービス一覧

| サービス | 技術 | ポート | 役割 |
|----------|------|--------|------|
| postgres | PostgreSQL 16 | 5432 | CO2 データの永続化 |
| api | FastAPI | 8000 | REST API エンドポイント |
| mqtt-subscriber | paho-mqtt | --- | MQTT メッセージを DB に保存 |
| mcp-server | mcp[cli] | 8001 | LLM 用ツールサーバ |
| dashboard | Streamlit | 8501 | Web ダッシュボード |
| ollama | Ollama (llama3.2:3b) | 11434 | LLM 推論エンジン |

---

## ネットワーク構成

![ネットワーク構成](../fig/network-physical.drawio.svg)

---

- **AP-P (親 RPi)**: MQTT ブローカー (Mosquitto) と CO2 センサ (SCD41) を搭載
- **AP-CN (子 RPi)**: 各グループ用の WiFi AP。`group-N` という SSID で接続
- **学生 PC（Windows）**: グループの WiFi に接続し、Docker コンテナ上で開発

> **重要**: AP-CN から AP-P へは NAPT (ネットワークアドレスポート変換) でルーティングされます。
> 自分の PC から AP-P の MQTT ブローカーに到達できるのは、このルーティングのおかげです。

---

## 実験 1: Raspberry Pi のセットアップ

### 本実験のネットワーク機器

前掲のネットワーク構成のうち、本実験で **各グループが構築する** のは AP-CN です。AP-P と MQTT ブローカーは教員が事前に設定済みなので、AP-CN を WiFi アクセスポイントとしてセットアップし、自分の PC が AP-P 上のセンサデータを受信できる経路を作ります。

![データパス概要](../fig/data-path-overview.drawio.svg)

### 1-1. OS のインストール

各グループに配布された RPi に Raspberry Pi OS をインストールします。

#### 必要なもの

| 物品 | 説明 |
|------|------|
| Raspberry Pi 4 または 3B+ | 各グループに 1 台配布 |
| microSD カード (16GB 以上) | OS の書き込み先 |
| SD カードリーダー | PC に microSD を接続する |
| Ethernet ケーブル | AP-P と同じスイッチに接続 |
| 電源アダプタ | RPi 本体の電源 |
| PC | 持参 |

#### Raspberry Pi Imager で OS を書き込む

1. PC に [Raspberry Pi Imager](https://www.raspberrypi.com/software/) をインストールする
2. microSD カードを PC に挿入する
3. Imager を起動し、以下を選択する

| 項目 | 選択内容 |
|------|----------|
| デバイス | Raspberry Pi 4 または 3B+ |
| OS | **Raspberry Pi OS (64-bit)** — Desktop 版でも Lite 版でもよい |
| ストレージ | 挿入した microSD カード |

4. **「設定を編集する」** をクリックし、以下を設定する

| 設定項目 | 値 | 理由 |
|---------|-----|------|
| ロケール | タイムゾーン `Asia/Tokyo` / キーボード `jp` | |
| ホスト名 | `group-N` (例: `group-1`) | グループを識別しやすくする |
| ユーザー名 | `pi` | |
| パスワード | 任意（グループで共有） | |
| WiFi | **OFF（空欄）** | WiFi は AP モードで使うため接続設定は不要 |
| SSH を有効化する | **ON**（パスワード認証を使う） | ヘッドレス（モニターなし）で操作するため |
| Raspberry Pi Connect | **OFF** | |

5. 「書き込む」を押して完了を待つ

> **なぜ SSH を有効にするのか？** RPi にモニターやキーボードを接続せず、ネットワーク経由で操作する（ヘッドレス運用）ためです。Imager の設定画面で SSH を有効にしておくと、初回起動時から SSH 接続が可能になります。

#### RPi を起動する

1. microSD カードを RPi に挿入する
2. Ethernet ケーブルをスイッチ経由で AP-P と同じネットワークに接続する
3. 電源を接続して起動する

| LED | 状態 | 意味 |
|-----|------|------|
| 赤 (PWR) | 点灯 | 電源が供給されている |
| 緑 (ACT) | 不規則に点滅 | SD カードにアクセス中（正常に起動している） |

> 初回起動時はファイルシステムの拡張などで 1〜2 分かかります。緑 LED の点滅が落ち着くまで待ってください。

### 1-2. RPi に SSH 接続する

起動した RPi に PC から SSH で接続します。

```bash
# Imager で設定したホスト名を使う場合（mDNS）
ssh pi@group-N.local

# IP アドレスを直接指定する場合（教員から指示）
ssh pi@<RPi の IP アドレス>
```

> **接続できない場合の確認事項**:
> - RPi と PC が同じネットワーク（スイッチ）に接続されているか
> - RPi の起動が完了しているか（緑 LED の点滅が落ち着いたか）
> - `ping group-N.local` で応答があるか
> - TA に相談してください

### 1-3. GitHub リポジトリから実験に必要なファイルを取得

RPi 上に実験リポジトリをクローンします。

```bash
# RPi へ git をインストール
sudo apt install -y git

# リポジトリを RPi 上にクローン
# Moodle 上の GitHub リポジトリへアクセスし、Code -> HTTPS から URL 取得
git clone -b 2026 <URL>
```

### 1-4. ネットワーク設定

先ほど取得したリポジトリ内に必要な設定ファイルとスクリプトが一通り含まれています。1-4-1 〜 1-4-6 では、WiFi AP として動作させるために `rpi-ap-cn/setup.sh` が行っている処理を順に解説します。各節で意図を理解したうえで、1-4-7 の手順でまとめて実行してください。

> **権限について**: 本節のコマンドは通常ユーザ (`pi`) のまま実行します。システム領域への書き込みやサービス制御など、管理者権限が必要なコマンドにだけ `sudo` を付けます。シェルスクリプトを丸ごと `sudo` で実行するのは避けてください（必要以上の権限を与えることになります）。

#### 1-4-1. 必要なパッケージをインストールする

SSH 接続ができたら、WiFi AP の構築に必要なパッケージをインストールします。

```bash
sudo apt-get update
sudo apt-get install -y hostapd dnsmasq nftables
```

| パッケージ | 役割 |
|-----------|------|
| **hostapd** | WiFi アクセスポイントデーモン。RPi の無線 LAN インターフェース (wlan0) を AP モードで動作させる |
| **dnsmasq** | 軽量 DHCP/DNS サーバ。WiFi 接続したクライアント PC に IP アドレスを自動配布する |
| **nftables** | Linux のパケットフィルタリング・NAT フレームワーク。iptables の後継 |

#### 1-4-2. ネットワークインターフェースを設定する

RPi には 2 つのネットワークインターフェースがあります。

![RPi インターフェース構成](../fig/rpi-interfaces.drawio.svg)

| インターフェース | 用途 | IP アドレス | 接続先 |
|----------------|------|------------|--------|
| **eth0** | 上流（有線） | AP-P の DHCP で自動取得 | AP-P (`<AP-P-IP>`) への経路 |
| **wlan0** | 下流（WiFi AP） | `192.168.N.1` (例: グループ 1 → `192.168.1.1`) | 学生 PC が接続する先 |

#### eth0（上流）

eth0 は AP-P に有線接続します。AP-P 側で dnsmasq が DHCP サーバとして動いているため、AP-CN の eth0 は **DHCP で自動的に IP アドレスを取得** します。NetworkManager のデフォルト設定（`ipv4.method auto`）がそのまま使われるため、特別な設定は不要です。

#### wlan0（下流 — WiFi AP）

wlan0 は hostapd で WiFi AP として動作させます。hostapd と NetworkManager が同時に wlan0 を操作すると競合するため、まず NetworkManager の管理対象から除外します。

```bash
sudo tee /etc/NetworkManager/conf.d/unmanaged-wlan0.conf <<EOF
[keyfile]
unmanaged-devices=interface-name:wlan0
EOF
```

> **なぜ unmanaged にするのか？** NetworkManager と hostapd が同時に wlan0 を操作すると競合が起きるためです。wlan0 の WiFi 制御は hostapd に、IP アドレス付与は systemd サービスに任せます。

wlan0 を unmanaged にしたことで NetworkManager では IP を設定できないため、起動時に固定 IP を付与する systemd サービスを用意します。`setup.sh` は以下の内容を `/etc/systemd/system/ap-cn-net.service` に書き出します（`N` はグループ番号に置換されます）。

**`/etc/systemd/system/ap-cn-net.service`** :

```ini
[Unit]
Description=AP-CN wlan0 static IP
BindsTo=sys-subsystem-net-devices-wlan0.device
After=sys-subsystem-net-devices-wlan0.device
Before=hostapd.service dnsmasq.service

[Service]
Type=oneshot
ExecStart=/usr/sbin/ip link set wlan0 up
ExecStart=/usr/sbin/ip addr flush dev wlan0
ExecStart=/usr/sbin/ip addr add 192.168.N.1/24 dev wlan0
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
```

- `BindsTo` / `After`: wlan0 デバイスが認識されてからサービスを起動する
- `Before`: hostapd や dnsmasq より先に IP を付与しておく
- `ip addr flush`: 以前の IP が残っていた場合にクリアする

#### 1-4-3. hostapd を設定する（WiFi アクセスポイント）

hostapd は RPi を WiFi アクセスポイントとして動作させるデーモンです。`setup.sh` は `configs/hostapd.conf.template` の `{{N}}` プレースホルダをグループ番号に置換し、以下の内容を `/etc/hostapd/hostapd.conf` に書き出します。
ここで設定する内容には SSID と パスワードが記載されているので、自身の PC を接続する際にはこの情報が必要となります。

**`/etc/hostapd/hostapd.conf`** :

```ini
interface=wlan0          # 使用する無線インターフェース
driver=nl80211           # Linux 標準の無線 LAN ドライバ
country_code=JP          # 無線 LAN の国コード（電波法の周波数規制に準拠）
ieee80211d=1             # 国コードに基づく規制情報を通知
ssid=group-N             # SSID（WiFi のネットワーク名）
hw_mode=g                # 2.4GHz 帯を使用（IEEE 802.11g）
channel=7                # 使用するチャンネル
wmm_enabled=0            # WMM (QoS) を無効化
macaddr_acl=0            # MAC アドレスフィルタリングなし（全端末許可）
auth_algs=1              # オープンシステム認証
ignore_broadcast_ssid=0  # SSID をブロードキャスト（非表示にしない）
wpa=2                    # WPA2 を使用
wpa_passphrase=groupNpass  # WiFi パスワード
wpa_key_mgmt=WPA-PSK    # 事前共有鍵 (PSK) 方式
rsn_pairwise=CCMP        # 暗号化方式（AES-CCMP）
```

各設定の意味:

| 設定 | 意味 | 補足 |
|------|------|------|
| `country_code=JP` | 日本の無線 LAN 規制に準拠 | 未設定だと rfkill により無線が使用不可になる |
| `hw_mode=g` | 2.4GHz（802.11g/n） | 5GHz (a) より電波の到達距離が長い |
| `wpa=2` | WPA2 のみ許可 | WPA1 (wpa=1) より安全 |
| `wpa_key_mgmt=WPA-PSK` | 事前共有鍵認証 | 全員が同じパスワードで接続 |
| `rsn_pairwise=CCMP` | AES 暗号化 | TKIP より安全な暗号方式 |

> **考えてみよう**: なぜ WPA2 を使い、オープン（パスワードなし）にしないのでしょうか。

#### 1-4-4. dnsmasq を設定する（DHCP サーバ）

dnsmasq は軽量な DHCP/DNS サーバです。WiFi で接続してきた PC に IP アドレスを自動的に割り当てます。`setup.sh` は `configs/dnsmasq.conf.template` の `{{N}}` プレースホルダをグループ番号に置換し、以下の内容を `/etc/dnsmasq.d/ap-cn.conf` に書き出します。

**`/etc/dnsmasq.d/ap-cn.conf`** :

```ini
interface=wlan0                                         # wlan0 のみで DHCP を提供
dhcp-range=192.168.N.10,192.168.N.250,255.255.255.0,24h # 配布する IP アドレスの範囲
dhcp-option=option:router,192.168.N.1                   # デフォルトゲートウェイ
dhcp-option=option:dns-server,192.168.N.1,8.8.8.8       # DNS サーバ
```

| 設定 | 意味 |
|------|------|
| `dhcp-range` | `192.168.N.10` 〜 `.250` の IP を配布。リース期間は 24 時間 |
| `option:router` | クライアントに通知するデフォルトゲートウェイ（RPi 自身） |
| `option:dns-server` | クライアントに通知する DNS サーバ |

PC が WiFi に接続すると、dnsmasq が `192.168.N.10`〜`.250` の範囲から IP を 1 つ割り当て、「ゲートウェイは `192.168.N.1`（RPi）ですよ」と通知します。これにより、PC は上流ネットワークへのパケットを RPi に転送するようになります。

#### 1-4-5. IP フォワーディングと NAT を設定する

ここまでの設定で、PC は WiFi 経由で RPi に接続できるようになりました。
しかし、**PC からのパケットを AP-P (`<AP-P-IP>`) に届ける**にはあと 2 つの設定が必要です。

#### IP フォワーディング

Linux はデフォルトでは、あるインターフェースで受け取ったパケットを別のインターフェースに転送しません。
RPi を**ルーター**として動作させるために、IP フォワーディングを有効にします。

**`/etc/sysctl.d/99-ap-cn.conf`** :

```ini
net.ipv4.ip_forward=1
```

```bash
# 設定を反映
sudo sysctl --system

# 確認（1 が表示されれば有効）
cat /proc/sys/net/ipv4/ip_forward
```

> `ip_forward=1` にすると、wlan0 で受け取ったパケットを eth0 に転送できるようになります。これがなければ、PC から送られたパケットは RPi で破棄されてしまいます。

#### NAT (NAPT) --- nftables

IP フォワーディングだけではまだ不十分です。RPi を AP として接続した自身の PC の IP アドレスは `192.168.N.xx` ですが、AP-P (`<AP-P-IP>`) は `192.168.N.0/24` ネットワーク内にどのようなマシンが存在するのか知りません。そのため、**送信元アドレスを RPi の eth0 アドレス（AP-P から DHCP で取得したアドレス）に書き換えてから転送**する必要があります。これが **NAT (Network Address Translation)** です。

nftables のルールはリポジトリ内の `rpi-ap-cn/configs/nftables-rules.sh` にまとめられており、`setup.sh` がこのスクリプトを呼び出します。中身を見てみましょう。

`masquerade` ルールがこの仕組みの核心です。eth0 から出ていくパケットの送信元アドレスを、RPi の eth0 アドレス（AP-P の DHCP で割り当てられたアドレス）に自動的に書き換えます。戻りのパケットは自動的に逆変換されて自身の PC へ届きます。

**`rpi-ap-cn/configs/nftables-rules.sh`** :

```bash
#!/usr/bin/env bash
set -euo pipefail

# 既存ルールをクリア
sudo nft flush ruleset

# ── NAT テーブル ──
sudo nft add table ip nat
sudo nft add chain ip nat postrouting \
    '{ type nat hook postrouting priority 100; policy accept; }'
sudo nft add rule ip nat postrouting oifname "eth0" masquerade

# ── フィルタテーブル ──
sudo nft add table ip filter
sudo nft add chain ip filter forward \
    '{ type filter hook forward priority 0; policy drop; }'
sudo nft add rule ip filter forward iifname "wlan0" oifname "eth0" accept
sudo nft add rule ip filter forward iifname "eth0" oifname "wlan0" \
    ct state related,established accept
```

このスクリプトで設定したルールはメモリ上にしか存在しないため、再起動すると消えてしまいます。起動時に自動で復元するため、`setup.sh` では続けて現在のルールを `/etc/nftables.conf` に保存し、`nftables` サービスを有効化します。

```bash
sudo nft list ruleset | sudo tee /etc/nftables.conf > /dev/null
sudo systemctl enable nftables
```

| ルール | 意味 |
|--------|------|
| `policy drop` | 明示的に許可されていない転送パケットはすべて破棄 |
| `wlan0 → eth0 accept` | WiFi 側から上流への通信を許可 |
| `eth0 → wlan0 ct state related,established accept` | 上流から WiFi 側への通信は、既に確立済みの接続の応答パケットのみ許可 |

> **考えてみよう**: なぜ `eth0 → wlan0` は `related,established` だけ許可し、新規接続は拒否しているのでしょうか？

#### パケットの流れ（まとめ）

PC (192.168.N.xx) から AP-P (`<AP-P-IP>`) の MQTT ブローカーにアクセスする場合:

![NAT パケットフロー](../fig/nat-packet-flow.drawio.svg)

#### 1-4-6. サービスを有効化する

ここまでで 4 種類の設定が揃いました（hostapd・dnsmasq・nftables・ap-cn-net.service）。systemd に新しいユニット定義を読み込ませ、起動時に自動開始するよう有効化します。

```bash
# systemd にユニット定義の再読み込みを指示
sudo systemctl daemon-reload

# wlan0 固定 IP 付与サービスを有効化
sudo systemctl enable ap-cn-net.service

# hostapd は RPi OS ではデフォルトで mask されているため、先に解除
sudo systemctl unmask hostapd
sudo systemctl enable hostapd

# dnsmasq を有効化
sudo systemctl enable dnsmasq
```

> **なぜ `unmask` が必要？** Debian / Raspberry Pi OS では、`hostapd` パッケージをインストールした直後はサービスが mask（起動禁止）状態になっています。これは設定ファイルを用意せずに起動してしまうのを防ぐ安全策です。本実験では 1-4-3 で `/etc/hostapd/hostapd.conf` を用意済みなので、`unmask` してから有効化します。

#### 1-4-7. setup.sh でまとめて実行する

1-4-1 〜 1-4-6 の内容はすべて `rpi-ap-cn/setup.sh` に含まれています。各節の意図が理解できたら、以下を実行して一括で反映させます。スクリプト自体は通常ユーザのまま実行してください（内部で必要な箇所にだけ `sudo` が付与されています）。

```bash
cd ~/<リポジトリ名>/rpi-ap-cn
bash setup.sh N <AP-P-IP>
```

- `N`: グループ番号（例: `1`）
- `<AP-P-IP>`: 教員が指示する AP-P の IP アドレス（省略時は `10.0.0.1`）

成功すると以下のメッセージが表示されます。

```
=== AP-CN (Group N) Setup Complete ===
  SSID: group-N
  Subnet: 192.168.N.0/24
  Gateway (wlan0): 192.168.N.1
  Upstream (eth0): DHCP via AP-P
Run ./start.sh to start services.
```

### 1-5. サービスを起動する

1-4-7 までで設定と有効化が完了しました。サービスの起動は `start.sh` で行います。こちらも通常ユーザのまま実行します。

```bash
# rpi-ap-cn ディレクトリ内で実行
bash start.sh
```

`start.sh` は以下のサービスを順に起動します。nftables ルールは `setup.sh` で `/etc/nftables.conf` に永続化済みのため、`nftables` サービス経由で自動的にロードされます。

1. **rfkill unblock** --- wlan0 のソフトブロックを解除
2. **ap-cn-net.service** --- wlan0 に固定 IP を付与
3. **dnsmasq** --- DHCP サーバを起動
4. **hostapd** --- WiFi AP を起動

### 1-6. 動作を確認する

RPi 上で以下を実行し、各サービスが正常に動作しているか確認してください。

```bash
# hostapd (WiFi AP) の状態
sudo systemctl status hostapd

# dnsmasq (DHCP) の状態
sudo systemctl status dnsmasq

# AP-P への疎通確認
ping -c 3 <AP-P-IP>
```

自分の PC の WiFi ネットワーク一覧に **`group-N`** が表示されていれば成功です。

### 1-7. 設定ファイルを確認する

実際に生成された設定ファイルの中身を見てみましょう。

```bash
# hostapd の設定
cat /etc/hostapd/hostapd.conf

# dnsmasq の設定
cat /etc/dnsmasq.d/ap-cn.conf

# sysctl の設定
cat /etc/sysctl.d/99-ap-cn.conf

# nftables のルール
sudo nft list ruleset
```


### 1-8. チェックポイント

- Raspberry Pi Imager で OS を書き込み、RPi を起動できた
- RPi に SSH 接続できた
- `setup.sh` を実行し、エラーなく完了した
- `start.sh` でサービスを起動した
- hostapd / dnsmasq / nftables の設定内容を確認し、各設定の役割を理解した
- RPi から `ping <AP-P-IP>` が成功した
- PC の WiFi 一覧に `group-N` が表示されている

---

## 実験 2: WiFi 接続とネットワーク調査

### 2-1. WiFi に接続する

ここまでは AP-P と AP-CN、自身の PC をすべて有線接続して環境構築をしていましたが、ここからは下図（再掲）のように自身の PC を有線接続から切り離し、無線（WiFi）経由で実験を進めていきます。
![データパス概要](../fig/data-path-overview.drawio.svg)

まずは各自が自分のグループ用に設定した WiFi へ接続してください。

| 項目 | 値 |
|------|-----|
| SSID | `group-N` (N はグループ番号) |
| パスワード | `groupNpass` (例: group1 なら `group1pass`) |

### 2-2. IP アドレスを確認する

自分の PC に割り当てられた IP アドレスを確認してください。`192.168.N.xx` の形式になっているはずです。

```bash
# Windows
ipconfig

# macOS / Linux
ip addr show
```

### 2-3. ネットワーク到達性を確認する

```bash
# AP-CN (デフォルトゲートウェイ) への疎通確認
ping 192.168.N.1

# AP-P (MQTT ブローカー) への疎通確認
ping <AP-P-IP>
```

### 2-4. 経路を確認する

```bash
# Windows
tracert <AP-P-IP>

# macOS / Linux
traceroute <AP-P-IP>
```

### 2-5. AP-P（センサ側）の仕組みを理解する

教員が設定済みの AP-P では、以下が動作しています。

- **Mosquitto**: MQTT ブローカー（ポート 1883、認証なし）
- **mqtt_publisher.py**: SCD41 センサから 30 秒ごとに CO2・温度・湿度を読み取り、`sensor/co2` トピックに JSON を配信

```python
# mqtt_publisher.py の出力例
payload = {
    "timestamp": "2026-06-01T10:00:00+00:00",
    "co2": 523.0,
    "temperature": 25.3,
    "humidity": 45.2,
}
```

この MQTT メッセージは、実験 5 で `mqtt-subscriber` コンテナのテストスクリプトを使って受信を確認し、Week 2 で DB 保存処理まで実装します。
**考えてみよう**: パケットはどのような経路で AP-P に到達しますか? 何ホップありますか?

### 2-6. チェックポイント

- [ ] WiFi に接続でき、`192.168.N.xx` の IP を取得した
- [ ] `ping 192.168.N.1` (AP-CN) が成功した
- [ ] `ping <AP-P-IP>` (AP-P) が成功した
- [ ] `traceroute` の結果を記録した

---

## 実験 3: リポジトリのクローンと環境設定

> **ここからは学生 PC 上で操作します。** Windows の場合は **PowerShell**（Windows Terminal）を使ってください。macOS / Linux の場合はターミナルを使ってください。

### 3-1. 前提条件の確認

自身の PC へ以下がインストール済みであることを確認してください。

```
git --version        # Git
docker --version     # Docker
docker compose version  # Docker Compose
```

> Git や Docker Desktop がインストールされていない場合は、ダウンロードしてインストールしてください。

### 3-2. テンプレートリポジトリのクローン

AP-CN 上で実施したのと同様に、学生 PC 上でリポジトリを取得します。

```
# Moodle 上の GitHub リポジトリへアクセスし、Code -> HTTPS から URL 取得
git clone -b 2026 <URL>
cd exp-network-programming/template-repo
```

### 3-3. ディレクトリ構成の確認

```
./template-repo
├── docker-compose.yml       # 全サービスの定義
├── Makefile                 # よく使うコマンドのショートカット
├── .env.example             # 環境変数テンプレート
├── services/
│   ├── api/                 # FastAPI サーバ (Week 2 で実装)
│   ├── mqtt-subscriber/     # MQTT -> DB (Week 2 で実装)
│   ├── mcp-server/          # MCP Server (Week 3 で実装)
│   ├── dashboard/           # Streamlit (Week 3 で実装)
│   ├── ollama/              # LLM エンジン
│   └── postgres/            # DB 初期化 SQL
├── tests/                   # 統合テスト
└── docs/                    # ドキュメントテンプレート
```

### 3-4. 環境変数の設定

```
cp .env.example .env
```

`.env` ファイルを開き、内容を確認してください。特に重要な設定:

```dotenv
# MQTT Broker (AP-P のアドレス)
# 教員から指示された AP-P の IP アドレスを設定してください
MQTT_BROKER=<AP-P-IP>
MQTT_PORT=1883
MQTT_TOPIC=sensor/co2

# PostgreSQL
POSTGRES_USER=sensor
POSTGRES_PASSWORD=sensor_pass
POSTGRES_DB=sensor_data
```

> **注意**: `MQTT_BROKER` に教員から指示された AP-P の IP アドレスを設定してください。
> AP-P 上で Mosquitto MQTT Broker が動作しています。

### 3-5. チェックポイント

- [ ] リポジトリをクローンできた
- [ ] ディレクトリ構成を把握した
- [ ] `.env` ファイルを作成・確認した

---

## 実験 4: Docker Compose 起動と動作確認

### 4-1. 全サービスを起動する

```
docker compose up -d --build
```

> リポジトリには `Makefile` も含まれているため、`make` が使える環境（macOS / Linux / WSL）では `make up` でも同じ操作ができます。

初回はイメージのビルドに時間がかかります (10-15 分程度)。Ollama の LLM モデル（約 2GB）は**コンテナ初回起動時**に自動ダウンロードされるため、さらに数分かかる場合があります。ダウンロード状況は `docker compose logs -f ollama` で確認できます。

### 4-2. サービス状態を確認する

```
docker compose ps
```

以下の 6 サービスがすべて `Up` (または `running`) になっていることを確認してください。

| サービス | ステータス |
|----------|-----------|
| postgres | Up (healthy) |
| api | Up |
| mqtt-subscriber | Up |
| mcp-server | Up |
| dashboard | Up |
| ollama | Up |

> サービスが起動しない場合は、ログを確認してください:
> ```
> docker compose logs            # 全サービスのログ
> docker compose logs api        # 特定のサービスだけ見る
> docker compose logs mqtt-subscriber
> ```

### 4-3. API の動作確認

ブラウザで以下の URL にアクセスしてください。

```
http://localhost:8000/health
```

以下の JSON が返れば成功です。

```json
{"status": "ok"}
```

Swagger UI (API ドキュメント) も確認しましょう。

```
http://localhost:8000/docs
```

### 4-4. Dashboard の動作確認

```
http://localhost:8501
```

Streamlit のトップページが表示されれば成功です (機能は Week 3 で実装します)。

### 4-5. トラブルシューティング

| 症状 | 原因 | 対処 |
|------|------|------|
| ポートが使えない | 他のプロセスが使用中 | Windows: `netstat -ano \| findstr :8000` / macOS・Linux: `lsof -i :8000` で確認して停止 |
| postgres が起動しない | ボリュームの問題 | `docker compose down -v` してから `docker compose up -d --build` |
| Ollama が遅い / 落ちる | メモリ不足 | Docker Desktop のメモリ割り当てを 8GB 以上に |
| api が起動直後に落ちる | postgres 未起動 | `docker compose up -d postgres` を先に実行 |

### 4-6. チェックポイント

- [ ] `docker compose ps` で 6 サービスが `Up`
- [ ] `http://localhost:8000/health` で `{"status":"ok"}`
- [ ] `http://localhost:8000/docs` で Swagger UI が表示
- [ ] `http://localhost:8501` で Dashboard が表示

---

## 実験 5: MQTT センサデータの確認

> **引き続き学生 PC 上で操作します。**

### 5-1. MQTT データを購読する

MQTT ブローカーに接続して、センサデータをリアルタイムに確認します。
`mqtt-subscriber` コンテナにはテスト用スクリプト (`app/test_subscribe.py`) が含まれており、コンテナ内の環境変数 (`MQTT_BROKER` 等) を使って接続します。

```
docker compose run --rm mqtt-subscriber python -m app.test_subscribe
```

データが届くと以下のように表示されます（Ctrl+C で停止）。

```
Waiting for messages on sensor/co2 ... (Ctrl+C to stop)
CO2=523ppm  Temp=25.3  Humidity=45.2
CO2=519ppm  Temp=25.2  Humidity=45.1
```

> **データが表示されない場合**: AP-P の電源が入っているか、`ping <AP-P-IP>` で AP-P に到達できるか確認してください。

### 5-2. 受信メッセージの構造を理解する

SCD41 センサから約 30 秒ごとに以下の形式の JSON が届きます。

```json
{
  "timestamp": "2026-06-01T10:00:00+00:00",
  "co2": 523.0,
  "temperature": 25.3,
  "humidity": 45.2
}
```

| フィールド | 型 | 説明 |
|-----------|-----|------|
| `timestamp` | string (ISO 8601) | 測定日時 (UTC) |
| `co2` | float | CO2 濃度 (ppm) |
| `temperature` | float | 温度 (度C) |
| `humidity` | float | 湿度 (%) |

### 5-3. チェックポイント

- [ ] MQTT からセンサデータを受信できた
- [ ] JSON メッセージの各フィールドの意味を理解した

---

## 成果物（最終レポートに記載）

以下の実験結果は最終レポートの **第 5 章 5-1（実験結果）** に、**考察（必須）** は **第 6 章 6-1** に記載してください。
レポートの提出要項・締切は [README.md の「実験レポート」](../../README.md#実験レポート) を参照してください。

> **重要**: 実験中にスクリーンショットやコマンド出力をこまめに保存しておくこと。後からでは再現が難しい場合があります。

| # | 内容 | 記載方法 |
|---|------|---------|
| 1 | `setup.sh` の完了メッセージと `sudo nft list ruleset` の出力 | スクリーンショットを貼付 |
| 2 | PC から `group-N` WiFi に接続し、`ping <AP-P-IP>` が成功している画面 | スクリーンショットを貼付 |
| 3 | `traceroute <AP-P-IP>` の出力結果 | スクリーンショットまたは等幅フォントで貼付 |
| 4 | `docker compose ps` で全サービス (6 個) が起動している画面 | スクリーンショットを貼付 |
| 5 | ブラウザで `http://localhost:8000/health` が表示されている画面 | スクリーンショットを貼付 |
| 6 | MQTT で受信したセンサデータの例 (1〜2 メッセージ分) | スクリーンショットまたは等幅フォントで貼付 |

**考察（必須）**:

1. `traceroute` の結果から、パケットが PC → AP-P に到達するまでの **経路（各ホップの役割）** を説明せよ
2. AP-CN の NAT (NAPT) がなぜ必要なのか、ない場合に何が起きるかを説明せよ

---

## 来週の予告

**Week 2: API + MQTT Subscriber 実装**

今週起動した骨組みのシステムに、実際のデータ処理ロジックを実装します。
具体的には以下のファイルの `TODO` を埋めていきます。

- `services/api/app/crud.py` -- データベース操作 (CRUD)
- `services/api/app/routers/co2.py` -- API エンドポイント
- `services/mqtt-subscriber/app/main.py` -- MQTT メッセージ受信と DB 保存

> **予習**: Python の `async/await` と SQLAlchemy の基本を復習しておくとスムーズです。

---

## 参考資料

- [Docker Compose ドキュメント](https://docs.docker.com/compose/)
- [FastAPI 公式チュートリアル](https://fastapi.tiangolo.com/ja/tutorial/)
- [MQTT プロトコル概要 (HiveMQ)](https://www.hivemq.com/mqtt/)
- [Mosquitto ドキュメント](https://mosquitto.org/documentation/)
