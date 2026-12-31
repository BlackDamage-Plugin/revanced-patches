#!/usr/bin/env bash
# Tek tık: PC'de kurulu olan/eksik araçları raporlar. Masaüstünde kontrol-raporu.txt
RAPOR="$HOME/Desktop/kontrol-raporu.txt"
[ -d "$HOME/Desktop" ] || RAPOR="$HOME/kontrol-raporu.txt"
{
echo "=== KONTROL RAPORU $(date) ==="
echo
echo "--- ZORUNLU ARAÇLAR ---"
ZORUNLU="nmap arp-scan netdiscover masscan nbtscan rustscan nikto whatweb sqlmap wapiti dirb gobuster ffuf wafw00f wireshark tshark tcpdump ngrep iftop nload ntopng mitmproxy bettercap ettercap arpspoof proxychains4 routersploit searchsploit hydra medusa john hashcat aircrack-ng hcxpcapngtool hcxdumptool mdk4 pixiewps reaver bully airgeddon wifite lynis chkrootkit rkhunter ufw clamscan"
for c in $ZORUNLU; do
  if command -v "$c" >/dev/null 2>&1; then printf '  [OK]     %s\n' "$c"; else printf '  [EKSIK]  %s\n' "$c"; fi
done
echo
echo "--- OPSIYONEL ---"
for c in msfconsole nuclei kismet sparrow-wifi zeek suricata snort zaproxy burpsuite seclists netexec crackmapexec wifiphisher fluxion eaphammer wifipumpkin3 opensnitch; do
  if command -v "$c" >/dev/null 2>&1; then printf '  [OK]     %s\n' "$c"; else printf '  [yok]    %s  (opsiyonel)\n' "$c"; fi
done
echo
echo "--- KELİME LİSTELERİ ---"
for f in /usr/share/wordlists/rockyou.txt /usr/share/wordlists/turkce.txt /opt/wordlists/turkce-kombinasyon.txt /opt/wordlists/modem-varsayilanlari.txt /opt/wordlists/sayisal-8-kucuk.txt; do
  if [ -f "$f" ]; then printf '  [OK]     %-42s %s satır\n' "$f" "$(wc -l < "$f")"; else printf '  [yok]    %s\n' "$f"; fi
done
echo
echo "--- WIFI SÜRÜCÜLERİ (çekirdekte gömülü mü) ---"
for m in mt76x2u mt76 mt7601u ath9k_htc rt2800usb rtl8xxxu 88XXau rtl8812au; do
  if modinfo "$m" >/dev/null 2>&1; then printf '  [OK]     %s\n' "$m"; else printf '  [yok]    %s\n' "$m"; fi
done
echo
echo "--- ADAPTÖR TAKILI MI ---"
if command -v lsusb >/dev/null 2>&1; then
  lsusb | grep -i -E '0e8d:7612|0cf3:9271|0bda:8812|148f:3070|148f:5370|0e8d:7601' && echo "  ^ adaptör bulundu" || echo "  adaptör takılı değil (normal - henüz almadın)"
else echo "  lsusb yok"; fi
echo
echo "--- ARAYÜZ YETENEKLERİ ---"
for i in $(ls /sys/class/net 2>/dev/null | grep -E '^wl'); do
  echo "  $i:"; (iw list 2>/dev/null | grep -A8 "Supported interface modes" | head -10) | sed 's/^/     /'
done
echo
echo "BİTTİ. EKSİK çıkanlar sadece opsiyonel listesi olmalı."
} > "$RAPOR" 2>&1
cat "$RAPOR"
command -v zenity >/dev/null 2>&1 && zenity --text-info --title="Kontrol Raporu" --filename="$RAPOR" --width=900 --height=700 2>/dev/null
