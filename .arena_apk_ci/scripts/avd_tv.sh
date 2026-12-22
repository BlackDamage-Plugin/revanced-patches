#!/usr/bin/env bash
# TV AVD akışı: kurulum -> sunucu ekle -> kimlik bilgileriyle giriş -> müzik -> şimdi çalıyor paneli
set +e
WS="${GITHUB_WORKSPACE:-$(pwd)}"
OUT="$WS/.arena_apk_ci/out-apk"
APK="$OUT/androidtv-release-1.4.0.apk"
TAP="python3 $WS/.arena_apk_ci/scripts/ui_tap.py"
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
# Boyutu/rotasyonu zorlama: TV AVD varsayilan 1920x1080 landscape duzeni korunur
adb shell wm size reset || true
adb shell settings put system accelerometer_rotation 0 || true
adb shell settings put system user_rotation 0 || true

adb install -r "$APK" > "$OUT/tv-install.log" 2>&1
echo "install rc=$? ($(tail -n 2 "$OUT/tv-install.log"))"
adb shell pm grant org.jellyfin.androidtv android.permission.POST_NOTIFICATIONS 2>/dev/null || true

adb shell monkey -p org.jellyfin.androidtv -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 9
adb exec-out screencap -p > "$OUT/tv-launch.png" 2>/dev/null
$TAP dump-save "$OUT/tv-launch.xml" || true
# Olası uyarı iletişim kutusunu kapatmayı dene (yoksa zararsız)
$TAP tap-text "OK" || true
sleep 2

# Sunucu ekleme ekranı (fragment_server_add: address + confirm)
$TAP tap-text "Add server" || $TAP tap-text "Add Server" || $TAP tap-desc "Add" || true
sleep 3
adb exec-out screencap -p > "$OUT/tv-server-add.png" 2>/dev/null
$TAP tap-edit-id "address" || $TAP tap-id "address" || $TAP tap-edit || true
sleep 3
for _try in 1 2 3; do
  # Önce alanı temizle (çoğalmış adresi önle): imleci sona al + 60x DEL
  adb shell input keyevent 123 || true
  adb shell 'for i in $(seq 1 60); do input keyevent 67; done' || true
  adb shell input text 'http://127.0.0.1:8096' || true
  sleep 2
  $TAP dump-save "$OUT/tv-server-typed.xml" || true
  if grep -q 'text="http://127.0.0.1:8096"' "$OUT/tv-server-typed.xml" 2>/dev/null; then
    echo "sunucu adresi yazıldı (deneme $_try)"
    break
  fi
  echo "adres doğrulanamadı (deneme $_try) — yeniden odaklanılıyor"
  $TAP tap-edit-id "address" || $TAP tap-edit || true
  sleep 2
  adb shell input keyevent 123 || true
done
adb exec-out screencap -p > "$OUT/tv-server-typed.png" 2>/dev/null || true
# Klavyeyi kapat (confirm butonu klavye altında kalmasın)
adb shell input keyevent 4 || true
sleep 2
# DONE (IME) dene — form onayini tetikleyebilir
$TAP tap-text "DONE" || true
sleep 2
$TAP tap-id "confirm" || $TAP tap-text "Connect" || true
sleep 1
# D-Pad ile confirm'e inip ENTER (dokunmatik odak tutmuyorsa yedek)
adb shell input keyevent 20 || true
sleep 1
adb shell input keyevent 20 || true
sleep 1
adb shell input keyevent 23 || true
for _try in 1 2 3 4; do
  sleep 7
  $TAP dump-save "$OUT/tv-login-select.xml" || true
  if grep -q "Who's watching" "$OUT/tv-login-select.xml" 2>/dev/null || grep -q "server_button" "$OUT/tv-login-select.xml" 2>/dev/null; then
    echo "Who's watching ekrani goruldu (deneme $_try)"
    break
  fi
  echo "Who's watching bekleniyor (deneme $_try) — Connect tekrar deneniyor"
  $TAP tap-id "confirm" || $TAP tap-text "Connect" || true
done
adb exec-out screencap -p > "$OUT/tv-login-select.png" 2>/dev/null

# "Who's watching?" ekranında sunucu kartını seç: odak Add account'ta olduğu için
# D-Pad RIGHT ile server_button'a geç + ENTER; dokunma yedek olarak denenir.
if grep -q "server_button" "$OUT/tv-login-select.xml" 2>/dev/null; then
  for _tur in 1 2 3 4; do
    # Tur 1: ENTER (odaktaki Add account); Tur 2: RIGHT+ENTER (server_button);
    # Tur 3: Add account'a dokunma + ENTER; Tur 4: RIGHT+ENTER tekrar
    if [ "$_tur" = "2" ] || [ "$_tur" = "4" ]; then
      adb shell input keyevent 22 || true
      sleep 1
    elif [ "$_tur" = "3" ]; then
      $TAP tap-id "add_user_button" || true
      sleep 1
    fi
    if [ "$_tur" != "1" ]; then
      adb shell input keyevent 23 || true
    else
      adb shell input keyevent 23 || true
    fi
    sleep 5
    $TAP dump-save "$OUT/tv-user-select.xml" || true
    grep -o 'text="[^"]*"[^>]*focused="true"' "$OUT/tv-user-select.xml" 2>/dev/null | head -2 || true
    grep -o 'focused="true"[^>]*' "$OUT/tv-user-select.xml" 2>/dev/null | head -2 || true
    if ! grep -q "Who's watching" "$OUT/tv-user-select.xml" 2>/dev/null; then
      echo "tur $_tur: Who's watching asildi"
      break
    fi
    echo "tur $_tur: hala Who's watching"
  done
fi
for _try in 1 2 3; do
  sleep 4
  $TAP dump-save "$OUT/tv-user-select.xml" || true
  if grep -q "add_user_button\|use_credentials\|username and password" "$OUT/tv-user-select.xml" 2>/dev/null || grep -q "text=\"admin\|Enter your" "$OUT/tv-user-select.xml" 2>/dev/null; then
    echo "kullanici secim ekrani (deneme $_try)"
    break
  fi
  if grep -q "Enter server address" "$OUT/tv-user-select.xml" 2>/dev/null; then
    echo "hala adres formundayiz (deneme $_try) — server_button tekrar deneniyor"
    $TAP tap-id "server_button" || true
    adb shell input keyevent 23 || true
  fi
done
adb exec-out screencap -p > "$OUT/tv-user-select.png" 2>/dev/null

# Kimlik bilgileriyle giriş (fragment_user_login_credentials)
$TAP tap-id "use_credentials" || $TAP tap-text "username and password" || $TAP tap-text "Username" || $TAP tap-text "Log in manually" || true
sleep 3
$TAP tap-edit-id "username" || $TAP tap-id "username" || true
sleep 2
adb shell input text 'admin' || true
sleep 1
$TAP dump-save "$OUT/tv-login-user.xml" || true
if ! grep -q "admin" "$OUT/tv-login-user.xml" 2>/dev/null; then
  $TAP tap-edit-id "username" || $TAP tap-edit || true
  sleep 2
  adb shell input text 'admin' || true
  sleep 1
fi
$TAP tap-edit-id "password" || $TAP tap-id "password" || true
sleep 2
adb shell input text 'TrsubAdmin!2026x' || true
sleep 1
adb exec-out screencap -p > "$OUT/tv-login-filled.png" 2>/dev/null
$TAP dump-save "$OUT/tv-login-filled.xml" || true
adb shell input keyevent 4 || true
sleep 2
$TAP tap-id "confirm" || $TAP tap-text "Login" || $TAP tap-text "Sign In" || true
sleep 12
adb exec-out screencap -p > "$OUT/tv-home.png" 2>/dev/null
$TAP dump-save "$OUT/tv-home.xml" || true

# Müzik kütüphanesini aç ve ilk parçayı oynat (TRSub paneli AudioNowPlayingFragment içinde)
$TAP tap-text "Muzik" || $TAP tap-text "Music" || true
sleep 7
adb exec-out screencap -p > "$OUT/tv-library.png" 2>/dev/null
$TAP dump-save "$OUT/tv-library.xml" || true
for TITLE in "Shape of You" "Blinding Lights" "Hello"; do
  if $TAP tap-text "$TITLE"; then
    echo "oynatılıyor: $TITLE"
    break
  fi
done
sleep 10
adb exec-out screencap -p > "$OUT/tv-nowplaying.png" 2>/dev/null
$TAP dump-save "$OUT/tv-nowplaying.xml" || true
# Ayrıntı ekranı açıldıysa ortala/seç ile çalmayı başlatmayı dene
adb shell input keyevent 23 || true
sleep 8
adb exec-out screencap -p > "$OUT/tv-nowplaying2.png" 2>/dev/null

# Ayarlar -> TRSub ekranı kanıtı (deneme; başarısızsa ekran görüntüleri yine de kanıt)
adb shell monkey -p org.jellyfin.androidtv -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
sleep 6
$TAP tap-desc "Settings" || $TAP tap-text "Settings" || true
sleep 4
adb exec-out screencap -p > "$OUT/tv-settings-list.png" 2>/dev/null
$TAP tap-text "TRSub" || true
sleep 4
adb exec-out screencap -p > "$OUT/tv-settings-trsub.png" 2>/dev/null
$TAP dump-save "$OUT/tv-settings-trsub.xml" || true

ls -lh "$OUT" | tail -n 50
exit 0
