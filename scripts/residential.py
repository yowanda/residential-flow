#!/usr/bin/env python3
"""URnetwork: enum US providers, hunt 1 residential exit, verify, config.
Env: URNETWORK_API_KEY (urn_...). See README.md."""
import json, os, subprocess, sys, time, urllib.request, urllib.error

BASE = "https://api.bringyour.com"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CANDS = os.path.join(ROOT, "candidates.json")
WINNER = os.path.join(ROOT, "winner.json")
CITIES = ["Atlanta","Dallas","Houston","Seattle","Chicago","Phoenix","Denver",
 "Miami","Charlotte","Nashville","Columbus","Portland","Las Vegas","Austin",
 "San Antonio","Jacksonville","Indianapolis","Kansas City","Oklahoma City",
 "Salt Lake City","Tampa","Orlando","Minneapolis","Cleveland","Pittsburgh",
 "Sacramento","Tucson"]
BIG = {"Dallas","Atlanta","Phoenix","Houston","Seattle","Chicago","Los Angeles",None}

def api(path, body=None, method="POST"):
    req = urllib.request.Request(BASE + path, method=method)
    req.add_header("Content-Type", "application/json")
    key = os.environ.get("URNETWORK_API_KEY")
    if key:
        req.add_header("Authorization", "Bearer " + key)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {"_http": e.code}

_last = 0.0
def create_proxy(pid):
    global _last
    wait = 13 - (time.time() - _last)
    if wait > 0: time.sleep(wait)
    _last = time.time()
    body = {"proxy_config": {"initial_device_state": {"location": {
        "connect_location_id": {"client_id": pid}}}}}
    return api("/network/auth-client", body)

def remove_proxy(cid):
    return api("/network/remove-client", {"client_id": cid})

def egress_ip(host, port, tok, timeout=45):
    try:
        out = subprocess.run(["curl","-s","-m",str(timeout),"--proxy",
            f"http://{host}:{port}","--proxy-user",f"{tok}:",
            "https://api.ipify.org?format=json"],
            capture_output=True, text=True, timeout=timeout+10)
        return json.loads(out.stdout)["ip"]
    except Exception:
        return None

def ip_api(ip):
    try:
        with urllib.request.urlopen(
            f"http://ip-api.com/json/{ip}?fields=status,countryCode,regionName,city,isp,org,proxy,hosting,query",
            timeout=15) as r:
            return json.loads(r.read().decode())
    except Exception:
        return {}

def enum():
    out, seen = [], set()
    for city in CITIES:
        r = api("/network/find-provider-locations", {"query": city})
        cands = [l for l in r.get("locations", [])
                 if l.get("location_type") == "city" and l.get("name") == city
                 and (l.get("provider_count") or 0) > 0]
        if not cands: continue
        loc = max(cands, key=lambda l: l.get("provider_count") or 0)
        city_seen = set()
        for _ in range(2):
            body = {"specs": [{"location_id": loc["location_id"]}],
                    "count": 20, "rank_mode": "quality"}
            if city_seen: body["exclude_client_ids"] = sorted(city_seen)
            r = api("/network/find-providers2", body)
            new = 0
            for p in r.get("providers", []):
                cid = p.get("client_id")
                if not cid or cid in seen: continue
                seen.add(cid); city_seen.add(cid)
                p["source_city"] = city; out.append(p); new += 1
            if not new: break
        print(city, len(out), flush=True)
    out.sort(key=lambda p: (p.get("tier", 99),
             -p.get("estimated_bytes_per_second", 0)))
    json.dump({"providers": out}, open(CANDS, "w"), indent=2)
    print("enum_done", len(out))

def hunt(limit=25):
    c = json.load(open(CANDS))
    cands = [p for p in c["providers"]
             if p.get("tier") == 3 and p["location"].get("city") not in BIG]
    for p in cands[:limit]:
        r = create_proxy(p["client_id"])
        if "proxy_config_result" not in r:
            print("seat fail", p["location"].get("city"), flush=True); continue
        pcr = r["proxy_config_result"]
        ip = egress_ip(pcr["proxy_host"], pcr["http_proxy_port"], pcr["auth_token"])
        info = ip_api(ip) if ip else {}
        print(p["location"].get("city"), ip, info.get("isp"),
              info.get("hosting"), flush=True)
        if ip and not info.get("hosting"):
            json.dump({"client_id": r["client_id"], "pcr": pcr,
                       "ip": ip, "info": info}, open(WINNER, "w"), indent=2)
            print("WINNER", ip); return
        remove_proxy(r["client_id"])
    print("no residential exit in", limit, "candidates")

def verify():
    w = json.load(open(WINNER)); p = w["pcr"]; ips = []
    for _ in range(3):
        ips.append(egress_ip(p["proxy_host"], p["http_proxy_port"], p["auth_token"]))
        time.sleep(2)
    print(ips, "stable" if len(set(ips)) == 1 and ips[0] else "UNSTABLE")

def config():
    w = json.load(open(WINNER)); p = w["pcr"]
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    cfg = f"""proxies:
  - name: URnetwork-US-Residential
    type: http
    server: {p['proxy_host']}
    port: {p['https_proxy_port']}
    username: "{p['auth_token']}"
    password: ""
    tls: true
proxy-groups:
  - name: PROXY
    type: select
    proxies: [URnetwork-US-Residential, DIRECT]
rules:
  - MATCH,PROXY
"""
    path = os.path.join(ROOT, "out", "urnetwork-us-residential.yaml")
    open(path, "w").write(cfg); print(path)

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "hunt"
    {"enum": enum, "hunt": hunt, "verify": verify, "config": config}[cmd]()
