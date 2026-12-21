#!/usr/bin/env bash
set +e
WS="${GITHUB_WORKSPACE:-$(pwd)}"
export CI_OUT_DIR="$WS/.arena_lyrics_ci/out-server"
export SRC_DIR="/tmp/server-work/jellyfin-plugin-trsub"
mkdir -p "$CI_OUT_DIR" /tmp/server-work

dotnet --info > "$CI_OUT_DIR/dotnet-info.txt" 2>&1

cp "$WS/.arena_lyrics_ci/server-src.tar.gz" /tmp/server-work/
cd /tmp/server-work
tar -xzf server-src.tar.gz
cd "$SRC_DIR"

echo "== Building net10.0 (Jellyfin 12) =="
rm -rf obj bin /tmp/obj-net10
dotnet build Jellyfin.Plugin.TRSub.csproj -c Release -o /tmp/out-net10 -p:BaseIntermediateOutputPath=/tmp/obj-net10/ --nologo > "$CI_OUT_DIR/build-net10.log" 2>&1
NET10_RC=$?; export NET10_RC

echo "== Building net9.0 (Jellyfin 10.11) =="
rm -rf obj bin /tmp/obj-net9
dotnet build Jellyfin.Plugin.TRSub.jf1011.csproj -c Release -o /tmp/out-net9 -p:BaseIntermediateOutputPath=/tmp/obj-net9/ --nologo > "$CI_OUT_DIR/build-net9.log" 2>&1
NET9_RC=$?; export NET9_RC

python3 - <<'PY'
import json, os, re
from pathlib import Path
out = Path(os.environ["CI_OUT_DIR"])
summary = {}
for tag, logname, rc in [("net10.0", "build-net10.log", int(os.environ.get("NET10_RC","1"))), ("net9.0", "build-net9.log", int(os.environ.get("NET9_RC","1")))]:
    txt = (out / logname).read_text(encoding="utf-8", errors="replace")
    warns = re.findall(r": warning [A-Z]+\d+.*", txt)
    errs = re.findall(r": error [A-Z]+\d+.*", txt)
    uwarns = list(dict.fromkeys(warns))
    summary[tag] = {"exitCode": rc, "warningCount": len(uwarns), "allWarningLineCount": len(warns), "errorCount": len(errs), "warningsSample": uwarns[:30], "errorsSample": errs[:30]}
(out / "build_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
PY

if [ "$NET10_RC" -ne 0 ]; then
  echo "net10.0 build failed; skipping live server tests (logs saved in out-server/)."
  exit 0
fi

cd "$WS"
export PYTHONUNBUFFERED=1
python3 "$WS/.arena_lyrics_ci/scripts/server_ci.py" install > "$CI_OUT_DIR/step-install.log" 2>&1
python3 "$WS/.arena_lyrics_ci/scripts/server_ci.py" phase1  > "$CI_OUT_DIR/step-phase1.log" 2>&1
python3 "$WS/.arena_lyrics_ci/scripts/server_ci.py" phase2  > "$CI_OUT_DIR/step-phase2.log" 2>&1
python3 "$WS/.arena_lyrics_ci/scripts/server_ci.py" phase3  > "$CI_OUT_DIR/step-phase3.log" 2>&1

# Canlı Jellyfin sürecini kapat
python3 -c "import sys; sys.path.insert(0, '$WS/.arena_lyrics_ci/scripts'); import server_ci; server_ci.stop_jellyfin()" || true

# Canlı Jellyfin 12.4'te Active doğrulanmış eklenti klasörünün zip'ini al (deliverable için birebir aynı dosyalar)
python3 - <<'PYZIP'
from pathlib import Path
import zipfile
pdir = Path("/tmp/jf-live/data/plugins/TRSub_1.4.0")
out = Path("/home/runner/work/revanced-patches/revanced-patches/.arena_lyrics_ci/out-server/TRSub-1.4.0-plugin.zip")
if pdir.exists():
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(pdir.rglob("*")):
            if f.is_file() and f.suffix.lower() in (".dll", ".json"):
                z.write(f, f.relative_to(pdir).as_posix())
    print("Plugin zip hazır:", out, out.stat().st_size)
else:
    print("Plugin klasörü bulunamadı, zip atlandı")
PYZIP

echo "=== SERVER CI SUMMARY ==="
cat "$CI_OUT_DIR/e1_e4_summary.json" 2>/dev/null || true
echo "=== BUILD SUMMARY ==="
cat "$CI_OUT_DIR/build_summary.json" || true
exit 0
