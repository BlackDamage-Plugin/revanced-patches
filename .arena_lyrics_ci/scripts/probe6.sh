#!/usr/bin/env bash
set +e
mkdir -p .arena_lyrics_ci/out
OUT=.arena_lyrics_ci/out/probe7.txt
python3 - > "$OUT" 2>&1 << 'PYEOF'
import json, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def fetch(url, headers=None, timeout=10):
    h = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.musixmatch.com/"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", errors="replace")

def run(name, fn):
    try:
        fn()
    except Exception as e:
        b = e.read()[:250].decode("utf-8", errors="replace") if hasattr(e, "read") else ""
        print(f"[{name}] ERR {e!r} body={b}", flush=True)

def mxm_one(app_id, token_in_cookie):
    _, tt = fetch(f"https://apic-desktop.musixmatch.com/ws/1.1/token.get?app_id={app_id}&format=json")
    tok = json.loads(tt)["message"]["body"]["user_token"]
    def get(path):
        sep = "&" if "?" in path else "?"
        u = f"https://apic-desktop.musixmatch.com/ws/1.1/{path}{sep}app_id={app_id}"
        h = {}
        if not token_in_cookie:
            u += f"&usertoken={urllib.parse.quote(tok)}"
        else:
            h["Cookie"] = f"x-mxm-token-guid={tok}; mxm_bab={tok}"
        return fetch(u, headers=h)

    st, t = get("track.search?format=json&page_size=5&page=1&q=" + urllib.parse.quote("Ed Sheeran Shape of You"))
    d = json.loads(t)
    body = d.get("message", {}).get("body") or {}
    tl = body.get("track_list") or []
    print(f"MXM app={app_id} cookieTok={token_in_cookie} search status={d['message']['header'].get('status_code')} count={len(tl)}", flush=True)
    tids = []
    for item in tl[:3]:
        tr = item.get("track", {}) if isinstance(item, dict) else {}
        print("   ->", tr.get("track_id"), tr.get("track_name"), "|", tr.get("artist_name"), "| restricted=", tr.get("restricted"), flush=True)
        if tr.get("track_id"):
            tids.append(tr["track_id"])
    if tids:
        tid = tids[0]
        for fmt in ("lrc", "mxm"):
            st2, t2 = get(f"track.subtitle.get?format=json&track_id={tid}&subtitle_format={fmt}")
            print(f"   track.subtitle.get({fmt}) body={t2[:350]}", flush=True)
        st3, t3 = get(f"track.lyrics.get?format=json&track_id={tid}")
        print(f"   track.lyrics.get body={t3[:420]}", flush=True)

def t_ovh(label, url):
    st, t = fetch(url, headers={"User-Agent": UA}, timeout=10)
    print(f"{label}: st={st} len={len(t)} body={t[:220]!r}", flush=True)

with ThreadPoolExecutor(max_workers=5) as ex:
    fs = [
        ex.submit(run, "mxm1", lambda: mxm_one("web-desktop-app-v1.0", False)),
        ex.submit(run, "mxm2", lambda: mxm_one("web-desktop-app-v1.0", True)),
        ex.submit(run, "mxm3", lambda: mxm_one("mac-desktop-app-v1.0", False)),
        ex.submit(run, "ovh1", lambda: t_ovh("lyrics.ovh Ed Sheeran Shape of You", "https://api.lyrics.ovh/v1/Ed%20Sheeran/Shape%20of%20You")),
        ex.submit(run, "ovh2", lambda: t_ovh("lyrics.ovh Adele Hello", "https://api.lyrics.ovh/v1/Adele/Hello")),
    ]
    for f in fs:
        f.result()
print("DONE", flush=True)
PYEOF
