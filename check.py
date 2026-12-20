import os, json, urllib.request

# name: address  (remove the Battlefield line when you're done testing)
SERVERS = {
    "Rustuj.cz - Battlefield (test)": "ms.rustuj.cz:28015",
    "krug 5x": "play.rustlegacy.eu:28027",
    "Morgan": "play.rustlegacy.eu:28054",
}

TEST = False  # True = alert for any online server, even at 0 players (for testing)

TOPIC = os.environ["NTFY_TOPIC"]
STATE = "state.json"
LIST_URL = "https://api.rustlegacy.eu/?getdata=serverlist"


def fetch_list():
    req = urllib.request.Request(LIST_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def find_servers(data):
    """Collect every server entry (a dict with ip + port) wherever it sits in the JSON."""
    if isinstance(data, dict):
        if "ip" in data and "port" in data:
            yield data
        else:
            for v in data.values():
                yield from find_servers(v)
    elif isinstance(data, list):
        for v in data:
            yield from find_servers(v)


def lookup(servers, addr):
    ip, port = addr.rsplit(":", 1)
    matches = [
        s for s in servers
        if s.get("ip") == ip
        and str(s.get("port")) == port
        and str(s.get("online")) == "1"
    ]
    if not matches:
        return None
    best = max(
        matches,
        key=lambda s: (str(s.get("serverlist")) == "true", int(s.get("last_check") or 0)),
    )
    return int(best.get("players") or 0), int(best.get("maxplayers") or 0)


def notify(msg):
    req = urllib.request.Request(
        f"https://ntfy.sh/{TOPIC}", data=msg.encode(), headers={"Title": "Rust Legacy"}
    )
    urllib.request.urlopen(req, timeout=10)


try:
    state = json.load(open(STATE))
except (FileNotFoundError, ValueError):
    state = {}

servers = list(find_servers(fetch_list()))
print(f"read {len(servers)} servers from the list")

for name, addr in SERVERS.items():
    result = lookup(servers, addr)
    if result is None:
        print(f"{name}: not listed as online")
        active = False
    else:
        players, maxp = result
        print(f"{name}: {players}/{maxp}")
        active = players > 0 or TEST
        if active and not state.get(addr, False):
            notify(f"{name} now has {players}/{maxp} players")
    state[addr] = active

json.dump(state, open(STATE, "w"))
