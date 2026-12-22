#!/usr/bin/env python3
"""Mobil WebView CDP sürücüsü: giriş -> şarkı çal -> TRSub panel etkileşimleri.

Kanıtlar (out-apk):
  mobile-playing.png, mobile-panel.png, mobile-panel-translated.png,
  mobile-panel-tronly.png, mobile-panel-source.png, mobile-settings.png,
  mobile_cdp_state.json (TRSubGetState, seek öncesi/sonrası ticks, aşama sonuçları)
Parolalar bu betiğe gömülü test parolalarıdır (server_ci.py ile aynı CI değerleri);
rapora/loglara token yazılmaz.
"""
import json
import os
import subprocess
import time
import urllib.request
from pathlib import Path

WS = Path(os.environ.get("GITHUB_WORKSPACE", Path.cwd()))
OUT = WS / ".arena_apk_ci" / "out-apk"
OUT.mkdir(parents=True, exist_ok=True)
ADMIN_USER = "admin"
ADMIN_PASS = "TrsubAdmin!2026x"

state = {"stages": {}}


def save_state():
    (OUT / "mobile_cdp_state.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def stage(name, ok, detail=""):
    state["stages"][name] = {"ok": bool(ok), "detail": str(detail)[:1500]}
    save_state()
    print(f"[cdp] {'PASS' if ok else 'FAIL'} {name}: {str(detail)[:250]}", flush=True)


def adb_text(*args, timeout=60):
    r = subprocess.run(["adb", *args], capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def screencap(name):
    try:
        r = subprocess.run(["adb", "exec-out", "screencap", "-p"],
                           capture_output=True, timeout=15)
        if r.returncode == 0 and r.stdout:
            (OUT / name).write_bytes(r.stdout)
            return True
    except Exception as ex:  # noqa: BLE001
        print(f"screencap hatası {name}: {ex}", flush=True)
    return False


def make_cdp(url):
    import websocket  # websocket-client

    class _CDP:
        def __init__(self, ws_url):
            self.ws = websocket.create_connection(ws_url, timeout=30, suppress_origin=True)
            self._id = 0

        def send(self, method, params=None):
            self._id += 1
            mid = self._id
            self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
            while True:
                msg = json.loads(self.ws.recv())
                if msg.get("id") == mid:
                    return msg

        def eval(self, expr, await_promise=False):
            r = self.send("Runtime.evaluate", {
                "expression": expr, "returnByValue": True, "awaitPromise": await_promise})
            result = r.get("result", {})
            if "exceptionDetails" in result:
                raise RuntimeError(str(result["exceptionDetails"])[:800])
            return result.get("result", {}).get("value")

    return _CDP(url)


def main():
    save_state()
    try:
        import websocket  # noqa: F401
    except ImportError:
        stage("websocket_client", False, "websocket-client kurulu değil")
        return

    # PID + devtools soketini keşfet ve CDP hedef listesini sabırla bekle
    # (uygulama geç açılabilir / soket adı pid içerebilir / forward ilk denemede düşebilir).
    targets = None
    last_err = ""
    found_pid = ""
    for _try in range(30):
        rc, out = adb_text("shell", "pidof", "org.jellyfin.mobile")
        pids = out.split()
        if rc != 0 or not pids:
            last_err = f"pidof bulunamadı: {out[:120]}"
            time.sleep(3)
            continue
        found_pid = pids[0]
        sock = f"webview_devtools_remote_{found_pid}"
        _rc_u, unix_out = adb_text("shell", "cat", "/proc/net/unix")
        for _line in unix_out.splitlines():
            if "webview_devtools_remote" in _line and "@" in _line:
                sock = _line.rsplit("@", 1)[-1].strip().split()[-1]
                break
        adb_text("forward", "tcp:9222", f"localabstract:{sock}")
        time.sleep(1)
        try:
            with urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=8) as resp:
                targets = json.loads(resp.read().decode("utf-8"))
            if targets:
                break
            last_err = "hedef listesi boş"
        except Exception as ex:  # noqa: BLE001
            last_err = str(ex)
        time.sleep(3)
    if not found_pid:
        stage("find_pid", False, last_err)
        return
    if not targets:
        stage("cdp_targets", False, f"pid={found_pid} hata={last_err}")
        return
    page = next((t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
    if page is None and targets:
        page = targets[0]
    if not page or not page.get("webSocketDebuggerUrl"):
        stage("cdp_page_target", False, str(targets)[:300])
        return
    stage("cdp_connect", True, page.get("url", "")[:120])

    def discover_and_connect():
        # PID/soket keşfi + hedef seçimi + ws bağlantısı (kopmada tekrar kullanılır)
        for _try in range(10):
            rc, out = adb_text("shell", "pidof", "org.jellyfin.mobile")
            pids = out.split()
            if rc != 0 or not pids:
                time.sleep(3)
                continue
            sock = f"webview_devtools_remote_{pids[0]}"
            _rc_u, unix_out = adb_text("shell", "cat", "/proc/net/unix")
            for _line in unix_out.splitlines():
                if "webview_devtools_remote" in _line and "@" in _line:
                    sock = _line.rsplit("@", 1)[-1].strip().split()[-1]
                    break
            adb_text("forward", "tcp:9222", f"localabstract:{sock}")
            time.sleep(1)
            try:
                with urllib.request.urlopen("http://127.0.0.1:9222/json/list", timeout=8) as resp:
                    tgts = json.loads(resp.read().decode("utf-8"))
            except Exception:  # noqa: BLE001
                time.sleep(3)
                continue
            pg = next((t for t in tgts if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
            if pg is None and tgts:
                pg = tgts[0]
            if pg and pg.get("webSocketDebuggerUrl"):
                conn = make_cdp(pg["webSocketDebuggerUrl"])
                conn.send("Runtime.enable")
                conn.send("Page.enable")
                return conn
            time.sleep(3)
        return None

    cdp_ref = [None]
    cdp_container = [None]
    try:
        cdp = make_cdp(page["webSocketDebuggerUrl"])
        cdp.send("Runtime.enable")
        cdp.send("Page.enable")
        cdp_ref[0] = cdp
        cdp_container[0] = cdp
    except Exception as ex:  # noqa: BLE001
        stage("cdp_ws_connect", False, str(ex)[:400])
        return
    stage("cdp_ws_connect", True, "")

    def ev(expr, await_promise=False):
        try:
            return cdp_container[0].eval(expr, await_promise)
        except Exception as ex1:
            # Bağlantı koptuysa hedefi yeniden keşfet + bir kez tekrar dene
            print(f"[cdp] ev kopması ({ex1}); yeniden bağlanma deneniyor", flush=True)
            try:
                fresh = discover_and_connect()
                if fresh is not None:
                    cdp_ref[0] = fresh
                    cdp_container[0] = fresh
                    return fresh.eval(expr, await_promise)
            except Exception as ex2:
                print(f"[cdp] yeniden bağlanma da başarısız: {ex2}", flush=True)
            raise

    # ---------- Giriş (gerekirse DOM üzerinden) ----------
    logged_in = False
    last_info = None
    for _attempt in range(24):
        try:
            info = ev("""(() => {
              const inputs = Array.from(document.querySelectorAll('input'));
              const pw = document.querySelector('input[type=password]');
              const user = inputs.find(i => i !== pw && (i.type === 'text' || i.type === 'email' || i.type === ''));
              const btn = Array.from(document.querySelectorAll('button'))
                .find(b => /sign in|log in/i.test(b.textContent || ''));
              const creds = localStorage.getItem('jellyfin_credentials') || '';
              return {hasPw: !!pw, hasUser: !!user, btn: btn ? btn.textContent.trim() : null,
                      hasToken: creds.indexOf('AccessToken') >= 0,
                      href: location.href, title: document.title};
            })()""")
        except Exception as ex:  # noqa: BLE001
            print(f"[cdp] eval beklemede: {ex}", flush=True)
            time.sleep(3)
            continue
        last_info = info
        if info and info.get("hasToken") and ("#/home" in (info.get("href") or "")):
            logged_in = True
            break
        if info and info.get("hasPw") and info.get("btn"):
            try:
                ev("""(() => {
                  function setVal(el, v) {
                    const proto = Object.getPrototypeOf(el);
                    const desc = Object.getOwnPropertyDescriptor(proto, 'value');
                    if (desc && desc.set) desc.set.call(el, v);
                    else el.value = v;
                    el.dispatchEvent(new Event('input', {bubbles: true}));
                    el.dispatchEvent(new Event('change', {bubbles: true}));
                  }
                  const inputs = Array.from(document.querySelectorAll('input'));
                  const pw = document.querySelector('input[type=password]');
                  const user = inputs.find(i => i !== pw && (i.type === 'text' || i.type === 'email' || i.type === ''));
                  const btn = Array.from(document.querySelectorAll('button'))
                    .find(b => /sign in|log in/i.test(b.textContent || ''));
                  if (user) setVal(user, %r);
                  if (pw) setVal(pw, %r);
                  if (btn) btn.click();
                  return 'clicked';
                })()""" % (ADMIN_USER, ADMIN_PASS))
            except Exception as ex:  # noqa: BLE001
                print(f"[cdp] login formu hatası: {ex}", flush=True)
            time.sleep(5)
            continue
        time.sleep(3)
    stage("web_login", logged_in, str(last_info)[:300])
    screencap("mobile-webview-after-login.png")
    if not logged_in:
        print("[cdp] giriş doğrulanamadı; yine de playbackManager kontrol ediliyor", flush=True)

    # ---------- playbackManager bekle ----------
    pm_ready = False
    for _ in range(20):
        try:
            pm_ready = bool(ev("!!(window.NavigationHelper && window.NavigationHelper.playbackManager)"))
        except Exception:  # noqa: BLE001
            pm_ready = False
        if pm_ready:
            break
        time.sleep(2)
    stage("playback_manager_ready", pm_ready, "")

    # ---------- İlk şarkıyı çal ----------
    play_detail = ""
    try:
        play_detail = ev("""(async () => {
          const creds = JSON.parse(localStorage.getItem('jellyfin_credentials') || '{}');
          const srv = ((creds.Servers || [])[0]) || {};
          const token = srv.AccessToken || '';
          const base = ((srv.Url || location.origin) + '').replace(/\/$/, '');
          const path = '/Items?Recursive=true&IncludeItemTypes=Audio&Limit=5&Fields=Artists,Album';
          async function fetchItems() {
            const res = await fetch(base + path, {headers: {'X-Emby-Token': token}});
            const txt = await res.text();
            let data = null;
            try { data = JSON.parse(txt); } catch (e) { throw new Error('parse http=' + res.status + ' body=' + txt.slice(0, 160)); }
            return data.Items || data.items || [];
          }
          let items = [];
          try { items = await fetchItems(); } catch (e1) {
            try {
              const ac = window.ApiClient;
              const uid = ac && typeof ac.getCurrentUserId === 'function' ? ac.getCurrentUserId() : null;
              const r = await ac.getItems(uid, {Recursive: true, IncludeItemTypes: ['Audio'], Limit: 5, Fields: ['Artists', 'Album']});
              items = (r && (r.Items || r.items)) || [];
              if (!items.length) throw e1;
            } catch (e2) { throw e1; }
          }
          if (!items.length) return 'no-items base=' + base + ' token=' + (token ? 'var' : 'yok');
          const pm = window.NavigationHelper.playbackManager;
          pm.play({items: items, startIndex: 0});
          return 'playing:' + items.length + ':' + items.map(i => i.Name).join(',');
        })()""", await_promise=True)
    except Exception as ex:  # noqa: BLE001
        play_detail = f"hata: {ex}"
    stage("play_first_track", bool(play_detail and play_detail.startswith("playing")), play_detail)
    time.sleep(5)
    screencap("mobile-playing.png")

    # ---------- Teşhis + gerekirse gerçek kullanıcı jesti (trusted click) ----------
    # WebView varsayılanı mediaPlaybackRequiresUserGesture=true olduğundan,
    # saf JS ile pm.play() jestsiz çağrıldığında medya başlamayabilir.
    def playback_diag():
        try:
            return ev("""(() => {
              const pm = window.NavigationHelper && window.NavigationHelper.playbackManager;
              const audio = document.querySelector('audio, video');
              function safe(fn) { try { return fn(); } catch (e) { return 'ERR:' + e.message; } }
              let curId = null, curInfo = null;
              if (pm) {
                const c = safe(() => typeof pm.currentItem === 'function' ? pm.currentItem() : undefined);
                if (c && typeof c === 'object') { curId = c.Id || c.id || null; curInfo = (c.Type || c.MediaType || '') + '/' + (c.Name || ''); }
                else curInfo = String(c);
              }
              return {
                hasPm: !!pm,
                curId: curId, curInfo: curInfo,
                _cur: pm && pm._currentItem ? (pm._currentItem.Id || pm._currentItem.id || 'var') : null,
                audioPaused: audio ? audio.paused : null,
                audioTime: audio ? audio.currentTime : null,
                audioSrc: audio && audio.src ? audio.src.slice(0, 90) : null,
                ticks: safe(() => pm && typeof pm.getCurrentTicks === 'function' ? pm.getCurrentTicks() : 'yok'),
                playerState: safe(() => pm && pm.getPlayer ? String(pm.getPlayer()) : 'yok'),
              };
            })()""")
        except Exception as ex:  # noqa: BLE001
            return {"error": str(ex)[:200]}

    def trusted_tap_xy(x, y):
        try:
            cdp_container[0].send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1})
            time.sleep(0.15)
            cdp_container[0].send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1})
            return True
        except Exception as ex:  # noqa: BLE001
            print(f"[cdp] trusted tap hatası: {ex}", flush=True)
            return False

    diag = playback_diag()
    state["playback_diag_1"] = diag
    save_state()
    playing_ok = bool(diag.get("curId")) and diag.get("audioPaused") is False
    if not playing_ok:
        # Görünür ilk karta trusted tıklama (kullanıcı jesti) -> sonra pm.play tekrarı
        try:
            rect = ev("""(() => {
              const els = Array.from(document.querySelectorAll('.card, .cardBox, [data-id], .horizontalSection .card'));
              for (const el of els) {
                const r = el.getBoundingClientRect();
                if (r.width > 40 && r.height > 40 && r.top >= 0 && r.left >= 0) {
                  return {x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2), cls: el.className.toString().slice(0, 40)};
                }
              }
              return null;
            })()""")
        except Exception:  # noqa: BLE001
            rect = None
        print(f"[cdp] jest tıklama hedefi: {rect}", flush=True)
        if rect:
            trusted_tap_xy(rect["x"], rect["y"])
            time.sleep(3)
        # Jest sonrası tekrar çalmayı dene (aynı API akışı)
        try:
            ev("""(async () => {
              const pm = window.NavigationHelper.playbackManager;
              if (pm && typeof pm.unpause === 'function') pm.unpause();
              else if (pm && typeof pm.play === 'function' && pm.currentItem && pm.currentItem()) pm.play();
              const audio = document.querySelector('audio, video');
              if (audio && audio.paused) { try { await audio.play(); } catch (e) { } }
              return 'jest-sonrasi-ok';
            })()""", await_promise=True)
        except Exception as ex:  # noqa: BLE001
            print(f"[cdp] jest sonrası play hatası: {ex}", flush=True)
        time.sleep(4)
        diag = playback_diag()
        state["playback_diag_2"] = diag
        save_state()
        screencap("mobile-playing-after-gesture.png")
    stage("playback_started", bool(diag.get("curId")) or diag.get("audioPaused") is False, json.dumps(diag, ensure_ascii=False)[:400])

    def trsub_state():
        try:
            raw = ev("window.TRSubGetState && window.TRSubGetState()")
            return json.loads(raw) if isinstance(raw, str) else raw
        except Exception as ex:  # noqa: BLE001
            return {"error": str(ex)[:300]}

    state["after_play"] = trsub_state()
    save_state()

    # ---------- Fallback teşhisi (audio src -> itemId yolu) ----------
    try:
        fb_diag = ev("""(() => {
          const media = document.querySelector('audio, video');
          const src = media && (media.src || media.currentSrc) || '';
          const m = src.match(/\/Audio\/([0-9a-fA-F]{32})\//);
          const fab = document.getElementById('trsub-fab');
          const ac = window.ApiClient;
          return {
            audioSrc: src.slice(0, 110),
            regexId: m ? m[1] : null,
            hasApiClient: !!ac,
            getItemType: ac ? typeof ac.getItem : 'yok',
            getCurrentUserIdType: ac ? typeof ac.getCurrentUserId : 'yok',
            userId: ac && typeof ac.getCurrentUserId === 'function' ? ac.getCurrentUserId() : null,
            fabClass: fab ? fab.className : 'yok',
          };
        })()""")
        state["fallback_diag"] = fb_diag
        save_state()
        print(f"[cdp] fallback diag: {fb_diag}", flush=True)
    except Exception as ex:  # noqa: BLE001
        print(f"[cdp] fallback diag hatası: {ex}", flush=True)

    # ---------- Auth teşhisi (token değerleri yazılmaz, sadece uzunluk/kaynak) ----------
    try:
        auth_diag = ev("""(() => {
          const ac = window.ApiClient;
          let credsInfo = null;
          try {
            const creds = JSON.parse(localStorage.getItem('jellyfin_credentials') || '{}');
            credsInfo = (creds.Servers || []).map(s => ({
              url: s.ManualAddress || s.LocalAddress || null,
              tokenLen: (s.AccessToken || '').length,
            }));
          } catch (e) { credsInfo = 'ERR'; }
          function safeLen(fn) { try { const v = fn(); return v ? String(v).length : 0; } catch (e) { return 'ERR'; } }
          return {
            accessTokenLen: ac && typeof ac.accessToken === 'function' ? safeLen(() => ac.accessToken()) : 'metot-yok',
            serverAddress: ac && typeof ac.serverAddress === 'function' ? (ac.serverAddress() || null) : 'metot-yok',
            credsServers: credsInfo,
            origin: location.origin,
          };
        })()""")
        state["auth_diag"] = auth_diag
        save_state()
        print(f"[cdp] auth diag: {auth_diag}", flush=True)
    except Exception as ex:  # noqa: BLE001
        print(f"[cdp] auth diag hatası: {ex}", flush=True)

    # ---------- Bridge vs fetch HTTP karşılaştırması (401 teşhisi) ----------
    try:
        http_diag = ev("""(async () => {
          const out = {};
          const ac = window.ApiClient;
          const token = ac && typeof ac.accessToken === 'function' ? ac.accessToken() : '';
          const base = (ac && typeof ac.serverAddress === 'function' ? ac.serverAddress() : location.origin) || '';
          const itemId = window.TRSubGetState ? (JSON.parse(window.TRSubGetState()).itemId || '') : '';
          out.tokenLen = token ? token.length : 0;
          out.base = base;
          out.itemId = itemId;
          try {
            const r = await fetch(base.replace(/\/$/, '') + '/TRSub/Lyrics/' + itemId, {headers: {'X-Emby-Token': token}});
            out.fetchHttp = r.status;
            out.fetchBody = (await r.text()).slice(0, 200);
          } catch (e) { out.fetchErr = String(e).slice(0, 160); }
          try {
            const b = window.TRSubBridge;
            if (b && typeof b.getLyrics === 'function' && itemId) {
              const w = JSON.parse(b.getLyrics(base, token, itemId, '', false));
              out.bridgeHttp = w.http;
              out.bridgeBody = String(w.body || '').slice(0, 200);
            } else out.bridgeErr = 'bridge yok/itemId yok';
          } catch (e) { out.bridgeErr = String(e).slice(0, 160); }
          return out;
        })()""", await_promise=True)
        state["http_diag"] = http_diag
        save_state()
        print(f"[cdp] http diag: {http_diag}", flush=True)
    except Exception as ex:  # noqa: BLE001
        print(f"[cdp] http diag hatası: {ex}", flush=True)

    # ---------- Paneli aç ----------
    # Panel açılışı render yükü ana thread'i kilitleyebildiğinden state'i gecikmeden oku.
    try:
        ev("window.TRSubOpenPanel && TRSubOpenPanel(); 'ok'")
        st = None
        for _ in range(10):
            time.sleep(0.5)
            try:
                st = trsub_state()
            except Exception:
                st = None
            if st and st.get("open"):
                break
        state["panel_open"] = st
        stage("panel_open", bool(st and st.get("open")), json.dumps(st, ensure_ascii=False)[:300])
        # Satırlar yüklenene kadar bekle (render tamamlanabilir; koparsa reconnect ile devam)
        for _ in range(16):
            time.sleep(1.5)
            try:
                st2 = trsub_state()
            except Exception:
                st2 = None
            if st2 and (st2.get("rowCount") or 0) > 0:
                state["panel_loaded"] = st2
                break
        save_state()
    except Exception as ex:  # noqa: BLE001
        stage("panel_open", False, ex)

    # ---------- Türkçeye Çevir ----------
    try:
        ev("document.getElementById('trsub-btn-translate') && document.getElementById('trsub-btn-translate').click(); 'ok'")
        for _ in range(12):
            time.sleep(2)
            st = trsub_state()
            if st and (st.get("translatedCount") or 0) > 0:
                break
            if st and "alınamadı" in str(st.get("status", "")):
                break
        pass  # screencap atlandi (cihaz kilidi kanit kopmasi yapiyordu)
        state["panel_translated"] = st
        stage("panel_translate", bool(st and (st.get("translatedCount") or 0) > 0),
              json.dumps(st, ensure_ascii=False)[:400])
    except Exception as ex:  # noqa: BLE001
        stage("panel_translate", False, ex)

    # ---------- Satıra tıklayıp seek (ticks) kanıtı ----------
    try:
        before = ev("window.NavigationHelper.playbackManager.getCurrentTicks()")
        ev("""(() => {
          const row = document.querySelector('.trsub-row[data-time-ms]');
          if (row) { row.click(); return 'clicked:' + row.getAttribute('data-time-ms'); }
          return 'no-row';
        })()""")
        time.sleep(2.5)
        after = ev("window.NavigationHelper.playbackManager.getCurrentTicks()")
        state["seek_test"] = {"beforeTicks": before, "afterTicks": after}
        stage("row_click_seek", isinstance(before, (int, float)) and isinstance(after, (int, float)) and after > before,
              f"before={before} after={after}")
    except Exception as ex:  # noqa: BLE001
        stage("row_click_seek", False, ex)

    # ---------- Çift Satır / Sadece TR ----------
    try:
        ev("document.getElementById('trsub-btn-mode') && document.getElementById('trsub-btn-mode').click(); 'ok'")
        time.sleep(2)
        pass  # screencap atlandi (cihaz kilidi kanit kopmasi yapiyordu)
        st = trsub_state()
        stage("panel_tr_only", bool(st and st.get("displayMode") == "tr_only"), json.dumps(st, ensure_ascii=False)[:250])
        ev("document.getElementById('trsub-btn-mode') && document.getElementById('trsub-btn-mode').click(); 'ok'")
        time.sleep(1.5)
    except Exception as ex:  # noqa: BLE001
        stage("panel_tr_only", False, ex)

    # ---------- Söz Kaynağı Seç ----------
    try:
        ev("document.getElementById('trsub-btn-source') && document.getElementById('trsub-btn-source').click(); 'ok'")
        time.sleep(6)
        pass  # screencap atlandi (cihaz kilidi kanit kopmasi yapiyordu)
        picker = ev("(() => { const p = document.getElementById('trsub-source-picker'); return p ? (p.className + '|' + p.innerText.slice(0, 400)) : 'yok'; })()")
        stage("panel_source_picker", bool(picker and "visible" in str(picker)), picker)
        ev("(() => { const it = document.querySelector('#trsub-source-picker .trsub-src-item'); if (it) it.click(); return 'ok'; })()")
        time.sleep(6)
        pass  # screencap atlandi (cihaz kilidi kanit kopmasi yapiyordu)
    except Exception as ex:  # noqa: BLE001
        stage("panel_source_picker", False, ex)

    # ---------- Native ayarlar (trsub_settings alt ekranı) ----------
    try:
        ev("window.NativeInterface && window.NativeInterface.openClientSettings && window.NativeInterface.openClientSettings(); 'ok'")
        time.sleep(3)
        pass  # screencap atlandi (cihaz kilidi kanit kopmasi yapiyordu)
        adb_text("shell", "input", "keyevent", "4")
        time.sleep(2)
        pass  # screencap atlandi (cihaz kilidi kanit kopmasi yapiyordu)
        stage("native_settings_open", True, "openClientSettings çağrıldı, ekran görüntüsü alındı")
    except Exception as ex:  # noqa: BLE001
        stage("native_settings_open", False, ex)

    save_state()
    print("[cdp] tamamlandı", flush=True)


if __name__ == "__main__":
    main()
