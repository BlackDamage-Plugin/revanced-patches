#!/usr/bin/env bash
# WiFi Lab GUI kurulumu: zenity + menü dosyası + masaüstü ikonu.
# Kullanım: bash install-wifi-gui.sh
set -uo pipefail

SRC_URL="https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/wifi-lab-gui.sh"
SRC_DRV="https://drive.google.com/uc?export=download&id=1p-ux0vaQPQvxjLMpjUU76v_wmB9bdJ8v"
DEST="$HOME/wifi-test/wifi-lab-gui.sh"
APPNAME="WiFi Lab"
ICON_THEME="network-wireless"

echo "== WiFi Lab GUI kurulumu =="

# 1) zenity
if ! command -v zenity >/dev/null 2>&1; then
  echo "zenity kuruluyor..."
  sudo apt-get update -qq
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq zenity xdg-utils || {
    echo "zenity kurulamadı. Elle: sudo apt install -y zenity"; exit 1; }
fi

# 2) uygulama dosyası (script yanındaysa onu kopyala, yoksa indir)
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$HOME/wifi-test"
if [ -f "$HERE/wifi-lab-gui.sh" ]; then
  install -m 755 "$HERE/wifi-lab-gui.sh" "$DEST"; echo "GUI dosyası kopyalandı."
else
  echo "GUI dosyası indiriliyor..."
  curl -fsSL --retry 2 -o "$DEST" "$SRC_URL" || curl -fsSL --retry 2 -o "$DEST" "$SRC_DRV" || {
    echo "İndirilemedi. wifi-lab-gui.sh dosyasını ~/wifi-test/ içine kopyala."; exit 1; }
  chmod 755 "$DEST"
fi

# 3) .desktop menü kaydı (uygulama listesine girer)
mkdir -p "$HOME/.local/share/applications" "$HOME/Desktop" "$HOME/.local/bin"
cat > "$HOME/.local/bin/wifi-lab" <<EOS
#!/usr/bin/env bash
exec bash "$DEST"
EOS
chmod 755 "$HOME/.local/bin/wifi-lab"

cat > "$HOME/.local/share/applications/wifi-lab.desktop" <<EOS
[Desktop Entry]
Type=Application
Name=WiFi Lab
Comment=WiFi test laboratuvarı (monitor, handshake, kırma, ağ taraması)
Exec=$HOME/.local/bin/wifi-lab
Icon=$ICON_THEME
Terminal=false
Categories=Network;Security;
StartupNotify=true
EOS

# 4) masaüstü ikonu
cp "$HOME/.local/share/applications/wifi-lab.desktop" "$HOME/Desktop/WiFi-Lab.desktop"
chmod 755 "$HOME/Desktop/WiFi-Lab.desktop"
# XFCE: güvenilir izin
if command -v gio >/dev/null 2>&1; then gio set "$HOME/Desktop/WiFi-Lab.desktop" metadata::trusted true 2>/dev/null || true; fi
if command -v xfce4-panel >/dev/null 2>&1 || [ -d "$HOME/.config/xfce4" ]; then
  xfconf-query -c xfce4-panel -p /panels/panel-1/plugin-ids >/dev/null 2>&1 || true
fi

# 5) uygulama menüsü önbelleği
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true

echo
echo "Kuruldu."
echo "  • Masaüstünde: WiFi-Lab  ikonu"
echo "  • Uygulama menüsünde: WiFi Lab"
echo "  • İstersen terminalden: ~/.local/bin/wifi-lab"
echo
echo "İkon çalışmazsa: dosyayı sağ tık → 'Execute' / 'Güvenilir yap' de, ya da:"
echo "  bash $DEST"
