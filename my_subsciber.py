import time
import json
import socket
import psutil
import paho.mqtt.client as mqtt
BROKER = "10.33.15.158"
PORT = 1883
DEVICE_ID = socket.gethostname()

subscriber_client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id=f"subscriber-{DEVICE_ID}"
)

# se connecter au broker MQTT et s'abonner au topic des capteurs
def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connecté au broker {BROKER}:{PORT} avec le code {reason_code}")
    client.subscribe("pc/sensors/#")
    print("Abonné au topic pc/sensors/#")

userdata = {'devices': {}}
subscriber_client.user_data_set(userdata)
subscriber_client.on_connect = on_connect

# gérer les messages reçus des capteurs
def on_message(client, userdata, msg):
    payload = msg.payload.decode('utf-8')
    data = json.loads(payload)
    device_id = data['device_id']
    timestamp = data.get('timestamp', time.time())
    metrics = data.get('metrics', {})

    # Initialiser les données du device
    if device_id not in userdata['devices']:
        userdata['devices'][device_id] = {
            'metrics': {},
            'timestamp': None,
            'message_count': 0,
            'download_history': []
        }

    device_data = userdata['devices'][device_id]
    device_data['metrics'] = metrics
    device_data['timestamp'] = timestamp
    device_data['message_count'] += 1

    # Stocker l'historique des téléchargements pour la détection de streaming
    if 'network_download_kbps' in metrics:
        device_data['download_history'].append(metrics['network_download_kbps'])
        if len(device_data['download_history']) > 10:
            device_data['download_history'].pop(0)
            
subscriber_client.on_message = on_message
subscriber_client.connect(BROKER, PORT)
subscriber_client.loop_start()

while True:
    time.sleep(10)
    devices = subscriber_client._userdata.get('devices', {})

    # Top 3 PC en burnout
    burnout_scores = []
    for device_id, data in devices.items():
        cpu = data['metrics'].get('cpu_usage_percent', 0)
        memory = data['metrics'].get('memory_usage_percent', 0)
        burnout_score = (cpu + memory) / 2
        burnout_scores.append((burnout_score, device_id))
    burnout_scores.sort(reverse=True)
    top_burnout = burnout_scores[:3]
    print("Top 3 PC en burnout:")
    for score, device_id in top_burnout:
        print(f"  {device_id}: {score:.2f} %")

    # Streamer probable
    max_avg_download = 0
    probable_streamer = None
    for device_id, data in devices.items():
        if data['download_history']:
            avg_download = sum(data['download_history']) / len(data['download_history'])
            if avg_download > max_avg_download:
                max_avg_download = avg_download
                probable_streamer = device_id
    if probable_streamer:
        print(f"Streamer probable: {probable_streamer} avec une moyenne de download de {max_avg_download:.2f} kbps")
    else:
        print("Aucun streamer probable détecté.")
    
    # Cpu supérieur à 80%
    high_cpu_devices = []
    for device_id, data in devices.items():
        cpu = data['metrics'].get('cpu_usage_percent', 0)
        if cpu > 80:
            high_cpu_devices.append((device_id, cpu))
    if high_cpu_devices:
        print("Alerte pour CPU > 80 %:")
        for device_id, cpu in high_cpu_devices:
            print(f"{device_id}: {cpu:.2f} %")
