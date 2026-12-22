#!/usr/bin/env bash
# Mobil AVD akışı: kurulum -> sunucu adresi -> WebView girişi (CDP) -> panel kanıtları
set +e
WS="${GITHUB_WORKSPACE:-$(pwd)}"
OUT="$WS/.arena_apk_ci/out-apk"
APK="$OUT/mobile-libre-release-1.4.0.apk"
mkdir -p "$OUT"
echo "APK=$APK"
ls -lh "$APK" || true

adb wait-for-device
for _ in $(seq 1 90); do
  BOOTED=$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')
  [ "$BOOTED" = "1" ] && break
  sleep 2
done
echo "boot_completed=$BOOTED"

adb reverse tcp:8096 tcp:8096 || true

adb install -r "$APK" > "$OUT/mobile-install.log" 2>&1
echo "install rc=$? ($(tail -n 2 "$OUT/mobile-install.log"))"
adb shell pm grant org.jellyfin.mobile android.permission.POST_NOTIFICATIONS 2>/dev/null || true

adb shell monkey -p org.jellyfin.mobile -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 7
adb exec-out screencap -p > "$OUT/mobile-connect.png" 2>/dev/null
python3 "$WS/.arena_apk_ci/scripts/ui_tap.py" dump-save "$OUT/mobile-connect.xml" || true

# Sunucu adresi alanına dokun ve adresi yaz
python3 "$WS/.arena_apk_ci/scripts/ui_tap.py" tap-edit || \
  python3 "$WS/.arena_apk_ci/scripts/ui_tap.py" tap-text "Server URL" || true
sleep 1
adb shell input text 'http://127.0.0.1:8096' || true
sleep 1
adb exec-out screencap -p > "$OUT/mobile-connect-typed.png" 2>/dev/null
python3 "$WS/.arena_apk_ci/scripts/ui_tap.py" tap-text "Connect" || true
sleep 10
adb exec-out screencap -p > "$OUT/mobile-webview-login.png" 2>/dev/null
python3 "$WS/.arena_apk_ci/scripts/ui_tap.py" dump-save "$OUT/mobile-webview-login.xml" || true

# Uygulama süreci canlı olana kadar bekle (CDP pidof için)
for _ in $(seq 1 20); do
  adb shell pidof org.jellyfin.mobile >/dev/null 2>&1 && break
  sleep 2
done

# CDP ile giriş + çalma + panel etkileşimleri (trsub.js)
python3 "$WS/.arena_apk_ci/scripts/cdp_mobile.py" > "$OUT/mobile-cdp.log" 2>&1 || true
tail -n 20 "$OUT/mobile-cdp.log" || true

ls -lh "$OUT" | tail -n 40
exit 0
