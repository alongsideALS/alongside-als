"""Tell Bing (and the other search engines that share IndexNow) which pages changed, right after the daily rebuild goes live.

Cloudflare's own IndexNow feature only reports files it caches (images, robots.txt), never the pages themselves, so this fills the gap.
Sends the pages whose lastmod in _src/lastmod.json is today or yesterday, plus pages taken down in that time. Nothing changed: sends nothing.

Usage: python3 _src/indexnow.py            (send)
       python3 _src/indexnow.py --dry-run  (print what would be sent)
"""
import json, sys, datetime, pathlib, urllib.request, urllib.error
SRC = pathlib.Path(__file__).resolve().parent
HOST = "alongside-als.org"; SITE = f"https://{HOST}"
KEY = next(f.stem for f in SRC.parent.glob("*.txt") if len(f.stem) == 32 and f.read_text().strip() == f.stem)   # public by design: proves the sender controls the site
API = "https://api.indexnow.org/indexnow"

def changed(days=1):
    since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    pages = [u for u, (_, date) in json.loads((SRC / "lastmod.json").read_text()).items() if date >= since]
    gone = [SITE + p for p, v in json.loads((SRC / "removed.json").read_text()).items() if v["on"] >= since]
    return sorted(set(pages + gone))

def main():
    urls = changed()
    print(len(urls), "changed pages"); print("\n".join(urls))
    if not urls or "--dry-run" in sys.argv: return
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{SITE}/{KEY}.txt", "urlList": urls[:10000]}).encode()
    req = urllib.request.Request(API, data=body, headers={"content-type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: print("IndexNow answered", r.status)      # 200 = received, 202 = received, key check pending
    except urllib.error.HTTPError as e:
        raise SystemExit(f"IndexNow refused the list: {e.code} {e.read()[:300]!r}")

if __name__ == "__main__":
    main()
