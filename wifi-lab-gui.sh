#!/usr/bin/env bash
# WiFi Lab — grafik arayüz (zenity). Komut yazmadan tıkla-çalıştır.
# Kurulum:  bash install-wifi-gui.sh   → masaüstüne ikon koyar
set -uo pipefail

APP="WiFi Lab"
BASE="$HOME/wifi-test"
SCRIPTS="$BASE/scripts"
CAPS="$BASE/captures"
HS="$BASE/hs"
W="/opt/wordlists"

have(){ command -v "$1" >/dev/null 2>&1; }
die_gui(){ have zenity && zenity --error --width=520 --title="$APP" --text="$1" || echo "$1"; exit 1; }
have zenity || die_gui "zenity kurulu değil.\n\nTerminali aç ve şunu çalıştır:\n  sudo apt install -y zenity\n\nSonra bu uygulamayı tekrar başlat."

TERM=""
for t in xfce4-terminal gnome-terminal konsole x-terminal-emulator xterm; do have $t && { TERM=$t; break; }; done
run_in_term(){
  local title="$1" cmd="$2"
  case "$TERM" in
    xfce4-terminal) xfce4-terminal --title="$title" --hold -x bash -lc "$cmd" ;;
    gnome-terminal) gnome-terminal --title="$title" -- bash -lc "$cmd; echo; echo 'Kapatmak için Enter'; read" ;;
    konsole)        konsole --hold -e bash -lc "$cmd" ;;
    x-terminal-emulator) x-terminal-emulator -T "$title" -e bash -lc "$cmd" ;;
    xterm)          xterm -T "$title" -hold -e bash -lc "$cmd" ;;
    *)              zenity --info --text="Terminal bulunamadı, çıktı:\n$(bash -lc "$cmd" 2>&1 | tail -20)" ;;
  esac
}
msg(){ zenity --info --width=560 --title="$APP" --text="$1" 2>/dev/null; }
ask(){ zenity --question --width=520 --title="$APP" --text="$1"; }

# adaptör var mı?
adapter_present(){
  lsusb 2>/dev/null | grep -qiE '0e8d:7612|0cf3:9271|0bda:8812|148f:3070' && return 0
  for d in /sys/class/net/*; do [ -e "$d/phy80211" ] && return 0; done
  return 1
}
gw(){ ip route 2>/dev/null | awk '/default/{print $3; exit}'; }

# ---------- işler ----------
job_status(){
  o=$(bash "$SCRIPTS/01-check.sh" 2>&1 || true)
  echo "$o" > /tmp/wifilab-status.txt
  run_in_term "Durum Kontrolü" "bash '$SCRIPTS/01-check.sh'"
}
job_devices(){
  g=$(gw); g=${g:-192.168.1.1}; net=$(echo "$g" | awk -F. '{print $1"."$2"."$3".0/24"}')
  have nmap || die_gui "nmap yok. Terminal: sudo apt install -y nmap"
  ( zenity --info --title="$APP" --text="Ağ taranıyor ($net)… 10-20 saniye." & echo $! > /tmp/zw.pid
    out=$(sudo -n nmap -sn "$net" 2>/dev/null || nmap -sn "$net" 2>/dev/null)
    kill "$(cat /tmp/zw.pid)" 2>/dev/null
    devs=$(echo "$out" | awk '/Nmap scan report/{ip=$NF; gsub(/[()]/,"",ip)} /MAC Address/{mac=$3; sub(/^\(/,"",$0); print ip"  "$0}' | sed 's/  Nmap.*//' )
    echo "$out" | awk '/Nmap scan report/{ip=$NF; gsub(/[()]/,"",ip); cur=ip} /MAC Address/{mac=$0; sub(/.*MAC Address: /,"",mac); print cur"\t"mac}' > /tmp/wl-dev.tsv
    echo "$out" > /tmp/wl-dev.txt
  )
  if [ -s /tmp/wl-dev.tsv ]; then
    zenity --text-info --width=820 --height=520 --title="$APP — Ağdaki cihazlar" --filename=/tmp/wl-dev.txt
  else msg "Cihaz çıkmadı. Çıktı:\n$(echo "$out" | head -10)"; fi
}
job_modem(){
  g=$(gw); g=${g:-192.168.1.1}
  have nmap || die_gui "nmap yok: sudo apt install -y nmap"
  ( zenity --info --title="$APP" --text="Modem ($g) portları taranıyor… 10 saniye." & echo $! > /tmp/zw.pid
    out=$(sudo -n nmap -Pn -T4 -p 22,23,53,80,443,445,7547,8000,8080,8443,9000 "$g" 2>/dev/null || nmap -Pn -T4 -p 22,23,53,80,443,445,7547,8000,8080,8443,9000 "$g" 2>/dev/null)
    kill "$(cat /tmp/zw.pid)" 2>/dev/null
    echo "$out" > /tmp/wl-modem.txt
  )
  zenity --text-info --width=820 --height=520 --title="$APP — Modem ($g) portları" --filename=/tmp/wl-modem.txt
}
job_wifi_scan(){
  if ! adapter_present; then
    msg "Wi-Fi adaptör yok — tarama için adaptör gerekli.\n\nAdaptör takıldığında bu buton çalışır.\n\nAdaptörsüz yapılacaklar:\n • 'Ağdaki cihazları listele'\n • 'Modem portlarını tara'"
    return
  fi
  run_in_term "Wi-Fi Taraması" "bash '$SCRIPTS/02-adapter.sh'; bash '$SCRIPTS/03-scan.sh'"
}
job_adapter(){
  if ! adapter_present; then
    msg "Adaptör bulunamadı.\n\nBeklenen USB: 0e8d:7612 (MT7612U) · 0cf3:9271 (AR9271) · 0bda:8812 (RTL8812AU)\n\nTak, sonra bu butona bas."
    return
  fi
  run_in_term "Adaptör testi (monitor + injection)" "bash '$SCRIPTS/02-adapter.sh'"
}
job_capture(){
  if ! adapter_present; then msg "Adaptör yok → handshake yakalanamaz.\n\nÖnce adaptör al/tak, sonra bu buton."; return; fi
  # son taramanın csv'sinden ağ seçtir
  csv=$(ls -t "$CAPS"/scan-*.csv 2>/dev/null | head -1)
  if [ -z "${csv:-}" ]; then
    msg "Önce 'Wi-Fi tara' butonuna bas (ağ listesi çıksın), sonra buraya gel."; return
  fi
  LIST=$(awk -F, 'NR>1 && $1 ~ /:/ && $6 != "" {gsub(/ /,"",$1); gsub(/^ +| +$/,"",$6); gsub(/^ +| +$/,"",$4); print $1" | "$4" | "$6}' "$csv" | sort -u | head -40)
  sel=$(echo "$LIST" | zenity --list --width=760 --height=460 --title="$APP — Hedef ağ" \
        --column="BSSID" --column="Kanal" --column="SSID" 2>/dev/null) || return
  [ -z "$sel" ] && return
  BSSID=$(echo "$sel" | awk '{print $1}')
  CH=$(echo "$sel" | awk '{print $2}')
  run_in_term "Handshake yakalama ($(echo "$sel" | cut -d' ' -f5-))" "bash '$SCRIPTS/04-capture.sh' '$BSSID' '$CH'"
  info=$(ls -t "$CAPS"/hs-*.cap 2>/dev/null | head -1)
  if [ -n "${info:-}" ] && ask "Dosya bulundu:\n$(basename "$info")\n\nŞimdi kırmayı deneyeyim mi?"; then job_crack_file "$info"; fi
}
job_convert(){
  f=$(ls -t "$CAPS"/*.cap 2>/dev/null | head -1)
  [ -z "${f:-}" ] && { msg "Hiç .cap dosyası yok.\nÖnce handshake yakala."; return; }
  run_in_term ".cap → .hc22000" "bash '$SCRIPTS/05-convert.sh' '$f'"
}
job_crack_file(){
  local f="${1:-}"
  if [ -z "$f" ]; then
    f=$(ls -t "$HS"/*.hc22000 "$CAPS"/*.cap 2>/dev/null | head -1)
    [ -z "${f:-}" ] && { msg "Kırılacak dosya yok (.hc22000 / .cap).\nÖnce handshake yakala."; return; }
  fi
  case "$f" in *.cap) run_in_term "Dönüştür" "bash '$SCRIPTS/05-convert.sh' '$f'"; f=${f%.cap}; f="$HS/$(basename "$f").hc22000";; esac
  [ -s "$f" ] || { msg "Dosya yok: $f"; return; }
  wl=$(ls "$W"/*.txt 2>/dev/null | sed "s|^$W/||")
  pick=$( (echo "rockyou"; echo "turkce"; echo "sayisal8-kisa") | zenity --list --width=420 --height=220 --title="$APP — Kelime listesi" --column="Kelime listesi" 2>/dev/null ) || return
  [ -z "${pick:-}" ] && pick="rockyou"
  WL="$W/$pick.txt"; [ -s "$WL" ] || WL="$W/rockyou.txt"
  run_in_term "Şifre kırma (hashcat · $(basename "$WL"))" "bash '$SCRIPTS/06-crack.sh' '$f' '$WL'"
}
job_cleanup(){ run_in_term "Temizlik" "bash '$SCRIPTS/07-cleanup.sh'"; }
job_reports(){ xdg-open "$BASE/rapor" >/dev/null 2>&1 || thunar "$BASE/rapor" >/dev/null 2>&1 || msg "$BASE/rapor"; }

# ---------- ana menü ----------
while true; do
  ST="adaptör: YOK"
  adapter_present && ST="adaptör: VAR ✅"
  CHOICE=$(zenity --list --width=560 --height=520 --title="$APP  —  ($ST)" \
    --text="<b>Ne yapmak istiyorsun?</b>  (komut yazmak yok, tıkla)" --hide-header \
    --column="İş" --column="Açıklama" \
    "📡  Wi-Fi ağlarını tara"                 "adaptör gerekir · 60 sn" \
    "🔌  Adaptör testi (monitor+injection)"    "adaptör takıldıysa: çalışıyor mu?" \
    "🔓  Handshake yakala (ağ seç)"            "adaptör + 1-3 dk → .cap" \
    "🔑  Şifreyi kır (hashcat)"                "RX 550 · rockyou ~10 dk" \
    "🔄  .cap → .hc22000 dönüştür"             "dosya çevirme" \
    "🏠  Ağdaki cihazları listele"             "adaptörsüz · nmap" \
    "🚪  Modem portlarını tara"                "192.168.1.1 · 10 port" \
    "📋  Durum / araç kontrolü"                "her şey yerinde mi?" \
    "🧹  Temizle (ağı normale döndür)"          "monitor'ı kapat" \
    "📁  Rapor klasörünü aç"                   "~/wifi-test/rapor" \
    "❌  Çıkış" "" \
    2>/dev/null) || exit 0

  case "$CHOICE" in
    *"ağlarını tara"*)        job_wifi_scan ;;
    *"Adaptör testi"*)        job_adapter ;;
    *"Handshake yakala"*)     job_capture ;;
    *"Şifreyi kır"*)          job_crack_file ;;
    *"dönüştür"*)             job_convert ;;
    *"cihazları listele"*)    job_devices ;;
    *"Modem portlarını"*)     job_modem ;;
    *"Durum / araç"*)         job_status ;;
    *"Temizle"*)              job_cleanup ;;
    *"Rapor klasörünü"*)      job_reports ;;
    *"Çıkış"*)                exit 0 ;;
    *) exit 0 ;;
  esac
done
