"""MQTT 受信テスト — sensor/co2 トピックを購読してメッセージを表示する"""
import os
import json
import paho.mqtt.client as mqtt


def on_message(client, userdata, msg):
    data = json.loads(msg.payload)
    co2 = data["co2"]
    temp = data.get("temperature", "N/A")
    hum = data.get("humidity", "N/A")
    print(f"CO2={co2:.0f}ppm  Temp={temp}  Humidity={hum}")


def main():
    broker = os.environ["MQTT_BROKER"]
    port = int(os.environ.get("MQTT_PORT", 1883))
    topic = os.environ.get("MQTT_TOPIC", "sensor/co2")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_message = on_message
    client.connect(broker, port)
    client.subscribe(topic)

    print(f"Waiting for messages on {topic} ... (Ctrl+C to stop)")
    client.loop_forever()


if __name__ == "__main__":
    main()
