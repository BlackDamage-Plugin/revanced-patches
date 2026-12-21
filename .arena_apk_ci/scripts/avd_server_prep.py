#!/usr/bin/env python3
"""AVD testleri için runner üzerinde canlı Jellyfin 12.4 + TRSub kurulumu.

server_ci.py modülü yeniden kullanılır (install/start/wizard/prepare_music).
Çeviri için yerel mock LLM (127.0.0.1:18099) ayrı süreçte başlatılır ve
eklenti yapılandırması bu mock'a yönlendirilir. Sunucu ve mock, script
bittiğinde de çalışmaya devam eder (emülatör adımları bunlara bağlanır).
Hiçbir token/secret bu dosyaya veya prep JSON'una yazılmaz.
"""
import json
import os
import subprocess
import sys
import tarfile
import time
from pathlib import Path

WS = Path(os.environ.get("GITHUB_WORKSPACE", Path.cwd()))
OUT = WS / ".arena_apk_ci" / "out-apk"
OUT.mkdir(parents=True, exist_ok=True)
# server_ci, OUT_DIR'i import anında CI_OUT_DIR'den okur — önce ayarla.
os.environ["CI_OUT_DIR"] = str(OUT)
sys.path.insert(0, str(WS / ".arena_lyrics_ci" / "scripts"))

import server_ci as m  # noqa: E402

prep = {"steps": {}}


def step(key, ok, detail=""):
    prep["steps"][key] = {"ok": bool(ok), "detail": str(detail)[:600]}
    (OUT / "avd_server_prep.json").write_text(json.dumps(prep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[avd-prep] {'PASS' if ok else 'FAIL'} {key}: {str(detail)[:200]}", flush=True)


def wizard():
    # 12.4 başlatma middleware'i tamamlanana kadar 503 döner; hazır olana kadar bekle.
    deadline = time.time() + 240
    while time.time() < deadline:
        st_r, _, _ = m.http("GET", "/Startup/User", timeout=10)
        if st_r != 503:
            break
        time.sleep(5)
    m.http("POST", "/Startup/Configuration", body={
        "UICulture": "en-US", "MetadataCountryCode": "US", "PreferredMetadataLanguage": "en",
        "uiCulture": "en-US", "metadataCountryCode": "US", "preferredMetadataLanguage": "en"})
    st, ubody, _ = m.http("GET", "/Startup/User")
    if st != 200:
        m.http("GET", "/Startup/FirstUser")
    m.http("POST", "/Startup/User", body={"Name": m.ADMIN_NAME, "name": m.ADMIN_NAME,
                                          "Password": m.ADMIN_PASS, "password": m.ADMIN_PASS})
    m.http("POST", "/Startup/Complete")
    time.sleep(3)
    for _ in range(45):
        m.admin_token, _ = m.authenticate(m.ADMIN_NAME, m.ADMIN_PASS)
        if m.admin_token:
            break
        time.sleep(2)


def main():
    try:
        ok_install = m.install_jellyfin()
        step("install_jellyfin", ok_install, "jellyfin_paths.json")
        if not ok_install:
            return

        ok_start = m.start_jellyfin("avd")
        step("start_wizard", ok_start, "")
        if not ok_start:
            return

        wizard()
        step("admin_auth", bool(m.admin_token), "")
        if not m.admin_token:
            return

        st_mu, _, _ = m.http("POST", "/Users/New",
                             body={"Name": m.MUSIC_NAME, "name": m.MUSIC_NAME,
                                   "Password": m.MUSIC_PASS, "password": m.MUSIC_PASS},
                             token=m.admin_token)
        step("music_user", st_mu in (200, 201), f"HTTP {st_mu}")

        # Mock LLM (ayrı süreç; script sonrası da yaşamaya devam eder)
        mock_code = (
            "import sys; sys.path.insert(0, %r);"
            "import server_ci as m;"
            "from http.server import ThreadingHTTPServer;"
            "ThreadingHTTPServer(('127.0.0.1', 18099), m.LLMHandler).serve_forever()"
            % str(WS / ".arena_lyrics_ci" / "scripts")
        )
        mock_log = open(OUT / "mock-llm.log", "w")
        proc = subprocess.Popen([sys.executable, "-c", mock_code],
                                stdout=mock_log, stderr=subprocess.STDOUT,
                                start_new_session=True)
        (OUT / "mock_llm_pid.txt").write_text(str(proc.pid), encoding="utf-8")
        time.sleep(1.5)
        step("mock_llm_started", proc.poll() is None, f"pid={proc.pid}")

        # Müzik kütüphanesi (prepare_music admin_token globalini kullanır)
        items = m.prepare_music()
        step("prepare_music", len(items) > 0, f"{len(items)} items")

        # Eklenti build'i (net10) ve kurulumu
        work = Path("/tmp/server-work-apk")
        work.mkdir(parents=True, exist_ok=True)
        with tarfile.open(WS / ".arena_lyrics_ci" / "server-src.tar.gz", "r:gz") as tf:
            tf.extractall(work)
        src = work / "jellyfin-plugin-trsub"
        out_dir = Path("/tmp/out-net10-apk")
        obj_dir = Path("/tmp/obj-net10-apk")
        r = subprocess.run(
            ["dotnet", "build", "Jellyfin.Plugin.TRSub.csproj", "-c", "Release",
             "-o", str(out_dir), f"-p:BaseIntermediateOutputPath={obj_dir}", "--nologo"],
            cwd=str(src), capture_output=True, text=True, timeout=900)
        (OUT / "plugin-build.log").write_text((r.stdout or "") + "\n--- STDERR ---\n" + (r.stderr or ""),
                                              encoding="utf-8", errors="replace")
        step("plugin_build", r.returncode == 0, f"rc={r.returncode}")
        if r.returncode != 0:
            return

        m.stop_jellyfin()
        pdir = m.JF_LIVE / "data" / "plugins" / "TRSub_1.4.0"
        pdir.mkdir(parents=True, exist_ok=True)
        for dll in sorted(out_dir.glob("*.dll")):
            (pdir / dll.name).write_bytes(dll.read_bytes())
        meta = src / "meta.json"
        if meta.exists():
            (pdir / "meta.json").write_bytes(meta.read_bytes())

        ok_start2 = m.start_jellyfin("avd2")
        step("start_with_plugin", ok_start2, "")
        if not ok_start2:
            return

        for _ in range(30):
            m.admin_token, _ = m.authenticate(m.ADMIN_NAME, m.ADMIN_PASS)
            if m.admin_token:
                break
            time.sleep(3)
        for _ in range(30):
            m.music_token, _ = m.authenticate(m.MUSIC_NAME, m.MUSIC_PASS)
            if m.music_token:
                break
            time.sleep(3)
        step("auth_after_plugin", bool(m.admin_token and m.music_token), "")

        st_pl, plugins, _ = m.http("GET", "/Plugins", token=m.admin_token)
        trsub_info = []
        if isinstance(plugins, list):
            trsub_info = [{"Name": p.get("Name") or p.get("name"),
                           "Status": p.get("Status") or p.get("status"),
                           "Version": p.get("Version") or p.get("version")}
                          for p in plugins if (p.get("Name") or p.get("name")) == "TRSub"]
        (OUT / "avd_plugins.json").write_text(json.dumps(trsub_info, ensure_ascii=False, indent=2),
                                              encoding="utf-8")
        active = any(t.get("Status") == "Active" for t in trsub_info)
        step("plugin_active", active, str(trsub_info)[:200])

        if active and m.admin_token:
            st_cfg, cfg_body, _ = m.http("POST", "/TRSub/Config", body={
                "TranslateProvider": "openai", "TranslateModel": "mock-model",
                "TranslateStyle": "lyric", "TranslateBaseUrl": "http://127.0.0.1:18099",
                "TranslateApiKey": "sk-ci-fictional-TestKeyOnly0123456789abcdef",
            }, token=m.admin_token)
            step("mock_translate_config", st_cfg == 200, f"HTTP {st_cfg}: {str(cfg_body)[:150]}")
    except Exception as ex:  # noqa: BLE001
        import traceback
        tb = traceback.format_exc()
        print(tb, flush=True)
        step("fatal", False, tb[-500:])
    finally:
        prep["ok"] = all(v.get("ok") for v in prep["steps"].values()) and bool(prep["steps"])
        (OUT / "avd_server_prep.json").write_text(json.dumps(prep, ensure_ascii=False, indent=2) + "\n",
                                                  encoding="utf-8")
        print("[avd-prep] done:", json.dumps(prep, ensure_ascii=False)[:1000], flush=True)


if __name__ == "__main__":
    main()
