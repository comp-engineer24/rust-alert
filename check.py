import os, json, urllib.request

# name: address  (remove the Battlefield line when you're done testing)
SERVERS = {
    "Rustuj.cz - Battlefield (test)": "ms.rustuj.cz:28015",
    "krug 5x": "play.rustlegacy.eu:28027",
    "Morgan": "play.rustlegacy.eu:28054",
}

TOPIC = os.environ["NTFY_TOPIC"]
STATE = "state.json"
BASE = "https://api.rustlegacy.eu/?getdata=serverinfo&{what}={addr}"

def get(what, addr):
    req = urllib.request.Request(
        BASE.format(what=what, addr=addr), headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(req, timeout=10) as r:
        return int(r.read().decode().strip())

def notify(msg):
    req = urllib.request.Request(
        f"https://ntfy.sh/{TOPIC}", data=msg.encode(), headers={"Title": "Rust Legacy"}
    )
    urllib.request.urlopen(req, timeout=10)

try:
    state = json.load(open(STATE))
except (FileNotFoundError, ValueError):
    state = {}

for name, addr in SERVERS.items():
    try:
        players = get("players", addr)
        maxp = get("maxplayers", addr)
    except Exception as e:
        print(f"{name}: error {e}")
        continue
    active = players >= 0
    if active and not state.get(addr, False):
        notify(f"{name} now has {players}/{maxp} players")
    state[addr] = active

json.dump(state, open(STATE, "w"))
