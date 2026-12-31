#!/usr/bin/env bash
# Hazır uygulamaları kurar: Bettercap Web UI + Airgeddon + Wifite2 + Sparrow
# Masaüstüne ikonlar koyar. Kullanım: bash install-bettercap-ui.sh
set -uo pipefail

echo "== Hazır araçlar kurulumu =="

# 1) bettercap + caplets/ui
if ! command -v bettercap >/dev/null 2>&1; then
  echo "bettercap kuruluyor..."; sudo apt-get update -qq
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq bettercap || echo "bettercap kurulamadı"
fi
echo "bettercap caplets/ui indiriliyor (internet gerekir)..."
sudo bettercap -eval "caplets.update; ui.update; quit" >/dev/null 2>&1 || echo "  (ui.update başarısız — sonra tekrar deneriz)"

# 2) airgeddon
if [ ! -d "$HOME/airgeddon" ]; then
  echo "airgeddon indiriliyor..."
  git clone --depth 1 https://github.com/v1s1t0r1sh3r3/airgeddon.git "$HOME/airgeddon" 2>/dev/null || echo "airgeddon indirilemedi"
fi

# 3) wifite2
if [ ! -d "$HOME/wifite2" ]; then
  echo "wifite2 indiriliyor..."
  git clone --depth 1 https://github.com/derv82/wifite2.git "$HOME/wifite2" 2>/dev/null || echo "wifite2 indirilemedi"
fi

# 4) sparrow-wifi (opsiyonel)
if ! command -v sparrow-wifi >/dev/null 2>&1; then
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq sparrow-wifi >/dev/null 2>&1 || echo "sparrow-wifi kurulamadı (opsiyonel)"
fi

ICON="network-wireless"
mkdir -p "$HOME/.local/share/applications" "$HOME/Desktop"

# --- Bettercap Web UI ikonu ---
cat > "$HOME/.local/bin/bettercap-ui" <<'EOS'
#!/usr/bin/env bash
# Bettercap Web UI başlat: arayüz seç, tarayıcı aç
IFACE=""
for d in /sys/class/net/*; do n=$(basename "$d"); [ -e "$d/phy80211" ] && { IFACE=$n; break; }; done
if [ -z "$IFACE" ]; then
  IFACE="$(zenity --entry --title='Bettercap Web UI' --text='Wi-Fi adaptör arayüzü (boş = kablolu enp2s0):' --entry-text='enp2s0' 2>/dev/null)" || exit 0
fi
URL="http://127.0.0.1:8081"
(sleep 3; xdg-open "$URL" >/dev/null 2>&1 || true) &
sudo bettercap -iface "${IFACE}" -caplet http-ui
EOS
chmod 755 "$HOME/.local/bin/bettercap-ui"

cat > "$HOME/Desktop/Bettercap-Web-UI.desktop" <<EOS
[Desktop Entry]
Type=Application
Name=Bettercap Web UI
Comment=WiFi/ag tarama, deauth, handshake (tarayicida acilir)
Exec=$HOME/.local/bin/bettercap-ui
Icon=$ICON
Terminal=true
Categories=Network;Security;
EOS

# --- Airgeddon ikonu ---
if [ -d "$HOME/airgeddon" ]; then
cat > "$HOME/Desktop/Airgeddon.desktop" <<EOS
[Desktop Entry]
Type=Application
Name=Airgeddon
Comment=WiFi denetim menusu (WPS, handshake, PMKID, evil twin)
Exec=bash -c "cd $HOME/airgeddon && sudo bash airgeddon.sh"
Icon=security-high
Terminal=true
Categories=Network;Security;
EOS
fi

# --- Wifite2 ikonu ---
if [ -d "$HOME/wifite2" ]; then
cat > "$HOME/Desktop/Wifite2.desktop" <<EOS
[Desktop Entry]
Type=Application
Name=Wifite2
Comment=Otomatik WiFi denetimi (hepsini sirayla dener)
Exec=bash -c "cd $HOME/wifite2 && sudo python3 Wifite.py --kill"
Icon=network-wireless
Terminal=true
Categories=Network;Security;
EOS
fi

chmod 755 "$HOME/Desktop"/*.desktop 2>/dev/null
command -v gio >/dev/null && for f in "$HOME/Desktop"/*.desktop; do gio set "$f" metadata::trusted true 2>/dev/null || true; done
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true

echo
echo "Bitti. Masaüstünde 3 ikon olur:"
echo "  Bettercap Web UI  → tarayıcıda 127.0.0.1:8081 (tıkla-çalıştır)"
echo "  Airgeddon         → numaralı menü (WPS, handshake, PMKID)"
echo "  Wifite2           → otomatik tarama+dener"
echo
echo "Not: tarayıcı açılmazsa elle: http://127.0.0.1:8081"
echo "     bettercap'i kapatmak: terminalde Ctrl+C"
