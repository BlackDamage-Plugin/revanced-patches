# KISA KURULUM PROMPTU (açıklama yok, uyarı yok)

```
Ubuntu 24.04 makinemde şu kurulumu yap. Sadece uygula, yorum yazma.

1) Paket kur:
sudo apt update
sudo apt install -y bettercap sparrow-wifi zenity xdg-utils

2) Depoyu klonla:
git clone --depth 1 https://github.com/v1s1t0r1sh3r3/airgeddon.git ~/airgeddon
git clone --depth 1 https://github.com/derv82/wifite2.git ~/wifite2

3) bettercap arayüz dosyaları:
sudo bettercap -eval "caplets.update; ui.update; quit"

4) Klasör oluştur:
mkdir -p ~/Desktop/WiFi-Araclari
mkdir -p ~/.local/bin

5) ~/.local/bin/bettercap-ui dosyası (chmod 755):
#!/usr/bin/env bash
IFACE="enp2s0"
for d in /sys/class/net/*; do n=$(basename "$d"); [ -e "$d/phy80211" ] && { IFACE=$n; break; }; done
(sleep 3; xdg-open http://127.0.0.1:8081 >/dev/null 2>&1) &
sudo bettercap -iface "$IFACE" -caplet http-ui

6) ~/Desktop/WiFi-Araclari/ içine .desktop dosyaları (hepsi chmod 755):

0 - WiFi Lab.desktop
  Type=Application / Name=WiFi Lab / Terminal=false
  Exec=bash /home/USER/wifi-test/wifi-lab-gui.sh
  Icon=network-wireless

1 - Bettercap Web UI.desktop
  Type=Application / Name=Bettercap Web UI / Terminal=true
  Exec=/home/USER/.local/bin/bettercap-ui
  Icon=network-wireless

2 - Airgeddon.desktop
  Type=Application / Name=Airgeddon / Terminal=true
  Exec=bash -c "cd /home/USER/airgeddon && sudo bash airgeddon.sh"
  Icon=security-high

3 - Wifite2.desktop
  Type=Application / Name=Wifite2 / Terminal=true
  Exec=bash -c "cd /home/USER/wifite2 && sudo python3 Wifite.py --kill"
  Icon=network-wireless

8 - Raporlar.desktop
  Type=Link / Name=Raporlar / URL=file:///home/USER/wifi-test/rapor

9 - Scriptler.desktop
  Type=Link / Name=Scriptler / URL=file:///home/USER/wifi-test/scripts

7) İzinler:
chmod 755 ~/.local/bin/bettercap-ui
chmod 755 ~/Desktop/WiFi-Araclari/*.desktop
gio set ~/Desktop/WiFi-Araclari/*.desktop metadata::trusted true
update-desktop-database ~/.local/share/applications

8) Doğrula ve eksikse kur: bettercap, airgeddon, wifite2, sparrow-wifi, ~/Desktop/WiFi-Araclari/*.desktop
Çıktı olarak sadece: kurulan | yol | durum  tablosu.
```
