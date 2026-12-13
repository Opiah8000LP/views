import os, random, sys, time
import concurrent.futures as cf
from curl_cffi import requests as creq

TARGET = os.environ.get("TARGET", "https://noiz.bio/dweeb")
WANT = int(os.environ.get("TARGET_VIEWS", "10"))
MAX_CHECK = 45
TIMEOUT = 15

SOURCES = [
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/protocols/http/data.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://api.proxyscrape.com/v4/free-proxy-list/get?request=display_proxies&protocol=http&proxy_format=ipport&format=text",
]

UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
]

def collect():
    out = set()
    for src in SOURCES:
        try:
            r = creq.get(src, timeout=20, impersonate="chrome")
            for line in r.text.splitlines():
                line = line.strip()
                if ":" in line and line.count(".") == 3:
                    out.add("http://" + line)
        except Exception as e:
            print(f"source failed {src[:40]}: {e}")
    proxies = list(out)
    random.shuffle(proxies)
    print(f"collected {len(proxies)} raw proxies")
    return proxies[:400]

def headers():
    return {
        "User-Agent": random.choice(UAS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": random.choice(["en-US,en;q=0.9", "en-GB,en;q=0.8", "de-DE,de;q=0.9,en;q=0.7"]),
        "Accept-Encoding": "gzip, deflate, br",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "cross-site",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
        "Referer": random.choice(["https://www.google.com/", "https://t.co/", "https://noiz.bio/"]),
        "Cache-Control": "no-cache",
    }

def check(proxy):
    try:
        r = creq.get("https://api.ipify.org", proxies={"http": proxy, "https": proxy},
                     timeout=10, impersonate="chrome", headers=headers())
        if r.status_code == 200 and len(r.text) < 40:
            return proxy
    except Exception:
        pass
    return None

def hit(proxy):
    url = f"{TARGET}?r={random.randint(10000, 99999)}"
    try:
        r = creq.get(url, proxies={"http": proxy, "https": proxy}, timeout=TIMEOUT,
                     impersonate="chrome", headers=headers(), allow_redirects=True)
        ok = r.status_code == 200 and "noiz" in r.text.lower() and len(r.text) > 2000
        print(f"{'OK ' if ok else 'BAD'} {r.status_code} {len(r.text)}B via {proxy}")
        return ok
    except Exception as e:
        print(f"ERR {proxy}: {type(e).__name__}")
        return False

def main():
    pool = collect()
    good, hits = [], 0
    with cf.ThreadPoolExecutor(max_workers=40) as ex:
        for p in ex.map(check, pool[:MAX_CHECK * 3]):
            if p:
                good.append(p)
            if len(good) >= WANT * 2:
                break
    print(f"{len(good)} live proxies")
    for proxy in good:
        if hits >= WANT:
            break
        if hit(proxy):
            hits += 1
            time.sleep(random.uniform(3, 9))
    print(f"done: {hits}/{WANT} views")
    sys.exit(0 if hits else 1)

if __name__ == "__main__":
    main()
