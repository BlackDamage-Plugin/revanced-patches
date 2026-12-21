#!/usr/bin/env bash
set +e
mkdir -p .arena_lyrics_ci/out
OUT=.arena_lyrics_ci/out/probe6.txt
python3 - > "$OUT" 2>&1 << 'PYEOF'
import json, urllib.request, urllib.parse, base64
from concurrent.futures import ThreadPoolExecutor

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def fetch(url, method="GET", data=None, headers=None, timeout=8):
    h = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}
    if headers:
        h.update(headers)
    body = data.encode("utf-8") if isinstance(data, str) else data
    if body is not None and "Content-Type" not in h:
        h["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=h, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", errors="replace")

def safe(label, fn):
    try:
        fn()
    except Exception as e:
        body = e.read()[:250].decode("utf-8", errors="replace") if hasattr(e, "read") else ""
        print(f"[{label}] ERR {e!r} body={body}", flush=True)

def netease():
    print("--- NETEASE ---", flush=True)
    st, t = fetch("https://music.163.com/api/search/get/web?s=hello&type=1&limit=1", headers={"Referer": "https://music.163.com/", "Cookie": "os=pc; appver=2.10.12"})
    print("netease GET /get/web:", st, t[:300], flush=True)
    st2, t2 = fetch("https://music.163.com/api/cloudsearch/pc", method="POST", data="s=" + urllib.parse.quote("Ed Sheeran Shape of You") + "&type=1&limit=5&offset=0", headers={"Referer": "https://music.163.com/", "Cookie": "os=pc; appver=2.10.12"})
    print("netease POST cloudsearch:", st2, t2[:250], flush=True)
    d = json.loads(t2)
    songs = (d.get("result") or {}).get("songs") or []
    for s in songs[:3]:
        print("  song:", s.get("id"), s.get("name"), "dt=", s.get("duration", s.get("dt")), "ar=", [a.get("name") for a in (s.get("ar") or s.get("artists") or []) if isinstance(a, dict)], flush=True)
    if songs:
        sid = songs[0]["id"]
        st3, lt = fetch(f"https://music.163.com/api/song/lyric?id={sid}&lv=1&kv=1&tv=-1&yv=0", headers={"Referer": f"https://music.163.com/song?id={sid}", "Cookie": "os=pc; appver=2.10.12"})
        ld = json.loads(lt)
        lrc = (ld.get("lrc") or {}).get("lyric") or ""
        tly = (ld.get("tlyric") or {}).get("lyric") or ""
        print(f"netease lyric http={st3} code={ld.get('code')} lrcLen={len(lrc)} tlyricLen={len(tly)} head={lrc[:160]!r}", flush=True)
    # also GET /api/search/get (non web)
    st4, t4 = fetch("https://music.163.com/api/search/get?s=" + urllib.parse.quote("Ed Sheeran Shape of You") + "&type=1&limit=3&offset=0", headers={"Referer": "https://music.163.com/", "Cookie": "os=pc; appver=2.10.12"})
    print("netease GET /api/search/get:", st4, t4[:500], flush=True)

def musixmatch():
    print("--- MUSIXMATCH ---", flush=True)
    _, tt = fetch("https://apic-desktop.musixmatch.com/ws/1.1/token.get?app_id=web-desktop-app-v1.0&format=json")
    tok = json.loads(tt)["message"]["body"]["user_token"]
    print("tok prefix/len:", tok[:4], len(tok), flush=True)
    base = "https://apic-desktop.musixmatch.com/ws/1.1/"
    hdrs = {"Referer": "https://www.musixmatch.com/", "Origin": "https://www.musixmatch.com"}
    # 1. track.search
    u1 = base + "track.search?format=json&page_size=3&page=1&app_id=web-desktop-app-v1.0&usertoken=" + urllib.parse.quote(tok) + "&q_track=" + urllib.parse.quote("Shape of You") + "&q_artist=" + urllib.parse.quote("Ed Sheeran")
    st, t = fetch(u1, headers=hdrs)
    print("track.search st=", st, "body[:700]=", t[:700], flush=True)
    tracks = (json.loads(t).get("message", {}).get("body", {}) or {}).get("track_list", [])
    tid = None
    if tracks and isinstance(tracks[0], dict):
        tr = tracks[0].get("track", {})
        tid = tr.get("track_id")
        print("tid=", tid, tr.get("track_name"), tr.get("artist_name"), "has_lyrics=", tr.get("has_lyrics"), "has_subtitles=", tr.get("has_subtitles"), "restricted=", tr.get("restricted"), flush=True)
    if tid:
        for name, path in [
            ("track.subtitle.get", f"track.subtitle.get?format=json&subtitle_format=lrc&track_id={tid}&app_id=web-desktop-app-v1.0&usertoken={tok}"),
            ("track.lyrics.get", f"track.lyrics.get?format=json&track_id={tid}&app_id=web-desktop-app-v1.0&usertoken={tok}"),
            ("matcher.subtitle.get", f"matcher.subtitle.get?format=json&subtitle_format=lrc&q_track=" + urllib.parse.quote("Shape of You") + "&q_artist=" + urllib.parse.quote("Ed Sheeran") + f"&app_id=web-desktop-app-v1.0&usertoken={tok}"),
        ]:
            st2, t2 = fetch(base + path, headers=hdrs)
            print(name, "st=", st2, "body[:700]=", t2[:700], flush=True)
    # also test token.get with different app_id (mac desktop / web)
    for app_id in ["mac-ios-v2.0", "web-desktop-app-v1.0"]:
        try:
            _, tt2 = fetch(f"https://apic-desktop.musixmatch.com/ws/1.1/token.get?app_id={app_id}&format=json")
            tok2 = json.loads(tt2)["message"]["body"]["user_token"]
            u_ts = f"https://apic-desktop.musixmatch.com/ws/1.1/track.search?format=json&page_size=3&page=1&app_id={app_id}&usertoken={tok2}&q_track=" + urllib.parse.quote("Shape of You") + "&q_artist=" + urllib.parse.quote("Ed Sheeran")
            stx, tx = fetch(u_ts, headers={"Cookie": f"mxm_bab={tok2}", "User-Agent": UA})
            print(f"track.search app_id={app_id} tokLen={len(tok2)} st={stx} body[:500]={tx[:500]}", flush=True)
        except Exception as ee:
            print(f"track.search app_id={app_id} ERR {ee!r}", flush=True)

def genius():
    print("--- GENIUS ALT ---", flush=True)
    for label, url in [
        ("api.genius.com/search no token", "https://api.genius.com/search?q=" + urllib.parse.quote("Shape of You")),
        ("lyrics.ovh", "https://api.lyrics.ovh/v1/Ed%20Sheeran/Shape%20of%20You"),
        ("musixmatch lyricsmirror musix", "https://api.lyrics.ovh/v1/Adele/Hello"),
    ]:
        st, t = fetch(url, timeout=8)
        print(label, "st=", st, "len=", len(t), "head=", t[:250].replace("\n", " | "), flush=True)

with ThreadPoolExecutor(max_workers=4) as ex:
    fs = [ex.submit(safe, "netease", netease), ex.submit(safe, "musixmatch", musixmatch), ex.submit(safe, "genius", genius)]
    for f in fs:
        f.result()
print("DONE", flush=True)
PYEOF
