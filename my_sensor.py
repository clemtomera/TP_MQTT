import time
import json
import socket
import psutil
import paho.mqtt.client as mqtt
BROKER = "10.33.15.158"
PORT = 1883
DEVICE_ID = socket.gethostname()

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id=f"sensor-{DEVICE_ID}"
)

# --- Explication pédagogique ---
# mqtt.Client(...) : crée un client MQTT (acteur du réseau)
# mqtt.CallbackAPIVersion.VERSION2 : indique l'utilisation de la nouvelle API paho-mqtt (>= v2.0)
# → garantit que les callbacks (on_connect, on_message, ...) utilisent la bonne signature
# client_id : identifiant unique du client auprès du broker MQTT
# → deux clients avec le même client_id ne peuvent pas être connectés simultanément
# → ici, on utilise le nom du PC pour garantir l’unicité en salle de TP

client.connect(BROKER, PORT)
print(f"Connecté au broker {BROKER}:{PORT}")
compteur = 0

def lire_metriques(interval=1):
    net1 = psutil.net_io_counters()
    disk1 = psutil.disk_io_counters()
    time.sleep(interval)
    net2 = psutil.net_io_counters()
    disk2 = psutil.disk_io_counters()

    return {
        # CPU / mémoire
        "cpu_usage_percent": psutil.cpu_percent(interval=None),
        "cpu_frequency_mhz": psutil.cpu_freq().current if psutil.cpu_freq() else 0,

        "memory_usage_percent": psutil.virtual_memory().percent,
        "memory_used_gb": psutil.virtual_memory().used / (1024 ** 3),
        "memory_total_gb": psutil.virtual_memory().total / (1024 ** 3),

        # Disque
        "disk_usage_percent": psutil.disk_usage('/').percent,
        "disk_read_mbps": ((disk2.read_bytes - disk1.read_bytes) * 8) / (interval * 1024 * 1024),
        "disk_write_mbps": ((disk2.write_bytes - disk1.write_bytes) * 8) / (interval * 1024 * 1024),

        # Réseau
        "network_download_kbps": ((net2.bytes_recv - net1.bytes_recv) * 8) / (interval * 1024),
        "network_upload_kbps": ((net2.bytes_sent - net1.bytes_sent) * 8) / (interval * 1024),

        # Système
        "process_count": len(psutil.pids()),
        "battery_percent": psutil.sensors_battery().percent if psutil.sensors_battery() else None
    }

while True:
    # 1. Mettre à jour une variable compteur
    # 2. Construire un dictionnaire Python contenant :
    # - l'identifiant du device (DEVICE_ID)
    # - une valeur numérique (compteur ou métrique)
    # - un message texte
    # 3. Définir le topic MQTT sur lequel publier (ici: pc/sensors/<DEVICE_ID>)
    # 4. Publier le message au format JSON via client.publish(...)
    # 5. Afficher une trace console confirmant l’envoi
    # 6. Ajouter une temporisation (time.sleep)
    # Objectif : envoyer périodiquement un message MQTT structuré
    # sans bloquer définitivement le programme.

    message = {
        "device_id": DEVICE_ID,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime()),
        "metrics": lire_metriques(),
    }
    topic = f"pc/sensors/{DEVICE_ID}"
    client.publish(topic, json.dumps(message))
    print(f"Message publié sur le topic « {topic} » : {message}")
    time.sleep(10)