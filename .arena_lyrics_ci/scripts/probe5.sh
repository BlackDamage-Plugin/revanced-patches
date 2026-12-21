#!/usr/bin/env bash
set +e
mkdir -p .arena_lyrics_ci/out .arena_lyrics_ci/tmp
OUT=.arena_lyrics_ci/out/probe5.txt
TMP=.arena_lyrics_ci/tmp

{
echo "=== JELLYFIN 12.4 DEB FILES ==="
curl -sSL --max-time 30 "https://repo.jellyfin.org/ubuntu/dists/noble/main/binary-amd64/Packages" -o "$TMP/Packages"
python3 - << 'PYEOF'
txt = open(".arena_lyrics_ci/tmp/Packages").read()
for block in txt.split("\n\n"):
    if "Version: 12.4" in block or ("Version: 12.4" in block):
        lines = [l for l in block.splitlines() if l.startswith(("Package:", "Version:", "Filename:", "Depends:"))]
        print("\n".join(lines))
        print("---")
PYEOF

echo "=== PROVIDER DEEP PROBES ==="
python3 - << 'PYEOF'
import json, urllib.request, urllib.parse, re, http.cookiejar, base64

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def fetch(url, headers=None, timeout=15):
    h = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", errors="replace"), dict(r.headers)

# NetEase raw inspect
try:
    u = "https://music.163.com/api/search/get/web?s=" + urllib.parse.quote("Shape of You Ed Sheeran") + "&type=1&limit=3"
    st, txt, _ = fetch(u, {"Referer": "https://music.163.com/", "Content-Type": "application/x-www-form-urlencoded"})
    d = json.loads(txt)
    res = d.get("result")
    print("NETEASE st=", st, "result type=", type(res).__name__)
    if isinstance(res, dict):
        print("NETEASE result keys=", list(res.keys()))
        songs = res.get("songs") or []
        if songs:
            print("NETEASE s0=", json.dumps(songs[0], ensure_ascii=False)[:1500])
            sid = songs[0].get("id")
            _, ltxt, _ = fetch(f"https://music.163.com/api/song/lyric?id={sid}&lv=1&kv=1&tv=-1", {"Referer": "https://music.163.com/"})
            ld = json.loads(ltxt)
            print("NETEASE lyric ok=", ld.get("code"), "lrc len=", len((ld.get("lrc") or {}).get("lyric") or ""), "head=", ((ld.get("lrc") or {}).get("lyric") or "")[:150].replace("\n", "|"))
except Exception as e:
    print("NETEASE ERR", repr(e))

# Kugou variants
for name, url in [
    ("kugou lyrics.kugou.com/search direct", "https://lyrics.kugou.com/search?ver=1&man=yes&client=pc&keyword=" + urllib.parse.quote("Ed Sheeran - Shape of You")),
    ("kugou complexsearch", "https://complexsearch.kugou.com/v2/search/song?callback=jQuery&keyword=" + urllib.parse.quote("Ed Sheeran Shape of You") + "&page=1&pagesize=5&bitrate=0&isfuzzy=1&inputtype=0&platform=WebFilter&userid=-1&clientver=2000&iscorrection=1&privilege_filter=0"),
    ("kugou songsearch params", "https://songsearch.kugou.com/song_search_v2?callback=jQuery&keyword=" + urllib.parse.quote("Ed Sheeran Shape of You") + "&page=1&pagesize=5&bitrate=0&isfuzzy=1&inputtype=0&platform=WebFilter&userid=-1&clientver=2000&iscorrection=1&privilege_filter=0"),
    ("kugou sogou/msearch", "https://msearch.kugou.com/api/v3/search/song?format=json&keyword=" + urllib.parse.quote("Ed Sheeran Shape of You") + "&page=1&pagesize=5&showtype=1"),
]:
    try:
        st, txt, _ = fetch(url, {"Referer": "https://www.kugou.com/"})
        print(name, "st=", st, "bodyHead=", txt[:900])
        clean = txt.strip()
        if clean.startswith("jQuery") or "(" in clean[:15]:
            clean = clean[clean.index("(")+1:clean.rindex(")")]
        jd = json.loads(clean)
        # find FileHash or hash
        def find_hash(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k.lower() in ("filehash", "hash") and isinstance(v, str) and len(v) == 32:
                        return v, (o.get("SongName") or o.get("songname")), (o.get("Duration") or o.get("duration")), (o.get("SingerName") or o.get("singername"))
                    r = find_hash(v)
                    if r: return r
            elif isinstance(o, list):
                for x in o:
                    r = find_hash(x)
                    if r: return r
            return None
        fh = find_hash(jd)
        print("  -> parsed hash info:", fh)
        if fh and fh[0]:
            h = fh[0]
            lq = "https://lyrics.kugou.com/search?ver=1&man=yes&client=pc&keyword=" + urllib.parse.quote(str(fh[1] or "Shape of You")) + "&hash=" + h
            lst, ltxt, _ = fetch(lq, {"Referer": "https://www.kugou.com/"})
            ld = json.loads(ltxt)
            cands = ld.get("candidates") or []
            print("  -> lyrics.kugou search count=", len(cands), "c0=", {k: cands[0].get(k) for k in ("id","accesskey","duration")} if cands else None)
            if cands:
                c0 = cands[0]
                du = "https://lyrics.kugou.com/download?ver=1&client=pc&id=" + urllib.parse.quote(str(c0["id"])) + "&accesskey=" + urllib.parse.quote(str(c0["accesskey"])) + "&fmt=lrc&charset=utf8"
                dst, dtxt, _ = fetch(du, {"Referer": "https://www.kugou.com/"})
                dd = json.loads(dtxt)
                content = base64.b64decode(dd.get("content") or "").decode("utf-8", errors="replace")
                print("  -> KUGOU LRC OK len=", len(content), "head=", content[:160].replace("\n", "|"))
    except Exception as e:
        body = e.read()[:200] if hasattr(e, "read") else b""
        print(name, "ERR", repr(e), body)

# Genius alternatives
genius_urls = [
    ("genius desktop Chrome117+headers", "https://genius.com/api/search/multi?per_page=5&q=" + urllib.parse.quote("Ed Sheeran Shape of You"), {"Accept": "application/json, text/plain, */*", "Referer": "https://genius.com/", "Sec-Fetch-Site": "same-origin", "Sec-Fetch-Mode": "cors", "Sec-Fetch-Dest": "empty"}),
    ("genius via allorigins", "https://api.allorigins.win/raw?url=" + urllib.parse.quote("https://genius.com/api/search/multi?per_page=5&q=" + urllib.parse.quote("Ed Sheeran Shape of You"), safe="")),
    ("genius via codetabs", "https://api.codetabs.com/v1/proxy?quest=" + urllib.parse.quote("https://genius.com/api/search/multi?per_page=5&q=" + urllib.parse.quote("Ed Sheeran Shape of You"), safe="")),
    ("genius via r.jina.ai", "https://r.jina.ai/https://genius.com/api/search/multi?q=" + urllib.parse.quote("Ed Sheeran Shape of You")),
]
for name, url, *rest in genius_urls:
    hdrs = rest[0] if rest else {}
    try:
        st, txt, _ = fetch(url, hdrs, timeout=22)
        print(name, "st=", st, "len=", len(txt), "body=", txt[:1000])
    except Exception as e:
        body = e.read()[:300] if hasattr(e, "read") else b""
        print(name, "ERR", repr(e), body[:200])

# Genius HTML extraction test via working method (r.jina.ai markdown or allorigins HTML)
if True:
    # test r.jina.ai markdown of a known song page url or search url
    for name, url in [
        ("jina genius search html", "https://r.jina.ai/https://genius.com/search?q=" + urllib.parse.quote("Shape of You")),
        ("allorigins genius lyrics guess", "https://api.allorigins.win/raw?url=" + urllib.parse.quote("https://genius.com/Ed-sheeran-shape-of-you-lyrics", safe="")),
    ]:
        try:
            st, txt, _ = fetch(url, {"Accept": "text/plain"}, timeout=25)
            has_lrc_div = 'data-lyrics-container="true"' in txt or "data-lyrics-container" in txt
            print(name, "st=", st, "len=", len(txt), "lyricsDiv=", has_lrc_div, "snippet=", txt[:600].replace("\n", " "))
        except Exception as e:
            print(name, "ERR", repr(e))

# Musixmatch alternatives
try:
    st, txt, hd = fetch("https://apic-desktop.musixmatch.com/ws/1.1/token.get?app_id=web-desktop-app-v1.0&format=json", {"Cookie": "", "Origin": "https://www.musixmatch.com", "Referer": "https://www.musixmatch.com/"})
    print("MUSIXMATCH token.get", st, txt[:600])
    td = json.loads(txt)
    tok = (td.get("message", {}).get("body", {}) or {}).get("user_token")
    if tok:
        mu = "https://apic-desktop.musixmatch.com/ws/1.1/macro.subtitles.get?format=json&namespace=lyrics-r2&subtitle_format=lrc&column[number]=8&q_track=" + urllib.parse.quote("Shape of You") + "&q_artist=" + urllib.parse.quote("Ed Sheeran") + "&app_id=web-desktop-app-v1.0&usertoken=" + urllib.parse.quote(tok)
        try:
            st2, txt2, _ = fetch(mu, {"Referer": "https://www.musixmatch.com/", "Cookie": "x-mxm-token-guid=" + tok})
            print("MUSIXMATCH macro with token", st2, txt2[:1500])
        except Exception as e:
            body = e.read()[:300] if hasattr(e, "read") else b""
            print("MUSIXMATCH macro with token ERR", repr(e), body)
except Exception as e:
    body = e.read()[:300] if hasattr(e, "read") else b""
    print("MUSIXMATCH token.get ERR", repr(e), body)
PYEOF
} > "$OUT" 2>&1
echo "probe5 done"
