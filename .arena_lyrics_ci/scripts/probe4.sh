#!/usr/bin/env bash
set +e
mkdir -p .arena_lyrics_ci/out .arena_lyrics_ci/tmp
OUT=.arena_lyrics_ci/out/probe4.txt
TMP=.arena_lyrics_ci/tmp
UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

{
echo "=== MODERN ANDROID PREFERENCES SOURCES ==="
curl -sSL --max-time 30 -o "$TMP/map-sources.jar" \
  https://repo.maven.apache.org/maven2/de/maxr1998/modernandroidpreferences/2.4.0-beta2/modernandroidpreferences-2.4.0-beta2-sources.jar
mkdir -p "$TMP/map"
unzip -oq "$TMP/map-sources.jar" -d "$TMP/map" 2>&1
find "$TMP/map" -name "*.kt" | sort
echo "--- subScreen / dialog / input definitions ---"
grep -rn "fun .*subScreen\|fun .*Screen\|fun .*editText\|fun .*text\|fun .*Dialog\|fun .*choice\|fun .*checkBox\|fun .*pref(" "$TMP/map" | head -60
for f in $(grep -rln "fun .*subScreen" "$TMP/map"); do
  echo "=== FILE $f ==="
  cat "$f" | head -150
done

echo "=== DOTNET VERSIONS ==="
dotnet --list-sdks
dotnet --list-runtimes | head -30

echo "=== JELLYFIN REPO UBUNTU NOBLE PACKAGES ==="
curl -sSL --max-time 30 "https://repo.jellyfin.org/ubuntu/dists/noble/main/binary-amd64/Packages" -o "$TMP/Packages"
grep -E "^(Package|Version|Filename):" "$TMP/Packages" | grep -B 2 -A 1 "12\.4\|jellyfin" | head -80

echo "=== LYRIC PROVIDER LIVE PROBES (Python) ==="
python3 - << 'PYEOF'
import json, urllib.request, urllib.parse, re, http.cookiejar, base64

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

def get(url, headers=None, timeout=15):
    h = {"User-Agent": UA, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9"}
    if headers:
        h.update(headers)
    req = urllib.request.Request(url, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(), dict(r.headers)

# 1. LRCLIB
try:
    u = "https://lrclib.net/api/get?track_name=" + urllib.parse.quote("Shape of You") + "&artist_name=" + urllib.parse.quote("Ed Sheeran") + "&album_name=" + urllib.parse.quote("Divide") + "&duration=263"
    st, b, _ = get(u)
    d = json.loads(b)
    print("LRCLIB /api/get", st, "keys=", list(d.keys()), "duration=", d.get("duration"), "syncedHead=", (d.get("syncedLyrics") or "")[:160].replace("\n", "|"))
    u2 = "https://lrclib.net/api/search?track_name=" + urllib.parse.quote("Hello") + "&artist_name=" + urllib.parse.quote("Adele")
    st2, b2, _ = get(u2)
    arr = json.loads(b2)
    print("LRCLIB /api/search", st2, "count=", len(arr), "item0keys=", list(arr[0].keys()) if arr else None)
except Exception as e:
    print("LRCLIB ERR", repr(e))

# 2. NETEASE
try:
    u = "https://music.163.com/api/search/get/web?s=" + urllib.parse.quote("Ed Sheeran Shape of You") + "&type=1&limit=5"
    st, b, _ = get(u, {"Referer": "https://music.163.com/", "Content-Type": "application/x-www-form-urlencoded"})
    d = json.loads(b)
    songs = d.get("result", {}).get("songs", [])
    print("NETEASE search", st, "code=", d.get("code"), "count=", len(songs))
    if songs:
        s0 = songs[0]
        print("NETEASE song0 keys=", list(s0.keys()), "id=", s0.get("id"), "name=", s0.get("name"), "duration=", s0.get("duration"), "artists=", [a.get("name") for a in s0.get("artists", [])])
        lu = f"https://music.163.com/api/song/lyric?id={s0['id']}&lv=1&kv=1&tv=-1"
        lst, lb, _ = get(lu, {"Referer": "https://music.163.com/"})
        ld = json.loads(lb)
        print("NETEASE lyric", lst, "keys=", list(ld.keys()), "lrc keys=", list(ld.get("lrc", {}).keys()), "lyricHead=", (ld.get("lrc", {}).get("lyric") or "")[:200].replace("\n", "|"))
except Exception as e:
    print("NETEASE ERR", repr(e))

# 3. KUGOU
try:
    ku = "https://songsearch.kugou.com/song_search_v2?keyword=" + urllib.parse.quote("Ed Sheeran Shape of You") + "&page=1&pagesize=5&platform=WebFilter"
    st, b, _ = get(ku, {"Referer": "https://www.kugou.com/"})
    kd = json.loads(b)
    info = kd.get("data", {}).get("lists", [])
    print("KUGOU search1", st, "status=", kd.get("status"), "count=", len(info))
    if not info:
        ku_alt = "https://www.kugou.com/api/v3/search/song?keyword=" + urllib.parse.quote("Ed Sheeran Shape of You") + "&page=1&pagesize=5&plat=0&sver=5"
        st, b, _ = get(ku_alt, {"Referer": "https://www.kugou.com/"})
        kd = json.loads(b)
        info = kd.get("data", {}).get("info", [])
        print("KUGOU search_alt", st, "status=", kd.get("status"), "count=", len(info))
    if info:
        s0 = info[0]
        print("KUGOU item0 keys=", list(s0.keys()))
        h = s0.get("FileHash") or s0.get("hash") or ""
        print("KUGOU hash=", h, "Duration=", s0.get("Duration") or s0.get("duration"), "SongName=", s0.get("SongName") or s0.get("songname"), "SingerName=", s0.get("SingerName") or s0.get("singername"))
        lq = "https://lyrics.kugou.com/search?ver=1&man=yes&client=pc&keyword=" + urllib.parse.quote("Shape of You") + "&hash=" + urllib.parse.quote(str(h))
        lst, lb, _ = get(lq, {"Referer": "https://www.kugou.com/"})
        ld = json.loads(lb)
        cands = ld.get("candidates", [])
        print("KUGOU lyric search", lst, "status=", ld.get("status"), "count=", len(cands), "cand0=", {k: cands[0].get(k) for k in ("id","accesskey","song","duration","filepath")} if cands else None)
        if cands:
            c0 = cands[0]
            du = "https://lyrics.kugou.com/download?ver=1&client=pc&id=" + urllib.parse.quote(str(c0["id"])) + "&accesskey=" + urllib.parse.quote(str(c0["accesskey"])) + "&fmt=lrc&charset=utf8"
            dst, db, _ = get(du, {"Referer": "https://www.kugou.com/"})
            dd = json.loads(db)
            content = base64.b64decode(dd.get("content") or "").decode("utf-8", errors="replace")
            print("KUGOU download", dst, "keys=", list(dd.keys()), "decodedHead=", content[:180].replace("\n", "|"))
except Exception as e:
    print("KUGOU ERR", repr(e))

# 4. GENIUS
try:
    gu = "https://genius.com/api/search/multi?q=" + urllib.parse.quote("Shape of You") + "&per_page=3"
    st, b, _ = get(gu, {"Accept": "application/json"})
    gd = json.loads(b)
    hits = gd.get("response", {}).get("sections", [{}])[0].get("hits", []) if gd.get("response", {}).get("sections") else []
    print("GENIUS api", st, "hitsLen=", len(hits))
except Exception as e:
    print("GENIUS api ERR", repr(e))
try:
    # fallback: public HTML search via Genius songs page or genius api with cookies
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    req = urllib.request.Request("https://genius.com/", headers={"User-Agent": UA, "Accept": "text/html"})
    try:
        r = opener.open(req, timeout=12)
        print("GENIUS home", r.status)
    except Exception as e2:
        print("GENIUS home ERR", repr(e2))
except Exception as e:
    print("GENIUS cookie ERR", repr(e))

# 5. MUSIXMATCH
try:
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    req = urllib.request.Request("https://www.musixmatch.com/search/Shape%20of%20You", headers={"User-Agent": UA, "Accept": "text/html"})
    try:
        r = opener.open(req, timeout=15)
        html = r.read().decode("utf-8", errors="replace")
        print("MUSIXMATCH search page", r.status, "len=", len(html), "titleMatch=", re.findall(r"track\.([0-9]+)\.html|track_id[\"'=: ]+([0-9]+)", html)[:5], "hasUserToken=", "usertoken" in html)
        t = re.search(r'"usertoken"\s*:\s*"([^"]+)"', html)
        print("MUSIXMATCH token found=", bool(t))
    except Exception as e2:
        print("MUSIXMATCH search page ERR", repr(e2))
    # legacy public API ws/1.1/track.search
    mu = "https://api.musixmatch.com/ws/1.1/track.search?q_track=" + urllib.parse.quote("Shape of You") + "&q_artist=" + urllib.parse.quote("Ed Sheeran") + "&page_size=1&apikey=bf6c2b8a5a5b0d0b0d0b0d0b0d0b0d0b"
    # do NOT use fake key — try macro without key to see exact error
    mu2 = "https://www.musixmatch.com/ws/1.1/macro.subtitles.get?format=json&namespace=lyrics-r2&column%5Bnumber%5D=6&q_artist=" + urllib.parse.quote("Ed Sheeran") + "&q_track=" + urllib.parse.quote("Shape of You")
    try:
        st, b, hd = get(mu2, {"Referer": "https://www.musixmatch.com/", "Accept": "application/json"})
        print("MUSIXMATCH macro", st, b[:600])
    except Exception as e3:
        body = e3.read()[:300] if hasattr(e3, "read") else b""
        print("MUSIXMATCH macro ERR", repr(e3), body)
except Exception as e:
    print("MUSIXMATCH ERR", repr(e))
PYEOF
} > "$OUT" 2>&1
echo "probe4 written"
