#!/usr/bin/env bash
# TV (assembleRelease) + Mobile (assembleLibreRelease) imzalı APK build'leri.
# Taze keystore /tmp altında üretilir; 4 imzalama parametresi -P ile geçilir.
set +e
WS="${GITHUB_WORKSPACE:-$(pwd)}"
OUT="$WS/.arena_apk_ci/out-apk"
mkdir -p "$OUT" /tmp/atv-src /tmp/mobile-src /tmp/apk-signing
export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}}"
echo "ANDROID_HOME=$ANDROID_HOME"

KS=/tmp/apk-signing/trsub-release.keystore
KP=$(openssl rand -hex 16)
KA="trsub"
rm -f "$KS"
# PKCS12 + farklı keypass JDK21 keytool'da BadPadding üretti; store ve key parolası AYNI olmalı.
keytool -genkeypair -v -keystore "$KS" -alias "$KA" -keyalg RSA -keysize 2048 -validity 10000 \
  -storetype PKCS12 \
  -storepass "$KP" -keypass "$KP" -dname "CN=TRSub CI, O=TRSub, C=TR" \
  > "$OUT/keytool.log" 2>&1
echo "keytool rc=$?"
keytool -list -keystore "$KS" -alias "$KA" -storepass "$KP" >> "$OUT/keytool.log" 2>&1
echo "keytool -list rc=$?"
SIGN_PROPS=(-Pkeystore.file="$KS" -Pkeystore.password="$KP" -Psigning.key.alias="$KA" \
            -Psigning.key.password="$KP" -Pjellyfin.version=1.4.0)

# ---------------- TV ----------------
tar -xzf "$WS/.arena_apk_ci/tv-src.tar.gz" -C /tmp/atv-src
cd /tmp/atv-src || exit 1
chmod +x gradlew
./gradlew :app:assembleRelease "${SIGN_PROPS[@]}" --stacktrace > "$OUT/build-tv.log" 2>&1
TV_RC=$?
echo "TV build rc=$TV_RC"
TV_APK_SRC=$(find app/build/outputs/apk -name '*.apk' 2>/dev/null | head -n 1)
if [ -n "$TV_APK_SRC" ]; then
  cp "$TV_APK_SRC" "$OUT/androidtv-release-1.4.0.apk"
  echo "TV APK: $TV_APK_SRC -> $OUT/androidtv-release-1.4.0.apk"
fi

# ---------------- Mobile ----------------
tar -xzf "$WS/.arena_apk_ci/mobile-src.tar.gz" -C /tmp/mobile-src
cd /tmp/mobile-src || exit 1
chmod +x gradlew
./gradlew :app:assembleLibreRelease "${SIGN_PROPS[@]}" --stacktrace > "$OUT/build-mobile.log" 2>&1
MOBILE_RC=$?
echo "Mobile build rc=$MOBILE_RC"
MOBILE_APK_SRC=$(find app/build/outputs/apk -name '*.apk' 2>/dev/null | head -n 1)
if [ -n "$MOBILE_APK_SRC" ]; then
  cp "$MOBILE_APK_SRC" "$OUT/mobile-libre-release-1.4.0.apk"
  echo "Mobile APK: $MOBILE_APK_SRC -> $OUT/mobile-libre-release-1.4.0.apk"
fi

# ---------------- apksigner doğrulama ----------------
APKSIGNER=$(ls "$ANDROID_HOME"/build-tools/*/apksigner 2>/dev/null | sort -V | tail -n 1)
echo "apksigner: $APKSIGNER"
TV_SIG_RC=1
MOB_SIG_RC=1
if [ -n "$APKSIGNER" ]; then
  if [ -f "$OUT/androidtv-release-1.4.0.apk" ]; then
    "$APKSIGNER" verify --verbose --print-certs "$OUT/androidtv-release-1.4.0.apk" > "$OUT/apksigner-tv.txt" 2>&1
    TV_SIG_RC=$?
  fi
  if [ -f "$OUT/mobile-libre-release-1.4.0.apk" ]; then
    "$APKSIGNER" verify --verbose --print-certs "$OUT/mobile-libre-release-1.4.0.apk" > "$OUT/apksigner-mobile.txt" 2>&1
    MOB_SIG_RC=$?
  fi
fi
echo "apksigner rc: tv=$TV_SIG_RC mobile=$MOB_SIG_RC"
export TV_RC MOBILE_RC TV_SIG_RC MOB_SIG_RC
python3 - <<'PY'
import hashlib, json, os
from pathlib import Path
out = Path(os.environ.get("GITHUB_WORKSPACE", Path.cwd())) / ".arena_apk_ci" / "out-apk"
def info(name):
    p = out / name
    if not p.exists():
        return {"exists": False}
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    return {"exists": True, "sizeBytes": p.stat().st_size, "sha256": h}
summary = {
    "tvBuildExitCode": int(os.environ.get("TV_RC", "1")),
    "mobileBuildExitCode": int(os.environ.get("MOBILE_RC", "1")),
    "tvApksignerExitCode": int(os.environ.get("TV_SIG_RC", "1")),
    "mobileApksignerExitCode": int(os.environ.get("MOB_SIG_RC", "1")),
    "tvApk": info("androidtv-release-1.4.0.apk"),
    "mobileApk": info("mobile-libre-release-1.4.0.apk"),
}
(out / "apk_build_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
print(json.dumps(summary, ensure_ascii=False, indent=2))
PY
ls -lh "$OUT"
exit 0
