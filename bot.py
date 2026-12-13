import os, random, sys, time
import concurrent.futures as cf
from curl_cffi import requests as creq

PROFILE_ID = os.environ["PROFILE_ID"]
VIEW_TOKEN = os.environ.get("VIEW_TOKEN", "")
URL = ("https://api.scfo.de/functions/v1/noiz-track-event"
       "?apikey=sb_publishable_x8RFlNEf8QhtDIGBZMa5IA_XZ5AYaXi&forceFunctionRegion=eu-west-1")

WANT = int(os.environ.get("TARGET_VIEWS", "40"))
TIMEOUT, MAX_TRIES, WORKERS = 12, 700, 25

UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
]
SOURCES = [
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/roosterkid/openproxylist/main/HTTPS_RAW.txt",
]

def collect():
    out = set()
    for s in SOURCES:
        try:
            for line in creq.get(s, timeout=20, impersonate="chrome").text.splitlines():
                line = line.strip().split()[0] if line.strip() else ""
                if line.count(".") == 3 and ":" in line:
                    out.add("http://" + line)
        except Exception:
            pass
    auth = os.environ.get("WEBSHARE_AUTH", "").strip()
    priv = [f"http://{auth}@{l.strip()}" for l in open("proxies.txt")] if auth and os.path.exists("proxies.txt") else []
    pub = list(out - set(priv)); random.shuffle(pub)
    return (priv + pub)[:MAX_TRIES]

def payload():
    return {
        "event_type": "profile_view",
        "profile_id": PROFILE_ID,
        "referrer": random.choice(["https://www.google.com/", "https://t.co/", None]),
        "path": "/dweeb",
        **({"view_token": VIEW_TOKEN} if VIEW_TOKEN else {}),
    }

def hit(proxy):
    try:
        r = creq.post(URL, json=payload(), proxies={"http": proxy, "https": proxy},
                      timeout=TIMEOUT, impersonate="chrome",
                      headers={"User-Agent": random.choice(UAS), "Referer": "https://noiz.bio/dweeb",
                               "Origin": "https://noiz.bio", "Accept": "*/*"})
        ok = r.status_code < 300 and '"ok":false' not in r.text.replace(" ", "")
        print(f"{'OK ' if ok else '--'} {r.status_code} {r.text[:60]} {proxy[:32]}")
        return ok
    except Exception as e:
        print(f"-- {type(e).__name__} {proxy[:32]}")
        return False

def main():
    pool, hits, lock = collect(), 0, cf.threading.Lock()
    def task(p):
        nonlocal hits
        with lock:
            if hits >= WANT: return
        if hit(p):
            with lock: hits += 1
    with cf.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(task, pool))
    print(f"\n{hits} accepted")
    sys.exit(0 if hits else 1)

if __name__ == "__main__":
    main()
