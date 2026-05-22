# MQTT 入門

## 1. MQTT とは

**MQTT（Message Queuing Telemetry Transport）** は、軽量なメッセージングプロトコルです。
IoT（Internet of Things）デバイスのように、帯域幅やリソースが限られた環境で広く使われています。

本演習では、Raspberry Pi の CO2 センサデータを MQTT で送信し、サーバ側で受信します。

## 2. HTTP との違い

Web 開発でなじみ深い HTTP と比較すると、MQTT の特徴がわかりやすくなります。

| 項目 | HTTP | MQTT |
|------|------|------|
| 通信モデル | リクエスト/レスポンス | Publish/Subscribe |
| 方向 | クライアント → サーバ | 双方向（非同期） |
| オーバーヘッド | 比較的大きい | 非常に小さい（最小 2 バイト） |
| 接続 | 都度接続 or Keep-Alive | 常時接続 |
| 用途 | Web API, ブラウザ通信 | IoT, センサ, リアルタイム通知 |

![HTTP vs MQTT](../fig/concepts-http-mqtt.drawio.svg)

## 3. Pub/Sub モデル

MQTT の通信は **Publish/Subscribe（出版/購読）** モデルに基づいています。

### 主要な登場人物

| 用語 | 役割 |
|------|------|
| **Publisher** | メッセージを送信する側（例：RPi のセンサ） |
| **Subscriber** | メッセージを受信する側（例：MQTT Subscriber サービス） |
| **Broker** | メッセージを中継するサーバ（例：Mosquitto） |
| **Topic** | メッセージの宛先を表す文字列 |

![MQTT Pub/Sub パターン](../fig/concepts-mqtt-pubsub.drawio.svg)

Publisher と Subscriber は直接通信せず、Broker を介してメッセージをやりとりします。
これにより、送信側と受信側が **疎結合** になります。

## 4. トピック（Topic）

トピックはスラッシュ `/` で階層構造を表します。

```
sensor/co2              # CO2 濃度データ（本演習で使用）
sensor/temperature
system/alert
```

### ワイルドカード

| ワイルドカード | 意味 | 例 |
|---------------|------|-----|
| `+` | 1 階層にマッチ | `sensor/+` → sensor/co2, sensor/temperature にマッチ |
| `#` | 以降の全階層にマッチ | `sensor/#` → sensor 以下のすべてにマッチ |

## 5. QoS（Quality of Service）

MQTT にはメッセージ配信の信頼性を制御する 3 段階の **QoS** があります。

| レベル | 名称 | 説明 |
|--------|------|------|
| 0 | At most once | 最大 1 回配信。届かない可能性あり |
| 1 | At least once | 最低 1 回配信。重複の可能性あり |
| 2 | Exactly once | 正確に 1 回配信。最も確実だがオーバーヘッド大 |

本演習では QoS 0 を使用します。センサデータは一定間隔で繰り返し送信されるため、1 回分の欠損がシステム全体に致命的な影響を与えないためです。

## 6. Mosquitto（ブローカ）

**Eclipse Mosquitto** はオープンソースの MQTT ブローカです。
Docker Compose で簡単に起動できます。

```yaml
# docker-compose.yml
services:
  mosquitto:
    image: eclipse-mosquitto:2
    ports:
      - "1883:1883"
    volumes:
      - ./mosquitto/config/mosquitto.conf:/mosquitto/config/mosquitto.conf
```

```
# mosquitto.conf
listener 1883
allow_anonymous true
```

## 7. Python での実装例

### Publisher（RPi 側：センサデータを送信）

```python
import json
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.connect("localhost", 1883)

while True:
    payload = json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "co2": 650.0,          # ppm（実際はセンサから取得）
        "temperature": 25.3,   # ℃
        "humidity": 45.2,      # %
    })
    client.publish("sensor/co2", payload)
    print(f"Published: {payload}")
    time.sleep(10)  # 10 秒間隔で送信
```

### Subscriber（サーバ側：データを受信）

```python
import json
import paho.mqtt.client as mqtt

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected: {reason_code}")
    client.subscribe("sensor/co2")

def on_message(client, userdata, msg):
    data = json.loads(msg.payload.decode())
    print(f"Topic: {msg.topic}")
    print(f"  CO2: {data['co2']} ppm, Temp: {data.get('temperature')}, Humidity: {data.get('humidity')}")

client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

client.connect("mosquitto", 1883)
client.loop_forever()  # メッセージを待ち受け続ける
```

## 8. 動作確認（CLI ツール）

Mosquitto にはコマンドラインツールが付属しています。デバッグに便利です。

> **CLI ツールのインストール**: `mosquitto_sub` / `mosquitto_pub` を使うには、別途 Mosquitto クライアントのインストールが必要です。
> ```bash
> # Ubuntu / Debian
> sudo apt-get install -y mosquitto-clients
>
> # macOS
> brew install mosquitto
> ```

```bash
# ターミナル 1: Subscribe（メッセージを受信）
mosquitto_sub -h localhost -t "sensor/#" -v

# ターミナル 2: Publish（メッセージを送信）
mosquitto_pub -h localhost -t "sensor/co2" -m '{"co2": 720}'
```

## 9. 本演習でのトピック設計

```
sensor/co2     # CO2 濃度・温度・湿度データ（JSON）
```

本演習では全グループ共通で `sensor/co2` トピックを使用します。AP-P（教員が管理する親ラズパイ。CO2 センサ (SCD41) と MQTT ブローカーを搭載しています。詳細は Week 1 で説明します）上の SCD41 センサが約 30 秒ごとにデータを publish し、各グループの MQTT Subscriber がこれを受信して DB に保存します。

> **演習本番での接続先**: 上記のコード例ではブローカーのアドレスに `localhost` や `mosquitto` を使用していますが、演習本番では `.env` ファイルの `MQTT_BROKER` に設定した AP-P の IP アドレスに接続します。Docker Compose 内のサービスはこの環境変数を自動的に参照します。

## 参考リンク

- [MQTT 仕様 v5.0（OASIS）](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html)
- [Eclipse Mosquitto 公式](https://mosquitto.org/)
- [paho-mqtt（Python クライアント）](https://pypi.org/project/paho-mqtt/)
- [MQTT の概要（HiveMQ）](https://www.hivemq.com/mqtt/)
