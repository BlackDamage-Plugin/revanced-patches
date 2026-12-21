#!/usr/bin/env python3
"""Runner üzerinde çalışan canlı Jellyfin 12.4 + TRSub eklentisi uçtan uca test aracı.

Mock edilen TEK şey LLM çeviri servisidir (127.0.0.1 üzerinde dinleyen yerel mock sunucu).
Şarkı sözü kaynakları (lrclib, netease, kugou, genius, musixmatch) GERÇEK dış servislere istek atar!
Sunucu Jellyfin 12.4 runner üzerinde localhost:8096 üzerinde çalışır.
Hiçbir API anahtarı / secret raporlara ve loglara açık yazılmaz.
"""
import base64
import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OUT_DIR = Path(os.environ.get("CI_OUT_DIR", "/tmp/ci-out"))
OUT_DIR.mkdir(parents=True, exist_ok=True)

JF_URL = "http://localhost:8096"
JF_LIVE = Path("/tmp/jf-live")
PLUGIN_GUID = "7c1f3a92-5b6e-4d21-9a47-2f8c6e0b1d55"
ADMIN_NAME = "admin"
ADMIN_PASS = "TrsubAdmin!2026x"
MUSIC_NAME = "musicfan"
MUSIC_PASS = "MusicFan!2026x"
MASK = "••••••••"

summary = {"steps": {}, "ok": True}
admin_token = None
music_token = None
AUTH_HEADER = "MediaBrowser Client=\"TRSubCI\", Device=\"CI\", DeviceId=\"trsub-ci-runner-01\", Version=\"1.0.0\""


def log(msg):
    print(f"[server-ci] {msg}", flush=True)


def http(method, path, body=None, token=None, headers=None, timeout=45, raw_body=False):
    url = path if path.startswith("http://") or path.startswith("https://") else JF_URL + path
    hdrs = {"Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    data = None
    if body is not None:
        if raw_body:
            data = body if isinstance(body, (bytes, bytearray)) else str(body).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/octet-stream")
        else:
            data = json.dumps(body).encode("utf-8")
            hdrs.setdefault("Content-Type", "application/json")
    if token:
        hdrs["X-Emby-Token"] = token
        hdrs["Authorization"] = f'MediaBrowser Token="{token}"'
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            content = resp.read()
            ct = resp.headers.get("Content-Type", "")
            if "application/json" in ct or (content[:1] in (b"{", b"[")):
                try:
                    return resp.status, json.loads(content.decode("utf-8", errors="replace")), resp.headers
                except Exception:
                    return resp.status, content.decode("utf-8", errors="replace"), resp.headers
            return resp.status, content.decode("utf-8", errors="replace"), resp.headers
    except urllib.error.HTTPError as e:
        try:
            b = e.read().decode("utf-8", errors="replace")
        except Exception:
            b = ""
        return e.code, b[:500], {}
    except Exception as e:
        return 0, str(e), {}


def run(cmd, timeout=300, check=False):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode != 0:
        raise RuntimeError(f"command failed ({p.returncode}): {cmd}\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
    return p


def get_ci(d, *keys, default=None):
    if not isinstance(d, dict):
        return default
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    lowered = {str(k).lower(): v for k, v in d.items()}
    for k in keys:
        if k.lower() in lowered and lowered[k.lower()] is not None:
            return lowered[k.lower()]
    return default


def write_json(name, data):
    p = OUT_DIR / name
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_step(key, ok, detail, extra=None):
    summary["steps"][key] = {"ok": bool(ok), "detail": detail, **(extra or {})}
    if not ok:
        summary["ok"] = False
    write_json("e1_e4_summary.json", summary)
    log(f"{'PASS' if ok else 'FAIL'} {key}: {detail}")


# ---------------------------------------------------------------------------
# Jellyfin kurulumu ve süreç yönetimi
# ---------------------------------------------------------------------------
def find_jellyfin_bin_and_web():
    p = run("dpkg -L jellyfin-server 2>/dev/null; which jellyfin 2>/dev/null || true")
    candidates = [l.strip() for l in p.stdout.splitlines() if l.strip()]
    candidates += ["/usr/lib/jellyfin/bin/jellyfin", "/usr/bin/jellyfin"]
    bin_path = None
    for c in candidates:
        cp = Path(c)
        if cp.is_file():
            try:
                with open(cp, "rb") as f:
                    magic = f.read(4)
                # ELF veya dotnet wrapper çalıştırılabilir dosya
                if magic == b"\x7fELF" or str(cp).startswith("/usr/lib/jellyfin/bin"):
                    if cp.name == "jellyfin":
                        bin_path = str(cp)
                        break
            except Exception:
                pass
    for c in candidates:
        if c == "/usr/lib/jellyfin/bin/jellyfin" and Path(c).exists() and bin_path is None:
            bin_path = c

    pw = run("dpkg -L jellyfin-web 2>/dev/null | grep 'index.html$' | head -5")
    web_dir = None
    for line in pw.stdout.splitlines():
        lp = Path(line.strip())
        if lp.is_file():
            # dist/index.html veya root index.html -> parent ya da parent
            web_dir = str(lp.parent)
            if (lp.parent / "main.jellyfin.bundle.js").exists() or any(lp.parent.glob("*.js")):
                break
    if not web_dir:
        for guess in ["/usr/share/jellyfin-web", "/usr/share/jellyfin-web/dist", "/usr/lib/jellyfin-web"]:
            if Path(guess).exists():
                web_dir = guess
                break
    return bin_path, web_dir


def install_jellyfin():
    run("sudo systemctl stop jellyfin.service || true", timeout=60)
    run("sudo systemctl disable jellyfin.service || true", timeout=60)
    run("sudo fuser -k 8096/tcp || true")

    repo_root = "https://repo.jellyfin.org/ubuntu"
    pkgs_local = Path("/tmp/jf-Packages")
    got_packages = False
    for purl in [
        f"{repo_root}/dists/noble/main/binary-amd64/Packages",
        f"{repo_root}/dists/noble/main/binary-amd64/Packages.gz",
    ]:
        r = run(f"curl -A 'Debian APT-HTTP/1.3 (2.7.14)' -fsSL --max-time 60 '{purl}' -o '{pkgs_local}'", timeout=90)
        log(f"Packages indirme ({purl}) rc={r.returncode}")
        if r.returncode == 0 and pkgs_local.exists() and pkgs_local.stat().st_size > 1000:
            raw = pkgs_local.read_bytes()
            if purl.endswith(".gz"):
                import gzip
                try:
                    raw = gzip.decompress(raw)
                    pkgs_local.write_bytes(raw)
                except Exception as ex:
                    log(f"gzip çözümlenemedi: {ex}")
                    continue
            got_packages = True
            break

    stanzas = []
    if got_packages:
        txt = pkgs_local.read_text(encoding="utf-8", errors="replace")
        for block in txt.split("\n\n"):
            st = {}
            for line in block.splitlines():
                if ": " in line and not line.startswith(" "):
                    k, v = line.split(": ", 1)
                    st[k.strip()] = v.strip()
            if st.get("Package"):
                stanzas.append(st)

    srv_st = [x for x in stanzas if x.get("Package") == "jellyfin-server" and "12.4" in x.get("Version", "")]
    srv_st.sort(key=lambda x: (1 if "ubu2404" in x.get("Version", "") else 0, x.get("Version", "")), reverse=True)
    web_st = [x for x in stanzas if x.get("Package") == "jellyfin-web" and "12.4" in x.get("Version", "")]
    ff_st = [x for x in stanzas if x.get("Package") == "jellyfin-ffmpeg8"]
    ff_st.sort(key=lambda x: x.get("Version", ""), reverse=True)
    write_json("jellyfin_pool_list.json", [
        {"package": x.get("Package"), "version": x.get("Version"), "filename": x.get("Filename")}
        for x in (srv_st + web_st + ff_st[:3])
    ])

    urls = {}
    if srv_st:
        chosen_srv = srv_st[0]
        sver = chosen_srv.get("Version")
        fn = chosen_srv.get("Filename", "")
        urls["server"] = f"{repo_root}/" + fn.lstrip("/") if fn else ""
        w_match = [x for x in web_st if x.get("Version") == sver] or web_st
        if w_match:
            wfn = w_match[0].get("Filename", "")
            if wfn:
                urls["web"] = f"{repo_root}/" + wfn.lstrip("/")

    if ff_st and ff_st[0].get("Filename"):
        urls["ffmpeg"] = repo_root + "/" + ff_st[0]["Filename"].lstrip("/")

    # Yedek doğrudan 12.4+ubu2404 adayları (probe5 kanıtlı pool yolu)
    if not urls.get("server"):
        urls["server"] = f"{repo_root}/pool/main/j/jellyfin/jellyfin-server_12.4+ubu2404_amd64.deb"
    if not urls.get("web"):
        urls["web"] = f"{repo_root}/pool/main/j/jellyfin/jellyfin-web_12.4+ubu2404_all.deb"

    log(f"Kurulacak .deb URL'leri: {urls}")
    debs_dir = Path("/tmp/jf-debs")
    debs_dir.mkdir(parents=True, exist_ok=True)
    deb_paths = []
    for key in ("server", "web", "ffmpeg"):
        url = urls.get(key)
        if not url:
            continue
        dest = debs_dir / os.path.basename(url)
        r = run(f"curl -A 'Debian APT-HTTP/1.3 (2.7.14)' -fsSL --retry 3 --max-time 300 '{url}' -o '{dest}'", timeout=320)
        if r.returncode != 0:
            save_step("install_jellyfin", False, f"İndirme başarısız ({key}): {url} -> {r.stderr[-300:]}")
            return False
        deb_paths.append(str(dest))

    run("sudo apt-get update -qq", timeout=300)
    deb_args = " ".join(f"'{x}'" for x in deb_paths)
    p = run(f"sudo DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends {deb_args}", timeout=600)
    (OUT_DIR / "apt-install.log").write_text(p.stdout[-15000:] + "\n--- STDERR ---\n" + p.stderr[-8000:], encoding="utf-8")
    if p.returncode != 0:
        log("apt-get install hata verdi, dpkg + apt-get -f yedeği deneniyor")
        p2 = run(f"sudo dpkg -i {deb_args} || true", timeout=300)
        p3 = run("sudo DEBIAN_FRONTEND=noninteractive apt-get install -f -y --no-install-recommends", timeout=600)
        with (OUT_DIR / "apt-install.log").open("a", encoding="utf-8") as f:
            f.write("\n--- dpkg ---\n" + p2.stdout[-8000:] + "\n" + p2.stderr[-4000:])
            f.write("\n--- apt -f ---\n" + p3.stdout[-8000:] + "\n" + p3.stderr[-4000:])
        if p3.returncode != 0:
            save_step("install_jellyfin", False, f"apt-get install başarısız rc={p.returncode}, apt -f rc={p3.returncode}")
            return False

    bin_path, web_dir = find_jellyfin_bin_and_web()
    write_json("jellyfin_paths.json", {"bin": bin_path, "web": web_dir, "urls": urls})
    ok = bin_path is not None and Path(bin_path).exists()
    save_step("install_jellyfin", ok, f"bin={bin_path}, web={web_dir}, urls={urls}")
    return ok


def _start_jellyfin_once(label):
    import shutil

    paths = json.loads((OUT_DIR / "jellyfin_paths.json").read_text(encoding="utf-8"))
    bin_path = paths["bin"]
    web_dir = paths["web"]
    for sub in ["data", "cache", "config", "log"]:
        (JF_LIVE / sub).mkdir(parents=True, exist_ok=True)

    # Jellyfin 12.4 StartupOptions: web dizini seçeneği "--webdir" (webdirpath DEĞİL);
    # "--noupdatecheck" diye bir seçenek yok — ikisi de CommandLineParser hatasıyla erken çıkışa yol açar.
    cmd = [
        bin_path,
        "--datadir", str(JF_LIVE / "data"),
        "--cachedir", str(JF_LIVE / "cache"),
        "--configdir", str(JF_LIVE / "config"),
        "--logdir", str(JF_LIVE / "log"),
    ]
    if web_dir:
        cmd += ["--webdir", web_dir]

    ffmpeg_path = None
    for cand in ["/usr/lib/jellyfin-ffmpeg/ffmpeg", "/usr/lib/jellyfin/bin/ffmpeg"]:
        if Path(cand).exists():
            ffmpeg_path = cand
            break
    if not ffmpeg_path:
        ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path:
        cmd += ["--ffmpeg", ffmpeg_path]

    # Bind çakışması önleme: Jellyfin 12.4 SetupServer tüm arayüzlere bind denerken
    # wildcard + özel IP tekrarı AddressInUse yarışına yol açabiliyor; loopback-only
    # network.xml ön tohumlaması tek arayüz bind'i garanti eder.
    net_cfg = JF_LIVE / "config" / "network.xml"
    if not net_cfg.exists():
        try:
            net_cfg.write_text(
                '<?xml version="1.0" encoding="utf-8"?>\n'
                '<NetworkConfiguration>\n'
                '  <EnableHttps>false</EnableHttps>\n'
                '  <RequireHttps>false</RequireHttps>\n'
                '  <CertificatePath></CertificatePath>\n'
                '  <CertificatePassword></CertificatePassword>\n'
                '  <InternalHttpPort>8096</InternalHttpPort>\n'
                '  <InternalHttpsPort>8920</InternalHttpsPort>\n'
                '  <PublicHttpPort>8096</PublicHttpPort>\n'
                '  <PublicHttpsPort>8920</PublicHttpsPort>\n'
                '  <AutoDiscovery>true</AutoDiscovery>\n'
                '  <EnableIPv4>true</EnableIPv4>\n'
                '  <EnableIPv6>false</EnableIPv6>\n'
                '  <EnableRemoteAccess>true</EnableRemoteAccess>\n'
                '  <LocalNetworkAddresses>\n'
                '    <string>127.0.0.1</string>\n'
                '  </LocalNetworkAddresses>\n'
                '  <IgnoreVirtualInterfaces>true</IgnoreVirtualInterfaces>\n'
                '</NetworkConfiguration>\n',
                encoding="utf-8")
            log("network.xml loopback-only bind ile ön tohumlandı")
        except Exception as _ex:
            log(f"network.xml ön tohumlama atlandı: {_ex}")

    out_path = Path(f"/tmp/jellyfin-{label}.stdout.log")
    f = open(out_path, "w")
    proc = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, cwd="/tmp", start_new_session=True)
    (OUT_DIR / f"jellyfin_pid_{label}.txt").write_text(str(proc.pid))

    deadline = time.time() + 180
    exited = None
    while time.time() < deadline:
        rc = proc.poll()
        if rc is not None:
            exited = rc
            break
        st, body, _ = http("GET", "/System/Info/Public", timeout=4)
        if st == 200:
            log(f"Jellyfin canlı ({label}): {body if isinstance(body, str) else (body.get('Version') or body.get('version'))}")
            write_json(f"jellyfin_server_info_{label}.json", body if isinstance(body, (dict, list)) else {"raw": body})
            # ServerStartupMessageMiddleware çekirdek hazır olana kadar 503 döner; hazır olana kadar bekle.
            # Not: başlatıcı süreç kopyası çıkıp çocuk süreç sunmaya devam edebilir; bu yüzden
            # başarı yalnızca HTTP yanıtına bakılarak karar verilir, poll() sonucuna değil.
            ready_deadline = time.time() + 120
            mw_polls = 0
            last_mw = None
            exited = None
            while time.time() < ready_deadline:
                rc = proc.poll()
                if rc is not None:
                    exited = rc
                    break
                st_mw, _, _ = http("GET", "/Startup/User", timeout=5)
                mw_polls += 1
                last_mw = st_mw
                if st_mw not in (503, 0):
                    break
                time.sleep(2)
            write_json(f"start_flow_{label}.json", {
                "middlewarePolls": mw_polls, "lastMiddlewareStatus": last_mw, "procExitCode": exited})
            if exited is not None:
                st_srv, _, _ = http("GET", "/System/Info/Public", timeout=5)
                if st_srv == 200:
                    log(f"Başlatıcı süreç çıktı (rc={exited}) ancak sunucu yanıt veriyor; devam ediliyor")
                    return True
                try:
                    tail = Path(f"/tmp/jellyfin-{label}.stdout.log").read_text(
                        encoding="utf-8", errors="replace")[-12000:]
                except Exception:
                    tail = ""
                (OUT_DIR / f"jellyfin-{label}-stdout.log").write_text(tail, encoding="utf-8")
                log(f"Jellyfin süreç çıkışı rc={exited} (stdout kaydedildi)")
                return False
            return True
        time.sleep(2)

    try:
        f.flush()
    except Exception:
        pass
    stdout_tail = ""
    try:
        stdout_tail = out_path.read_text(encoding="utf-8", errors="replace")[-12000:]
    except Exception:
        pass
    try:
        (OUT_DIR / f"jellyfin-{label}-stdout.log").write_text(stdout_tail, encoding="utf-8")
    except Exception:
        pass
    if exited is not None:
        log(f"Jellyfin erken çıktı (rc={exited}, etiket={label})")
    log("Jellyfin 180 sn içinde açılmadı! Son loglar:")
    tails = []
    for lp in sorted((JF_LIVE / "log").glob("*.log"))[-3:]:
        tails.append(lp.read_text(encoding="utf-8", errors="replace")[-12000:])
    if stdout_tail:
        tails.append("--- stdout ---\n" + stdout_tail)
    (OUT_DIR / f"jellyfin-fail-{label}.log").write_text("\n".join(tails), encoding="utf-8")
    return False


def start_jellyfin(label):
    # Başlangıç öncesi port temizliği: jellyfin-server deb'i systemd servisini
    # başlatmış olabilir; 8096'yı tutan servis bizim örneğimizin bind'ini çökertir
    # ("address already in use" — SetupServer.RunAsync). Servisi durdur, portu
    # boşalt, sonra başlat; erken çıkış olursa temizleyip 3 denemeyle tekrarla.
    for attempt in range(1, 4):
        try:
            run("sudo systemctl stop jellyfin 2>/dev/null; sudo systemctl disable jellyfin 2>/dev/null; true", timeout=60)
        except Exception:
            pass
        try:
            stop_jellyfin()
        except Exception as _ex:
            log(f"başlangıç öncesi port temizliği atlandı: {_ex}")
        log(f"Jellyfin başlatılıyor (deneme {attempt}/3, {label})")
        if _start_jellyfin_once(label):
            return True
        log(f"Jellyfin denemesi {attempt} başarısız ({label}); port temizlenip tekrar denenecek")
        time.sleep(3)
    return False


def stop_jellyfin():
    import re as _re

    def _port_listening():
        import socket as _sock
        try:
            c = _sock.create_connection(("127.0.0.1", 8096), timeout=2)
            c.close()
            return True
        except Exception:
            return False

    def _listener_pids():
        pids = set()
        try:
            r = run("ss -tlnp 'sport = :8096' 2>/dev/null || ss -tlnp 2>/dev/null | grep ':8096 ' || true", timeout=30)
            for m in _re.finditer(r"pid=(\d+)", r.stdout or ""):
                try:
                    pids.add(int(m.group(1)))
                except Exception:
                    pass
        except Exception:
            pass
        return pids

    def _kill_group(pgid, sig):
        try:
            os.killpg(pgid, sig)
            return True
        except Exception:
            return False

    def _kill_pid(pid, sig):
        try:
            os.kill(pid, sig)
            return True
        except Exception:
            return False

    group_ids = set()
    for pf in sorted(OUT_DIR.glob("jellyfin_pid_*.txt")):
        try:
            group_ids.add(int(pf.read_text().strip()))
        except Exception:
            continue

    # 1) Kayıtlı süreç gruplarına TERM (grup lideri ölmüş olsa bile pgid = pid olarak dene)
    for gid in group_ids:
        if not _kill_group(gid, signal.SIGTERM):
            _kill_pid(gid, signal.SIGTERM)
    time.sleep(3)
    # 2) Dinleyici PID'lerine TERM
    for pid in _listener_pids():
        _kill_pid(pid, signal.SIGTERM)
    time.sleep(3)
    # 3) Gruplara + dinleyicilere KILL
    for gid in group_ids:
        if not _kill_group(gid, signal.SIGKILL):
            _kill_pid(gid, signal.SIGKILL)
    for pid in _listener_pids():
        _kill_pid(pid, signal.SIGKILL)
    run("sudo fuser -k 8096/tcp 2>/dev/null || true")
    # 4) Port boşalana kadar bekle; hâlâ dinleniyorsa dinleyiciyi tekrar öldür
    deadline = time.time() + 30
    while time.time() < deadline and _port_listening():
        for pid in _listener_pids():
            _kill_pid(pid, signal.SIGKILL)
        time.sleep(2)
    if _port_listening():
        log("UYARI: 8096 hâlâ dinliyor (stop_jellyfin sonrası)")
    time.sleep(2)


def authenticate(user, password):
    # Jellyfin 12.4: AuthenticateUserByName DTO alanları Username + Pw; eski "Password" alanı null kalıyordu.
    # Her iki yazımı da göndermek güvenli (DTO dışı alanlar yok sayılır).
    st, body, _ = http("POST", "/Users/AuthenticateByName",
                       body={"Username": user, "username": user, "Pw": password, "pw": password,
                             "Password": password, "password": password},
                       headers={"Authorization": AUTH_HEADER}, timeout=20)
    if st == 200 and isinstance(body, dict):
        token = get_ci(body, "AccessToken", "accessToken")
        user_obj = get_ci(body, "User", "user", default={}) or {}
        return token, get_ci(user_obj, "Id", "id")
    return None, None


def authenticate_retry(user, password, tries=30, delay=3):
    for _ in range(tries):
        tok, uid = authenticate(user, password)
        if tok:
            return tok, uid
        time.sleep(delay)
    return None, None


def phase1():
    global admin_token
    if not (OUT_DIR / "jellyfin_paths.json").exists():
        save_step("jellyfin_start_wizard", False, "jellyfin_paths.json yok — install_jellyfin başarısız olduğu için canlı başlatma atlandı")
        return False
    # Plugin dosyalarını İLK başlatmadan önce yerleştir: yeniden başlatma yarışını (bind/SIGTERM)
    # tamamen ortadan kaldırır; tek başlatma hem wizard hem plugin'i hazır eder.
    try:
        pdir = JF_LIVE / "data" / "plugins" / "TRSub_1.4.12"
        pdir.mkdir(parents=True, exist_ok=True)
        out_net10 = Path("/tmp/out-net10")
        import shutil
        shutil.copy2(out_net10 / "Jellyfin.Plugin.TRSub.dll", pdir / "Jellyfin.Plugin.TRSub.dll")
        sc_out = out_net10 / "SharpCompress.dll"
        sys_sc = Path("/usr/lib/jellyfin/bin/SharpCompress.dll")
        if sc_out.exists() and not sys_sc.exists():
            shutil.copy2(sc_out, pdir / "SharpCompress.dll")
        src_meta = Path(os.environ.get("SRC_DIR", "/tmp/server-work/jellyfin-plugin-trsub")) / "meta.json"
        shutil.copy2(src_meta, pdir / "meta.json")
        write_json("plugin_preinstall.json", {"ok": True, "files": sorted(x.name for x in pdir.iterdir())})
    except Exception as _ex:
        write_json("plugin_preinstall.json", {"ok": False, "error": str(_ex)[:400]})
        log(f"Plugin ön kurulum hatası: {_ex}")

    if not start_jellyfin("wizard"):
        save_step("jellyfin_start_wizard", False, "Jellyfin wizard başlangıcı zaman aşımına uğradı")
        return False
    jver = None
    st_v, body_v, _ = http("GET", "/System/Info/Public")
    if st_v == 200 and isinstance(body_v, dict):
        jver = body_v.get("Version") or body_v.get("version")
    ver_ok = bool(jver) and str(jver).startswith("12.4")
    save_step("jellyfin_start_wizard", ver_ok, f"Jellyfin {jver} localhost:8096 üzerinde başladı (hedef 12.4 doğrulandı={ver_ok})")

    wizard_flow = {}
    # Jellyfin 12.4: çekirdek başlangıcı tamamlanana kadar ServerStartupMessageMiddleware
    # tüm uçlara 503 HTML döner; /System/Info/Public setup modunda erken yanıt verebilir.
    # Bu yüzden önce /Startup/User yanıtının 503 olmayan bir duruma gelmesini bekle.
    _ready_polls = 0
    _ready_deadline = time.time() + 240
    while time.time() < _ready_deadline:
        _ready_polls += 1
        st_r, _, _ = http("GET", "/Startup/User", timeout=10)
        if st_r != 503:
            break
        time.sleep(5)
    wizard_flow["startupReadyPolls"] = _ready_polls
    st_cfg, _, _ = http("POST", "/Startup/Configuration", body={
        "UICulture": "en-US", "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en",
        "uiCulture": "en-US", "metadataCountryCode": "US", "preferredMetadataLanguage": "en",
    })
    wizard_flow["postConfigurationHttp"] = st_cfg
    st, ubody, _ = http("GET", "/Startup/User")
    wizard_flow["getUserHttp"] = st
    if isinstance(ubody, dict):
        wizard_flow["getUserName"] = get_ci(ubody, "Name", "name")
    if st != 200:
        st_fu, ubody_fu, _ = http("GET", "/Startup/FirstUser")
        wizard_flow["getFirstUserHttp"] = st_fu
        if isinstance(ubody_fu, dict):
            wizard_flow["getUserName"] = get_ci(ubody_fu, "Name", "name")
    st_su, su_body, _ = http("POST", "/Startup/User",
                             body={"Name": ADMIN_NAME, "name": ADMIN_NAME,
                                   "Password": ADMIN_PASS, "password": ADMIN_PASS})
    wizard_flow["postUserHttp"] = st_su
    wizard_flow["postUserBody"] = str(su_body)[:300]
    st_sc, sc_body, _ = http("POST", "/Startup/Complete")
    wizard_flow["postCompleteHttp"] = st_sc
    wizard_flow["postCompleteBody"] = str(sc_body)[:300]
    # Hâlâ 503 varsa (başlatma yarışı) birkaç kez yeniden dene
    _attempt = 0
    while 503 in (wizard_flow.get("postConfigurationHttp"), wizard_flow.get("getUserHttp"),
                  wizard_flow.get("postUserHttp"), wizard_flow.get("postCompleteHttp")) and _attempt < 12:
        _attempt += 1
        time.sleep(5)
        st_cfg, _, _ = http("POST", "/Startup/Configuration", body={
            "UICulture": "en-US", "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en",
            "uiCulture": "en-US", "metadataCountryCode": "US", "preferredMetadataLanguage": "en"})
        wizard_flow["postConfigurationHttp"] = st_cfg
        st, ubody, _ = http("GET", "/Startup/User")
        wizard_flow["getUserHttp"] = st
        if st != 200:
            st_fu, _, _ = http("GET", "/Startup/FirstUser")
            wizard_flow["getFirstUserHttp"] = st_fu
        st_su, su_body, _ = http("POST", "/Startup/User",
                                 body={"Name": ADMIN_NAME, "name": ADMIN_NAME,
                                       "Password": ADMIN_PASS, "password": ADMIN_PASS})
        wizard_flow["postUserHttp"] = st_su
        wizard_flow["postUserBody"] = str(su_body)[:300]
        st_sc, sc_body, _ = http("POST", "/Startup/Complete")
        wizard_flow["postCompleteHttp"] = st_sc
        wizard_flow["postCompleteBody"] = str(sc_body)[:300]
    wizard_flow["wizardRetryAttempts"] = _attempt
    write_json("wizard_flow.json", wizard_flow)
    log(f"Wizard akışı: {wizard_flow}")

    # Startup/Complete sonrası server kısa süre yeniden başlatılabilir
    time.sleep(5)
    deadline = time.time() + 90
    while time.time() < deadline:
        admin_token, _ = authenticate(ADMIN_NAME, ADMIN_PASS)
        if admin_token:
            break
        time.sleep(2)

    if not admin_token:
        st_diag, body_diag, _ = http("POST", "/Users/AuthenticateByName",
                                     body={"Username": ADMIN_NAME, "username": ADMIN_NAME,
                                           "Pw": ADMIN_PASS, "pw": ADMIN_PASS,
                                           "Password": ADMIN_PASS, "password": ADMIN_PASS},
                                     headers={"Authorization": AUTH_HEADER}, timeout=20)
        diag_token = get_ci(body_diag, "AccessToken", "accessToken") if isinstance(body_diag, dict) else None
        (OUT_DIR / "startup_error.log").write_text(
            f"Auth başarısız; diagnostic HTTP {st_diag}: {str(body_diag)[:800]}", encoding="utf-8")
        if diag_token:
            admin_token = diag_token
    if not admin_token:
        save_step("wizard_auth", False, "Admin token alınamadı (bkz. startup_error.log / wizard_flow.json)")
        return False

    # Müzik kullanıcısı (SubtitleManagement yetkisi YOK — normal kullanıcı!)
    st_mu, body_mu, _ = http("POST", "/Users/New",
                             body={"Name": MUSIC_NAME, "name": MUSIC_NAME,
                                   "Password": MUSIC_PASS, "password": MUSIC_PASS}, token=admin_token)
    log(f"Normal kullanıcı oluşturma HTTP {st_mu}")
    save_step("wizard_auth", True, "Admin oluşturuldu, normal kullanıcı (SubtitleManagement yetkisiz) hazırlanıyor")

    # Plugin ilk başlatmadan önce yerleştirildiği için yeniden başlatma gerekmez.
    admin_token, _ = authenticate_retry(ADMIN_NAME, ADMIN_PASS, tries=30, delay=3)
    deadline = time.time() + 60
    plugins = []
    while time.time() < deadline:
        st, plugins, _ = http("GET", "/Plugins", token=admin_token)
        if st == 200 and isinstance(plugins, list):
            trsubs = [p for p in plugins if str(get_ci(p, "Id", "id", default="")).lower() == PLUGIN_GUID.replace("-", "") or get_ci(p, "Name", "name") == "TRSub"]
            if trsubs:
                break
        time.sleep(3)

    st, plugins, _ = http("GET", "/Plugins", token=admin_token)
    if isinstance(plugins, list):
        write_json("e1_plugins_raw.json", [
            {"Id": get_ci(p, "Id", "id"), "Name": get_ci(p, "Name", "name"),
             "Version": get_ci(p, "Version", "version"), "Status": get_ci(p, "Status", "status")}
            for p in plugins if isinstance(p, dict)])
    trsub = [p for p in (plugins if isinstance(plugins, list) else []) if get_ci(p, "Name", "name") == "TRSub"]
    info = [{"Id": get_ci(p, "Id", "id"), "Name": get_ci(p, "Name", "name"),
             "Version": get_ci(p, "Version", "version"), "Status": get_ci(p, "Status", "status")} for p in trsub]
    write_json("e1_plugins.json", info)
    _st_info, _info_body, _ = http("GET", "/System/Info/Public")
    write_json("plugin_start_flow.json", {
        "pluginsHttp": st, "authOk": bool(admin_token),
        "startupWizardCompleted": get_ci(_info_body, "StartupWizardCompleted", "startupWizardCompleted")
        if isinstance(_info_body, dict) else None})
    if not info or info[0]["Status"] != "Active":
        # Hata loglarını topla (bütün secret-benzeri satırları filtrele)
        all_logs = ""
        for lp in sorted((JF_LIVE / "log").glob("*.log")):
            txt = lp.read_text(encoding="utf-8", errors="replace")
            for line in txt.splitlines():
                if any(k in line for k in ["TRSub", "Exception", "error", "Error", "Fail"]):
                    all_logs += line[:400] + "\n"
        (OUT_DIR / "plugin-load-errors.log").write_text(all_logs[-30000:], encoding="utf-8")
        save_step("plugin_loaded", False, f"Plugin Active değil: {info}")
        return False

    save_step("plugin_loaded", True, f"TRSub yüklü ve Active: {info}")
    return True


# ---------------------------------------------------------------------------
# Müzik kütüphanesi hazırlığı
# ---------------------------------------------------------------------------
TRACKS = [
    {"file": "Shape of You.mp3", "title": "Shape of You", "artist": "Ed Sheeran", "album": "Divide", "dur": 233},
    {"file": "Blinding Lights.mp3", "title": "Blinding Lights", "artist": "The Weeknd", "album": "After Hours", "dur": 200},
    {"file": "Hello.mp3", "title": "Hello", "artist": "Adele", "album": "25", "dur": 286},
]


def prepare_music():
    music_dir = Path("/tmp/music-lib")
    music_dir.mkdir(parents=True, exist_ok=True)
    import shutil
    ffmpeg_bin = shutil.which("ffmpeg") or ("/usr/lib/jellyfin-ffmpeg/ffmpeg" if Path("/usr/lib/jellyfin-ffmpeg/ffmpeg").exists() else None)
    have_ffmpeg = ffmpeg_bin is not None
    log(f"ffmpeg mevcut: {have_ffmpeg}")

    for t in TRACKS:
        dest = music_dir / t["file"]
        if have_ffmpeg:
            cmd = (
                f"'{ffmpeg_bin}' -y -f lavfi -i anullsrc=r=22050:cl=mono -t {t['dur']} -c:a libmp3lame -b:a 32k "
                f"-metadata title=\"{t['title']}\" -metadata artist=\"{t['artist']}\" "
                f"-metadata album=\"{t['album']}\" '{dest}'"
            )
            r = run(cmd, timeout=60)
            if r.returncode != 0:
                have_ffmpeg = False
        if not have_ffmpeg:
            # ffmpeg yoksa stdlib wave ile geçerli ses dosyası üret (tag sonradan Items güncellemesiyle verilir)
            import wave
            wav = music_dir / (Path(t["file"]).stem + ".wav")
            with wave.open(str(wav), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(1)
                w.setframerate(8000)
                w.writeframes(b"\x80" * (8000 * min(t["dur"], 60)))

    # Kütüphane ekleme (Jellyfin 12 VirtualFolders API)
    paths_param = urllib.parse.urlencode({"paths": "/tmp/music-lib"})
    st, body, _ = http("POST", f"/Library/VirtualFolders?name=Muzik&collectionType=music&{paths_param}&refreshLibrary=true", token=admin_token)
    log(f"VirtualFolders POST HTTP {st}: {str(body)[:200]}")
    http("POST", "/Library/Refresh", token=admin_token)
    time.sleep(2)
    st_vf, vf_list, _ = http("GET", "/Library/VirtualFolders", token=admin_token)
    if st_vf == 200 and isinstance(vf_list, list):
        for vf in vf_list:
            if (vf.get("Name") or vf.get("name")) == "Muzik" or (vf.get("CollectionType") or vf.get("collectionType")) == "music":
                vf_id = vf.get("ItemId") or vf.get("itemId")
                opts = dict(vf.get("LibraryOptions") or vf.get("libraryOptions") or {})
                opts["SaveLyricsWithMedia"] = True
                opts["Enabled"] = True
                st_lo, _, _ = http("POST", "/Library/VirtualFolders/LibraryOptions",
                                   body={"Id": vf_id, "id": vf_id, "LibraryOptions": opts, "libraryOptions": opts}, token=admin_token)
                log(f"SaveLyricsWithMedia=true ayarı HTTP {st_lo} (vf_id={vf_id})")
                break

    items = []
    deadline = time.time() + 90
    want_count = len(TRACKS)
    while time.time() < deadline:
        st, data, _ = http("GET", "/Items?Recursive=true&IncludeItemTypes=Audio&Fields=Album,Artists,RunTimeTicks&Limit=100", token=admin_token)
        if st == 200 and isinstance(data, dict):
            items = data.get("Items") or []
            if len(items) >= want_count:
                break
        time.sleep(3)

    matched = []
    for t in TRACKS:
        found = None
        for it in items:
            nm = (it.get("Name") or it.get("name") or "").lower()
            if t["title"].lower() in nm:
                found = it
                break
        if found is None and items:
            found = items[0]
        if found:
            item_id = found.get("Id") or found.get("id")
            # Kimliği garantilemek için metadata alanlarını da açıkça set et
            http("POST", f"/Items/{item_id}", token=admin_token, body={
                "Name": t["title"],
                "OriginalTitle": t["title"],
                "Album": t["album"],
                "Artists": [t["artist"]],
                "ForcedSortName": t["title"],
            })
            http("POST", f"/Items/{item_id}/Refresh?MetadataRefreshMode=Default&ImageRefreshMode=None&ReplaceAllMetadata=false", token=admin_token)
            time.sleep(1)
            st2, updated, _ = http("GET", f"/Items/{item_id}?Fields=Album,Artists,RunTimeTicks", token=admin_token)
            upd = updated if isinstance(updated, dict) else {}
            info = {
                "Id": item_id,
                "Name": upd.get("Name") or upd.get("name") or found.get("Name") or found.get("name"),
                "Artists": upd.get("Artists") or upd.get("artists") or found.get("Artists") or found.get("artists"),
                "Album": upd.get("Album") or upd.get("album") or found.get("Album") or found.get("album"),
                "RunTimeTicks": upd.get("RunTimeTicks") or upd.get("runTimeTicks") or found.get("RunTimeTicks") or found.get("runTimeTicks"),
                "expectedTitle": t["title"],
                "expectedArtist": t["artist"],
            }
            matched.append(info)

    write_json("music_items.json", matched)
    save_step("music_library", len(matched) >= 1, f"Kütüphanede {len(matched)} test şarkısı oluşturuldu: {[m['Name'] for m in matched]}",
              {"items": matched})
    return matched


def dto_lines(body):
    if not isinstance(body, dict):
        return []
    for k in ("Lyrics", "lyrics", "Lines", "lines"):
        v = body.get(k)
        if isinstance(v, list):
            return v
    return []


def summarize_lyric_resp(res, limit_lines=8):
    if not isinstance(res, dict):
        return {"raw": str(res)[:500]}
    lines = res.get("lines") or []
    return {
        "ok": res.get("ok"),
        "itemId": res.get("itemId"),
        "title": res.get("title"),
        "artist": res.get("artist"),
        "selectedSource": res.get("selectedSource"),
        "synced": res.get("synced"),
        "format": res.get("format"),
        "totalLines": len(lines),
        "sampleLines": lines[:limit_lines],
        "sources": [
            {
                "source": s.get("source"),
                "status": s.get("status"),
                "synced": s.get("synced"),
                "lineCount": s.get("lineCount"),
                "elapsedMs": s.get("elapsedMs"),
                "detail": s.get("detail"),
            }
            for s in (res.get("sources") or [])
        ],
        "elapsedMs": res.get("elapsedMs"),
        "fromCache": res.get("fromCache"),
        "message": res.get("message"),
    }


def phase2(matched):
    global admin_token, music_token
    admin_token, _ = authenticate_retry(ADMIN_NAME, ADMIN_PASS, tries=20, delay=3)
    music_token, _ = authenticate_retry(MUSIC_NAME, MUSIC_PASS, tries=20, delay=3)
    if not admin_token or not music_token:
        save_step("auth_tokens", False, "Admin veya musicfan token alınamadı")
        return False
    save_step("auth_tokens", True, "Admin ve normal kullanıcı (musicfan) oturum açtı")

    # 1) 5 kaynak canlı durumları (kaynak sorguları gerçek dış servislere gider)
    sources_all = {}
    real_ok_sources = set()
    for m in matched:
        item_id = m["Id"]
        track_key = m.get("expectedTitle") or m.get("Name") or m.get("Id") or "track"
        st, res, _ = http("GET", f"/TRSub/Lyrics/{item_id}?refresh=true", token=admin_token, timeout=60)
        summary_item = summarize_lyric_resp(res)
        sources_all[track_key] = {"http": st, **summary_item}
        if st == 200 and isinstance(res, dict):
            for s in res.get("sources") or []:
                name = s.get("source")
                # Herhangi bir şarkıda gerçek söz dönmesi (status ok) yeterli — mümkünse o şarkıda tutarlı kalsın
                prev = sources_all.get("_best", {}).get(name)
                score = (1 if s.get("status") == "ok" else 0, s.get("lineCount") or 0)
                if name not in sources_all.setdefault("_best", {}) or score > prev["score"]:
                    sources_all["_best"][name] = {"score": score, "status": s.get("status"), "detail": s.get("detail"), "synced": s.get("synced"), "lineCount": s.get("lineCount"), "fromTrack": track_key}
                if s.get("status") == "ok" and (s.get("lineCount") or 0) > 0:
                    real_ok_sources.add(name)

        # Tek kaynak sorguları (normal kullanıcı token'ıyla da yetki testini birleştir)
        per_source = {}
        for src in ["lrclib", "netease", "kugou", "genius", "musixmatch"]:
            st_s, res_s, _ = http("GET", f"/TRSub/Lyrics/{item_id}?source={src}&refresh=true", token=music_token, timeout=45)
            per_source[src] = {"http": st_s, **summarize_lyric_resp(res_s, limit_lines=4)}
        sources_all[track_key]["perSource"] = per_source
    write_json("e1_live_lyrics_sources.json", sources_all)

    has_lrclib = "lrclib" in real_ok_sources
    has_netease = "netease" in real_ok_sources
    has_kugou = "kugou" in real_ok_sources
    save_step(
        "live_3_sources_ok",
        has_lrclib and has_netease and has_kugou,
        f"Gerçek canlı söz (ok) dönen kaynaklar: {sorted(real_ok_sources)} (beklenen: lrclib, netease, kugou hepsi ok)",
        {"okSources": sorted(real_ok_sources), "bestPerSource": sources_all.get("_best", {})},
    )

    # 2) Lyrics/Sources ucu
    st, sres, _ = http("GET", "/TRSub/Lyrics/Sources", token=music_token)
    stp, sres_probe, _ = http("GET", "/TRSub/Lyrics/Sources?probe=true", token=admin_token, timeout=30)
    write_json("e1_lyrics_sources_endpoint.json", {"userHttp": st, "userResponse": sres, "probeHttp": stp, "probeResponse": sres_probe})
    sources_count = len((sres or {}).get("sources") or []) if isinstance(sres, dict) else 0
    save_step("lyrics_sources_endpoint", st == 200 and sources_count == 10, f"GET /TRSub/Lyrics/Sources → {sources_count} kaynak döndü (normal kullanıcı HTTP {st})")

    # 3) Normal kullanıcı yetkileri: kullanıcı uçları 200, admin uçları 403
    mid = matched[0]["Id"]
    st_u1, _, _ = http("GET", f"/TRSub/Lyrics/{mid}", token=music_token)
    st_u2, _, _ = http("GET", "/TRSub/Lyrics/Sources", token=music_token)
    st_u3, _, _ = http("POST", "/TRSub/Lyrics/Translate", body={"itemId": mid, "lines": [{"timeMs": 1000, "text": "hello"}]}, token=music_token)
    st_a1, _, _ = http("GET", "/TRSub/TestTranslate", token=music_token)
    st_a2, _, _ = http("POST", "/TRSub/Lyrics/ClearCache", token=music_token)
    st_anon, _, _ = http("GET", f"/TRSub/Lyrics/{mid}", token=None)
    perms_ok = (st_u1 == 200 and st_u2 == 200 and st_u3 == 200 and st_a1 == 403 and st_a2 == 403 and st_anon in (401, 403))
    save_step("auth_policy_split", perms_ok,
              f"Normal kullanıcı: Lyrics={st_u1}, Sources={st_u2}, Translate={st_u3}; Admin uçlarına normal kullanıcı: TestTranslate={st_a1}, ClearCache={st_a2}; Anonim Lyrics={st_anon}")

    # 4) Standart Jellyfin ILyricProvider akışı (GET /Audio/{id}/RemoteSearch/Lyrics + Download + GET /Audio/{id}/Lyrics)
    st_r, rem_list, _ = http("GET", f"/Audio/{mid}/RemoteSearch/Lyrics", token=admin_token, timeout=60)
    bridge_log = {"remoteSearchHttp": st_r, "count": len(rem_list) if isinstance(rem_list, list) else -1}
    if isinstance(rem_list, list) and len(rem_list) > 0:
        bridge_log["firstRemote"] = {k: rem_list[0].get(k) for k in list(rem_list[0].keys()) if k != "Lyrics" and k != "lyrics"}
        lid = rem_list[0].get("Id") or ""
        bridge_log["remoteIdHasUnderscoreInOurPart"] = "_" in str(lid).split("_", 1)[-1]
        st_dl, dl_body, _ = http("POST", f"/Audio/{mid}/RemoteSearch/Lyrics/{urllib.parse.quote(str(lid), safe='')}", token=admin_token, timeout=60)
        bridge_log["downloadHttp"] = st_dl
        lines_dl = dto_lines(dl_body)
        bridge_log["downloadLinesCount"] = len(lines_dl)
        bridge_log["downloadSample"] = lines_dl[:4]

    # QueueRefresh / MediaInfo sidecar (.lrc) algılama taraması için gerçek ucu poll et
    lines_std = []
    st_getl = 0
    getl_body = None
    dl_deadline = time.time() + 32
    refreshed_once = False
    while time.time() < dl_deadline:
        st_getl, getl_body, _ = http("GET", f"/Audio/{mid}/Lyrics", token=admin_token, timeout=20)
        lines_std = dto_lines(getl_body)
        if st_getl == 200 and len(lines_std) > 0:
            break
        if not refreshed_once and dl_deadline - time.time() < 24:
            http("POST", f"/Items/{mid}/Refresh?MetadataRefreshMode=FullRefresh&ImageRefreshMode=None&ReplaceAllMetadata=false", token=admin_token, timeout=60)
            refreshed_once = True
        time.sleep(2)

    bridge_log["getLyricsHttp"] = st_getl
    bridge_log["getLyricsCount"] = len(lines_std)
    bridge_log["getLyricsSample"] = lines_std[:4] if isinstance(lines_std, list) else str(lines_std)[:200]

    # save=true sidecar testi (TRSub ucu üzerinden SaveLyricAsync)
    st_sv, res_sv, _ = http("GET", f"/TRSub/Lyrics/{mid}?source=lrclib&save=true", token=admin_token, timeout=45)
    bridge_log["trsubSaveHttp"] = st_sv
    lrc_files = run("find /tmp/music-lib /tmp/jf-live/data -name '*.lrc' 2>/dev/null").stdout.splitlines()
    bridge_log["lrcSidecarFiles"] = lrc_files[:10]
    write_json("e2_standard_lyric_bridge.json", bridge_log)
    bridge_ok = (bridge_log.get("downloadLinesCount", 0) > 0 and st_getl == 200 and len(lines_std) > 0)
    save_step("standard_lyrics_flow", bridge_ok,
              f"Standart Jellyfin akışı: RemoteSearch={bridge_log['count']} sonuç, indirme HTTP {bridge_log.get('downloadHttp')} ({bridge_log.get('downloadLinesCount')} satır), GET /Audio/{{id}}/Lyrics HTTP {st_getl} ({len(lines_std)} satır), .lrc sidecar={lrc_files[:3]}")

    # ---- Item 2 doğrulaması: sources her zaman 5 kaynak & allOrder sırası ----
    five_sources = ["lrclib", "simpmusic", "netease", "kugou", "qq", "petitlyrics", "lyricsovh", "lyrist", "genius", "musixmatch"]
    order_ok_all = True
    sample_sources_shapes = []
    for title, pack in sources_all.items():
        if title.startswith("_") or not isinstance(pack, dict):
            continue
        packs_to_check = [pack] + list((pack.get("perSource") or {}).values())
        for pr in packs_to_check:
            srcs = pr.get("sources") or []
            names = [s.get("source") for s in srcs if isinstance(s, dict)]
            if len(srcs) != 10 or sorted(names) != sorted(five_sources):
                order_ok_all = False
            if pr is pack:
                sample_sources_shapes = srcs
    # Kapalı (DisabledLyricsProviders) kaynak da listede kalmalı ve status="off", enabled=False olmalı
    apply_cfg_dis = http("POST", "/TRSub/Config", body={"DisabledLyricsProviders": "musixmatch", "LyricsProviderOrder": "lrclib,simpmusic,netease,kugou,qq,petitlyrics,lyricsovh,lyrist,genius,musixmatch"}, token=admin_token)
    st_off, res_off, _ = http("GET", f"/TRSub/Lyrics/{mid}", token=music_token, timeout=45)
    http("POST", "/TRSub/Config", body={"DisabledLyricsProviders": "", "LyricsProviderOrder": "lrclib,simpmusic,netease,kugou,qq,petitlyrics,lyricsovh,lyrist,genius,musixmatch"}, token=admin_token)
    mus_entry = None
    off_list = res_off.get("sources") if isinstance(res_off, dict) else []
    if isinstance(off_list, list):
        mus_entry = next((x for x in off_list if x.get("source") == "musixmatch"), None)
    off_ok = st_off == 200 and isinstance(off_list, list) and len(off_list) == 10 and mus_entry is not None and mus_entry.get("status") == "off" and mus_entry.get("enabled") is False
    write_json("e1_sources_five_and_off.json", {"sampleSources": sample_sources_shapes, "disabledMusixmatchResponse": {"http": st_off, "sources": off_list}})
    save_step("lyrics_response_always_five_sources", order_ok_all and off_ok,
              f"Tüm /TRSub/Lyrics yanıtlarında (tümü ve ?source= tek kaynak) sources 10 kaynağı içeriyor (doğrulandı={order_ok_all}); DisabledLyricsProviders ile kapatılan musixmatch status=off & enabled=false (doğrulandı={off_ok}, HTTP {st_off})")

    # ---- Genius (lyrics.ovh yedeğiyle gerçek düz metin) ve Musixmatch (dürüst risk) kanıtı ----
    g_pack = None
    m_pack = None
    for title, pack in sources_all.items():
        if title.startswith("_") or not isinstance(pack, dict):
            continue
        ps = pack.get("perSource") or {}
        cand_g = ps.get("genius") or {}
        if cand_g.get("ok") or cand_g.get("synced") is False and cand_g.get("totalLines", 0) > 0:
            for sitem in cand_g.get("sources") or []:
                if sitem.get("source") == "genius" and sitem.get("status") == "ok":
                    g_pack = cand_g
                    break
        if g_pack is not None:
            g_track = title
            break
    if g_pack is None:
        g_track = next((t for t in sources_all if not t.startswith("_")), "")
        g_pack = (sources_all.get(g_track, {}).get("perSource", {}) or {}).get("genius") or {}
    g_sources = g_pack.get("sources") or []
    g_sitem = next((x for x in g_sources if x.get("source") == "genius"), {}) if isinstance(g_sources, list) else {}
    g_lines = g_pack.get("sampleLines") or []
    g_ok_flag = (
        g_pack.get("http") == 200 and g_sitem.get("status") == "ok" and (g_sitem.get("lineCount") or 0) > 0
        and g_sitem.get("synced") is False
        and (not g_lines or all(l.get("timeMs") is None for l in g_lines))
    )
    m_statuses = []
    for title, pack in sources_all.items():
        if title.startswith("_") or not isinstance(pack, dict):
            continue
        for sitem in (pack.get("sources") or []):
            if isinstance(sitem, dict) and sitem.get("source") == "musixmatch":
                m_statuses.append(sitem)
    m_all_risk = bool(m_statuses) and all(x.get("status") == "risk" and x.get("detail") for x in m_statuses)
    write_json("e1_genius_and_musixmatch_evidence.json", {
        "genius": {"track": g_track, "status": g_sitem.get("status"), "detail": g_sitem.get("detail"),
                   "synced": g_sitem.get("synced"), "lineCount": g_sitem.get("lineCount"),
                   "sampleLines": g_lines, "selectedSource": g_pack.get("selectedSource")},
        "musixmatchSamples": m_statuses[:3],
    })
    save_step("genius_ok_lyrics_ovh_and_musixmatch_risk", g_ok_flag and m_all_risk,
              f"Genius canlı durumu {g_sitem.get('status')} ({g_sitem.get('lineCount')} satır, synced={g_sitem.get('synced')}, detail={str(g_sitem.get('detail'))[:180]}); Musixmatch tüm sorgularda dürüst risk (doğrulandı={m_all_risk})")
    return True


# ---------------------------------------------------------------------------
# Mock LLM sunucusu (TEK mock bileşen — LLM çevirileri)
# ---------------------------------------------------------------------------
class MockState:
    def __init__(self):
        self.lock = threading.Lock()
        self.requests = []
        self.total = 0


MOCK = MockState()


class LLMHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # stdout'u kirletme

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or "0")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except Exception:
            body = {}

        is_gemini = self.path.startswith("/gemini") or self.headers.get("x-goog-api-key") is not None
        prompt_json = None
        try:
            if is_gemini:
                prompt_json = body["contents"][0]["parts"][0]["text"]
            else:
                prompt_json = body["messages"][-1]["content"]
        except Exception:
            pass

        lines_out = []
        try:
            arr = json.loads(prompt_json)
            # Kasıtlı olarak TERS SIRADA dönüyoruz: doğru indeks (i) eşlemesi yapılmazsa test yakalar!
            for item in reversed(arr):
                i = item.get("i")
                t = item.get("t", "")
                lines_out.append({"i": i, "t": (f"TR({i}): " + str(t))})
        except Exception:
            lines_out = [{"i": 0, "t": "MOCK-TR"}]

        inner = json.dumps(lines_out, ensure_ascii=False)
        if is_gemini:
            resp_obj = {"candidates": [{"content": {"parts": [{"text": inner}]}, "finishReason": "STOP"}]}
        else:
            model = body.get("model", "mock-model") if isinstance(body, dict) else "mock-model"
            resp_obj = {
                "id": "mock-cmpl-1",
                "object": "chat.completion",
                "model": model,
                "choices": [{"index": 0, "message": {"role": "assistant", "content": inner}, "finish_reason": "stop"}],
            }

        with MOCK.lock:
            MOCK.total += 1
            MOCK.requests.append({
                "n": MOCK.total,
                "path": self.path,
                "urlHasKeyParam": ("key=" in self.path.lower()),
                "hasXGooApiKeyHeader": "x-goog-api-key" in {k.lower() for k in self.headers.keys()},
                "xGoogMatchesConfigured": self.headers.get("x-goog-api-key") == GEMINI_SECRET,
                "authBearerPresent": self.headers.get("Authorization", "").startswith("Bearer "),
                "authBearerMatchesConfigured": self.headers.get("Authorization", "") == f"Bearer {OPENAI_COMPAT_SECRET}",
                "batchItems": len(lines_out),
            })

        payload = json.dumps(resp_obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


GEMINI_SECRET = "AIzaSyFictionalTestKeyForCIOnly1234567890"  # Sahte test değeri; raporda asla açık yazılmaz
OPENAI_COMPAT_SECRET = "sk-ci-fictional-TestKeyOnly0123456789abcdef"


def apply_config(body):
    return http("POST", "/TRSub/Config", body=body, token=admin_token, timeout=20)


def phase3():
    global admin_token
    admin_token, _ = authenticate_retry(ADMIN_NAME, ADMIN_PASS, tries=20, delay=3)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), LLMHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    mock_base = f"http://127.0.0.1:{port}"
    log(f"Mock LLM sunucusu 127.0.0.1:{port} üzerinde dinliyor")

    results = {}
    all_ok = True

    # 53 satırlık gerçekçi liste (3 batch: 25 + 25 + 3); timeMs sıralı ve karışık örnekler + None
    test_lines = []
    for i in range(53):
        if i in (7, 19, 33, 50):
            tms = None  # unsynced (timeMs null) satırları da korunmalı!
        else:
            tms = (i * 1789 + (i % 5) * 123)
        test_lines.append({"timeMs": tms, "text": f"Original line number {i} of the song"})

    providers_to_test = [
        ("gemini", "lyric", False),
        ("openrouter", "literal", True),
        ("openai", "poetic", True),
        ("groq", "lyric", True),
        ("deepseek", "literal", True),
        ("custom", "poetic", True),
    ]

    for prov, style, uses_bearer in providers_to_test:
        endpoint = f"{mock_base}/gemini/{prov}-endpoint" if prov == "gemini" else f"{mock_base}/v1/chat/completions-{prov}"
        pkey = GEMINI_SECRET if prov == "gemini" else ("" if prov == "custom" else OPENAI_COMPAT_SECRET)
        st_c, _, _ = apply_config({
            "TranslateProvider": prov,
            "TranslateModel": f"test-{prov}-model",
            "TranslateStyle": style,
            "TranslateBaseUrl": endpoint,
            "TranslateApiKey": pkey,
        })
        if st_c != 200:
            results[prov] = {"ok": False, "reason": f"Config HTTP {st_c}"}
            all_ok = False
            continue

        item_id = f"ci-item-{prov}-001"
        payload = {"itemId": item_id, "lines": test_lines, "targetLang": "tr"}

        # 1) Cold call (cache miss)
        with MOCK.lock:
            before_cold = MOCK.total
        st1, r1, _ = http("POST", "/TRSub/Lyrics/Translate", body=payload, token=admin_token, timeout=60)
        with MOCK.lock:
            after_cold = MOCK.total

        # 2) Warm call (cache hit → 0 LLM isteği olmalı!)
        with MOCK.lock:
            before_warm = MOCK.total
        st2, r2, _ = http("POST", "/TRSub/Lyrics/Translate", body=payload, token=admin_token, timeout=60)
        with MOCK.lock:
            after_warm = MOCK.total

        # timeMs %100 doğrulaması
        times_ok_cold = False
        times_ok_warm = False
        idx_ok = False
        if isinstance(r1, dict) and isinstance(r1.get("lines"), list) and len(r1["lines"]) == len(test_lines):
            times_ok_cold = all(r1["lines"][k].get("timeMs") == test_lines[k]["timeMs"] for k in range(len(test_lines)))
            idx_ok = all(str(r1["lines"][k].get("text", "")).startswith(f"TR({k}):") for k in range(len(test_lines)))
        if isinstance(r2, dict) and isinstance(r2.get("lines"), list) and len(r2["lines"]) == len(test_lines):
            times_ok_warm = all(r2["lines"][k].get("timeMs") == test_lines[k]["timeMs"] for k in range(len(test_lines)))

        cold_calls = after_cold - before_cold
        warm_calls = after_warm - before_warm
        entry_ok = (st1 == 200 and st2 == 200 and r1.get("ok") and r2.get("ok")
                    and not r1.get("fromCache") and r2.get("fromCache")
                    and cold_calls == 3 and warm_calls == 0
                    and times_ok_cold and times_ok_warm and idx_ok)
        all_ok = all_ok and entry_ok
        results[prov] = {
            "ok": entry_ok,
            "style": style,
            "itemCount": len(test_lines),
            "coldCallsToMock": cold_calls,
            "warmCallsToMock": warm_calls,
            "coldFromCache": r1.get("fromCache") if isinstance(r1, dict) else None,
            "warmFromCache": r2.get("fromCache") if isinstance(r2, dict) else None,
            "timeMsPreservedPercentCold": 100.0 if times_ok_cold else 0.0,
            "timeMsPreservedPercentWarm": 100.0 if times_ok_warm else 0.0,
            "reversedOrderIndexMappingCorrect": idx_ok,
            "error": r1.get("error") if isinstance(r1, dict) else str(r1)[:200],
            "sample": (r1.get("lines") or [])[:2] if isinstance(r1, dict) else None,
        }

    write_json("e3_translate_mock_cache.json", results)
    save_step("translate_timeMs_and_cache", all_ok,
              "6 sağlayıcının 6'sında da 53 satır (3 batch, ters sıralı model yanıtı) %100 timeMs korundu, indeks eşleşmesi doğru ve cache hit'te 0 LLM çağrısı yapıldı"
              if all_ok else f"Çeviri/cache testinde hata var: {[k for k, v in results.items() if not v['ok']]}")

    # ClearCache sonrası yeniden LLM çağrısı kanıtı
    with MOCK.lock:
        b_clear = MOCK.total
    st_cl, cl_body, _ = http("POST", "/TRSub/Lyrics/ClearCache", token=admin_token)
    with MOCK.lock:
        a_clear = MOCK.total
    # Sonraki translate mock'a gitmeli (openrouter cache kaydı ClearCache ile silindi mi?)
    apply_config({"TranslateProvider": "openai", "TranslateBaseUrl": f"{mock_base}/v1/chat/completions-clear", "TranslateApiKey": OPENAI_COMPAT_SECRET})
    test_payload2 = {"itemId": "ci-item-clear-test", "lines": [{"timeMs": 4321, "text": "Line A"}, {"timeMs": None, "text": "Line B"}], "targetLang": "tr"}
    with MOCK.lock:
        b_c1 = MOCK.total
    http("POST", "/TRSub/Lyrics/Translate", body=test_payload2, token=admin_token)
    with MOCK.lock:
        a_c1 = MOCK.total
    apply_config({"TranslateProvider": "openrouter"})  # cache key değişsin
    http("POST", "/TRSub/Lyrics/ClearCache", token=admin_token)

    # Gemini header testi
    gem_tests = []
    gem_ok_all = True

    apply_config({"TranslateProvider": "gemini", "TranslateBaseUrl": f"{mock_base}/gemini-exact-check", "TranslateApiKey": GEMINI_SECRET, "TranslateStyle": "lyric"})
    with MOCK.lock:
        idx_b = MOCK.total
    st_g, r_g, _ = http("POST", "/TRSub/Lyrics/Translate", body={
        "itemId": "gem-hdr-1", "lines": [{"timeMs": 11111, "text": "Hello, it's me"}], "targetLang": "tr",
    }, token=admin_token)
    with MOCK.lock:
        reqs_slice = [x for x in MOCK.requests if x["n"] > idx_b]
    hdr_ok = st_g == 200 and r_g.get("ok") and len(reqs_slice) >= 1 and all(
        x["path"].startswith("/gemini-exact-check") and not x["urlHasKeyParam"] and x["hasXGooApiKeyHeader"] and x["xGoogMatchesConfigured"]
        for x in reqs_slice
    )
    gem_tests.append({"case": "POST /TRSub/Lyrics/Translate (gemini)", "ok": hdr_ok, "sampleRequests": reqs_slice[:2]})
    gem_ok_all = gem_ok_all and hdr_ok

    # TestTranslate admin ucu da Gemini header kontrolü
    with MOCK.lock:
        idx_b = MOCK.total
    st_tt, r_tt, _ = http("GET", "/TRSub/TestTranslate", token=admin_token, timeout=60)
    with MOCK.lock:
        reqs_tt = [x for x in MOCK.requests if x["n"] > idx_b]
    tt_ok = st_tt == 200 and r_tt.get("ok") and r_tt["lines"][0].get("timeMs") == 0 and r_tt["lines"][1].get("timeMs") == 15000 and len(reqs_tt) >= 1 and all(
        not x["urlHasKeyParam"] and x["hasXGooApiKeyHeader"] and x["xGoogMatchesConfigured"] for x in reqs_tt
    )
    gem_tests.append({"case": "GET /TRSub/TestTranslate (admin, gemini)", "ok": tt_ok, "lines": r_tt.get("lines") if isinstance(r_tt, dict) else None, "sampleRequests": reqs_tt[:1]})
    gem_ok_all = gem_ok_all and tt_ok

    # Secret maskeleme + geri POST koruması
    extra_secrets = {
        "SubdlApiKey": "SubdlFakeSecretCI123",
        "AltyazidbApiKey": "AltyaziDbFakeSecretCI456",
        "OpensubtitlesApiKey": "OSFmaskSecretCI789",
        "SubsourceApiKey": "SubSourceFakeSecretCI321",
        "AniziumSession": "anizium-session-fake-CI654",
    }
    body_put = dict(extra_secrets)
    body_put["TranslateApiKey"] = GEMINI_SECRET
    apply_config(body_put)
    st_cfg, cfg, _ = http("GET", "/TRSub/Config", token=admin_token)
    raw_cfg = json.dumps(cfg, ensure_ascii=False)
    fields_masked = isinstance(cfg, dict) and all(cfg.get(k) == MASK for k in list(extra_secrets.keys()) + ["TranslateApiKey"])
    none_leaked = all(v not in raw_cfg for v in list(extra_secrets.values()) + [GEMINI_SECRET, OPENAI_COMPAT_SECRET])

    # Maskeli GET yanıtını geri POST et → anahtarlar korunmalı!
    masked_back = {}
    for k in list(extra_secrets.keys()) + ["TranslateApiKey"]:
        masked_back[k] = cfg.get(k) if isinstance(cfg, dict) else MASK
    masked_back["TranslateBaseUrl"] = f"{mock_base}/gemini-after-masked-post"
    apply_config(masked_back)

    with MOCK.lock:
        idx_m = MOCK.total
    http("POST", "/TRSub/Lyrics/Translate", body={
        "itemId": "gem-after-mask-99", "lines": [{"timeMs": 7777, "text": "After all these years"}], "targetLang": "tr",
    }, token=admin_token)
    with MOCK.lock:
        reqs_after_mask = [x for x in MOCK.requests if x["n"] > idx_m]
    still_intact = len(reqs_after_mask) == 1 and reqs_after_mask[0]["xGoogMatchesConfigured"] and not reqs_after_mask[0]["urlHasKeyParam"]

    # Maske testi sonrası test secret'larını temizle (kalıcı config'e sahte key kalmasın)
    cleanup_body = {k: "" for k in extra_secrets.keys()}
    cleanup_body["TranslateApiKey"] = ""
    cleanup_body["TranslateBaseUrl"] = ""
    apply_config(cleanup_body)

    write_json("e4_gemini_header_and_masking.json", {
        "geminiHeaderTests": gem_tests,
        "masking": {
            "httpGetConfig": st_cfg,
            "allSecretsMaskedInDto": fields_masked,
            "noPlainSecretInRawJson": none_leaked,
            "maskedPostPreservesOriginalKey": still_intact,
            "sampleMaskedConfigView": {k: cfg.get(k) for k in list(extra_secrets.keys()) + ["TranslateApiKey", "TranslateProvider", "TranslateStyle", "LyricsDisplayMode"]} if isinstance(cfg, dict) else None,
        },
    })
    ok_e4 = gem_ok_all and fields_masked and none_leaked and still_intact
    save_step("gemini_header_and_masking", ok_e4,
              f"Gemini x-goog-api-key header gönderildi ve URL'de key= parametresi yok (doğrulandı={gem_ok_all}); tüm secret'lar maskeli (mask={MASK}), maskeli POST anahtarı ezmedi ({still_intact})")

    # DisabledProviders whitelist'i (16 altyazı) karıştırılmıyor kontrolü:
    st_bad, body_bad, _ = apply_config({"DisabledProviders": "lrclib,netease"})
    st_ok_mix, body_ok_mix, _ = apply_config({"DisabledLyricsProviders": "musixmatch", "LyricsProviderOrder": "kugou,lrclib,netease,genius,musixmatch"})
    apply_config({"DisabledLyricsProviders": "", "LyricsProviderOrder": "lrclib,simpmusic,netease,kugou,qq,petitlyrics,lyricsovh,lyrist,genius,musixmatch"})
    save_step("lyrics_settings_separated", st_bad == 400 and st_ok_mix == 200,
              f"DisabledProviders'a söz kaynağı göndermek reddedildi (HTTP {st_bad}, beklenen 400); DisabledLyricsProviders ayrı çalıştı (HTTP {st_ok_mix})")

    # ---- Item 4 testi: lines boşsa itemId'den çöz + provider/model/style override kopyası + cache ayrımı ----
    music_list = json.loads((OUT_DIR / "music_items.json").read_text(encoding="utf-8")) if (OUT_DIR / "music_items.json").exists() else []
    real_mid = music_list[0]["Id"] if music_list else None
    it4_ok = False
    it4_detail = "music_items.json boş — itemId fallback testi yapılamadı"
    if real_mid:
        apply_config({"TranslateProvider": "openai", "TranslateModel": "cfg-model-x", "TranslateStyle": "lyric",
                      "TranslateBaseUrl": f"{mock_base}/v1/item4-base", "TranslateApiKey": OPENAI_COMPAT_SECRET})
        with MOCK.lock:
            b_a = MOCK.total
        st_a, r_a, _ = http("POST", "/TRSub/Lyrics/Translate", body={
            "itemId": real_mid, "provider": "openrouter", "model": "override-model-xyz", "style": "poetic", "targetLang": "tr",
        }, token=admin_token, timeout=90)
        with MOCK.lock:
            a_a = MOCK.total
        with MOCK.lock:
            b_w = MOCK.total
        st_w, r_w, _ = http("POST", "/TRSub/Lyrics/Translate", body={
            "itemId": real_mid, "provider": "openrouter", "model": "override-model-xyz", "style": "poetic", "targetLang": "tr",
        }, token=admin_token, timeout=60)
        with MOCK.lock:
            a_w = MOCK.total
        # Sadece style farklıysa cache hit olmamalı!
        with MOCK.lock:
            b_s = MOCK.total
        st_s, r_s, _ = http("POST", "/TRSub/Lyrics/Translate", body={
            "itemId": real_mid, "provider": "openrouter", "model": "override-model-xyz", "style": "literal", "targetLang": "tr",
        }, token=admin_token, timeout=60)
        with MOCK.lock:
            a_s = MOCK.total

        lines_a = r_a.get("lines") or [] if isinstance(r_a, dict) else []
        tms_a = [l.get("timeMs") for l in lines_a]
        times_present = len(lines_a) > 0 and all(t is not None for t in tms_a)
        ok_a = (st_a == 200 and isinstance(r_a, dict) and r_a.get("ok") and r_a.get("provider") == "openrouter"
                and r_a.get("model") == "override-model-xyz" and not r_a.get("fromCache") and times_present
                and (a_a - b_a) > 0)
        ok_w = st_w == 200 and isinstance(r_w, dict) and r_w.get("fromCache") is True and (a_w - b_w) == 0 and [l.get("timeMs") for l in (r_w.get("lines") or [])] == tms_a
        ok_s = st_s == 200 and isinstance(r_s, dict) and r_s.get("ok") and r_s.get("fromCache") is False and (a_s - b_s) > 0
        it4_ok = ok_a and ok_w and ok_s
        it4_detail = (f"itemId satır çözümü {len(lines_a)} satır timeMs korundu={times_present}; override provider={r_a.get('provider') if isinstance(r_a, dict) else None}/"
                      f"model={r_a.get('model') if isinstance(r_a, dict) else None}; cold mock={(a_a - b_a)}, warm={a_w - b_w} (fromCache={r_w.get('fromCache') if isinstance(r_w, dict) else None}), "
                      f"style override'a geçince mock={(a_s - b_s)} (fromCache={r_s.get('fromCache') if isinstance(r_s, dict) else None}); flags=({ok_a},{ok_w},{ok_s})")
        write_json("item4_itemid_and_overrides.json", {"cold": r_a, "warmFromCache": r_w.get("fromCache") if isinstance(r_w, dict) else None, "styleChangedFromCache": r_s.get("fromCache") if isinstance(r_s, dict) else None})
    apply_config({"TranslateProvider": "gemini", "TranslateModel": "", "TranslateStyle": "lyric", "TranslateBaseUrl": "", "TranslateApiKey": ""})
    save_step("translate_itemId_fallback_and_overrides", it4_ok, it4_detail)

    srv.shutdown()
    write_json("e1_e4_summary.json", summary)
    ok = summary["ok"]
    return ok


def main():
    mode = sys.argv[1]
    global summary, admin_token
    if mode == "install":
        summary = {"steps": {}, "ok": True}
        write_json("e1_e4_summary.json", summary)
    else:
        _sp = OUT_DIR / "e1_e4_summary.json"
        if _sp.exists():
            try:
                _loaded = json.loads(_sp.read_text(encoding="utf-8"))
                if isinstance(_loaded, dict) and isinstance(_loaded.get("steps"), dict):
                    summary = _loaded
            except Exception:
                pass
    if mode == "install":
        return 0 if install_jellyfin() else 1
    elif mode == "phase1":
        return 0 if phase1() else 1
    elif mode == "phase2":
        # Müzik kütüphanesi önce kurulur sonra testler koşulur.
        # phase2 ayrı süreç olduğu için admin token burada yeniden alınır.
        admin_token, _ = authenticate_retry(ADMIN_NAME, ADMIN_PASS, tries=30, delay=3)
        if not admin_token:
            log("phase2: admin token alınamadı — prepare_music token'sız denenecek")
        items = prepare_music()
        return 0 if phase2(items) else 1
    elif mode == "phase3":
        return 0 if phase3() else 1
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        log("Beklenmeyen hata:\n" + tb)
        summary["fatal"] = tb[-4000:]
        summary["ok"] = False
        write_json("e1_e4_summary.json", summary)
        sys.exit(99)
