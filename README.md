# Simulating IoT Communication Protocols (MQTT)



Simulation of MQTT communication in Google Colab (Python): 3 IoT device
nodes (temperature, humidity, motion), a Mosquitto broker and a gateway
subscriber, with latency, packet loss, QoS, broker failure and invalid
data tests.

## Files
- iot_mqtt_colab.py - simulation code
- Week3_IoT_MQTT_Colab_Report_Final.docx - full report

## How to run
1. Open colab.research.google.com and create a new notebook.
2. Cell 1: !apt-get -qq install -y mosquitto > /dev/null && pip -q install paho-mqtt
3. Cell 2: paste the contents of iot_mqtt_colab.py and run it.
4. All test phases run automatically (about 12 minutes).
