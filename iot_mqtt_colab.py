# Colab cell 1:  !apt-get -qq install -y mosquitto > /dev/null && pip -q install paho-mqtt
# Colab cell 2:  paste this whole file and run
import json, random, subprocess, threading, time
import paho.mqtt.client as mqtt

DURATION = 120  # seconds per phase

def start_broker():
    p = subprocess.Popen(["mosquitto", "-p", "1883"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    return p

s = {}
qos = 0

def reset():
    s.update(sent=0, rx=0, sum=0.0, max=0.0, bytes=0, bad=0, back=None)

reset()

def on_connect(c, u, flags, rc, props):
    c.subscribe("home/#", 2)

def on_message(c, u, msg):
    if msg.topic == "home/status":
        print("Device status:", msg.payload.decode())
        return
    try:
        d = json.loads(msg.payload)
        if msg.topic == "home/temp" and d["value"] > 60:
            raise ValueError("out of range")
        lat = (time.time() - d["ts"]) * 1000
    except Exception as e:
        s["bad"] += 1
        print("Rejected:", e)
        return
    s["rx"] += 1
    s["sum"] += lat
    s["max"] = max(s["max"], lat)
    s["bytes"] += len(msg.payload)

def client(name):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=name)
    c.reconnect_delay_set(1, 2)
    return c

broker = start_broker()
gateway = client("gateway01")
gateway.on_connect, gateway.on_message = on_connect, on_message
nodes = {t: client(n) for t, n in (("home/temp", "temp01"), ("home/humidity", "hum01"), ("home/motion", "motion01"))}
for n in nodes.values():
    n.will_set("home/status", "offline")
for c in (gateway, *nodes.values()):
    c.connect("localhost", 1883)
    c.loop_start()
time.sleep(1)

def send(topic, data, delay, loss):
    s["sent"] += 1
    if loss and random.random() < 0.10:
        return  # packet dropped
    payload, q = json.dumps(data), qos
    if delay:
        threading.Timer(random.uniform(0.1, 2.0), nodes[topic].publish, (topic, payload, q)).start()
    else:
        nodes[topic].publish(topic, payload, q)

def run(name, q=0, delay=False, loss=False, fail=False):
    global qos, broker
    qos = q
    reset()
    start = time.time()
    failed = restarted = False
    restart_time = None
    for tick in range(DURATION):
        if fail and not failed and tick >= 30:
            broker.terminate(); broker.wait(); failed = True
        if failed and not restarted and time.time() - start >= 60:
            broker = start_broker(); restarted = True; restart_time = time.time()
        if restart_time and s["back"] is None and all(n.is_connected() for n in nodes.values()) and gateway.is_connected():
            s["back"] = time.time() - restart_time
        now = time.time()
        if tick % 2 == 0:
            send("home/temp", {"device": "temp01", "value": round(random.uniform(20, 30), 2), "unit": "C", "ts": now}, delay, loss)
            send("home/humidity", {"device": "hum01", "value": round(random.uniform(40, 70), 2), "unit": "%", "ts": now}, delay, loss)
        if tick % 3 == 0:
            send("home/motion", {"device": "motion01", "value": random.randint(0, 1), "ts": now}, delay, loss)
        time.sleep(max(0, start + tick + 1 - time.time()))
    time.sleep(4)  # wait for late messages
    rx = max(s["rx"], 1)
    print(f"{name}: sent={s['sent']} received={s['rx']} delivery={100*s['rx']/max(s['sent'],1):.1f}% "
          f"avg={s['sum']/rx:.1f}ms max={s['max']:.0f}ms throughput={s['rx']/DURATION:.2f}/s "
          f"payload={s['bytes']/rx:.0f}B reconnect={s['back']}")

run("Baseline QoS0")
run("Latency QoS0", delay=True)
for q in (0, 1, 2):
    run(f"Loss QoS{q}", q=q, loss=True)
run("Broker failure", fail=True)

# Invalid data test
nodes["home/temp"].publish("home/temp", "not json")
nodes["home/temp"].publish("home/temp", json.dumps({"value": 99, "ts": time.time()}))
time.sleep(2)

for c in (*nodes.values(), gateway):
    c.loop_stop(); c.disconnect()
broker.terminate()
