#!/usr/bin/env bash
# install-lan-toolkit.sh — adaptörsüz (kablolu ağ) için tüm keşif/analiz araçları.
# Tek komut:  bash install-lan-toolkit.sh
# Hata olursa durmaz: olmayan paket "ATLANDI" yazılır, devam eder. Sonda TABLO basar.

set -uo pipefail
if [ -t 1 ]; then G=$'\e[32m'; Y=$'\e[33m'; R=$'\e[31m'; B=$'\e[36m'; N=$'\e[0m'; else G=; Y=; R=; B=; N=; fi
RES="/tmp/lan-toolkit-result.txt"; : > "$RES"
ok(){ echo "OK|$1|$2" >> "$RES"; }
skip(){ echo "ATLA|$1|$2" >> "$RES"; }
step(){ echo; echo "${B}== $1 ==${N}"; }

sudo -v || { echo "sudo gerekli"; exit 1; }
( while true; do sudo -n true; sleep 60; kill -0 "$$" 2>/dev/null || exit; done ) 2>/dev/null &

LOG="$HOME/wifi-test/logs/lan-kur-$(date +%Y%m%d-%H%M%S).log"; mkdir -p "$(dirname "$LOG")"
exec > >(tee -a "$LOG") 2>&1
echo "Log: $LOG"; echo "Başlangıç: $(date)"

# ---------- 1) apt paketleri ----------
step "1/6 APT PAKETLERİ"
sudo apt-get update -qq || echo "apt update sorunlu, devam"
PKGS="nmap zenmap arp-scan netdiscover masscan nbtscan mtr-tiny whois dnsutils \
smbclient enum4linux smbmap nikto whatweb sqlmap wapiti dirb gobuster ffuf \
wireshark tshark tcpdump ngrep iftop nload ntopng mitmproxy proxychains4 dsniff \
hydra john medusa lynis chkrootkit rkhunter ufw suricata snort \
ncat tcpflow ghostscript gnuplot net-tools pciutils usbutils jq curl git python3-pip xdg-utils zenity"

INSTALLED=""; MISSING=""
for p in $PKGS; do
  if dpkg -s "$p" >/dev/null 2>&1; then INSTALLED="$INSTALLED $p"; continue; fi
  # apt-cache'te var mı?
  if apt-cache show "$p" >/dev/null 2>&1; then
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "$p" >/dev/null 2>&1 \
      && INSTALLED="$INSTALLED $p" || MISSING="$MISSING $p"
  else
    # alternatif paket ara
    alt=$(apt-cache search --names-only "^$p" 2>/dev/null | awk 'NR==1{print $1}')
    if [ -n "${alt:-}" ]; then
      sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "$alt" >/dev/null 2>&1 \
        && INSTALLED="$INSTALLED $alt" || MISSING="$MISSING $p"
    else
      MISSING="$MISSING $p"
    fi
  fi
done
# ettercap ayrı
for p in ettercap-graphical ettercap-text-only; do
  dpkg -s "$p" >/dev/null 2>&1 && break
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "$p" >/dev/null 2>&1 && INSTALLED="$INSTALLED $p" && break
done
if command -v ettercap >/dev/null 2>&1 || dpkg -s ettercap-graphical >/dev/null 2>&1; then
  ok "ettercap" "kuruldu"
else skip "ettercap" "paket bulunamadı"; fi

echo "  Kurulu:$INSTALLED"; echo "  Eksik/atlandı:${MISSING:-yok}"
note_pkgs(){ :; }
OKCOUNT=$(echo $INSTALLED | wc -w); MISSCOUNT=$(echo ${MISSING:-} | wc -w)
ok "apt paketleri" "$OKCOUNT kuruldu · ${MISSCOUNT} atlandı:${MISSING:- yok}"

# ---------- 2) Angry IP Scanner (GUI, .deb) ----------
step "2/6 ANGRY IP SCANNER (GUI)"
if ! command -v ipscan >/dev/null 2>&1; then
  url=$(curl -fsSL "https://api.github.com/repos/angryip/ipscan/releases/latest" 2>/dev/null | jq -r '.assets[]? | select(.name|endswith("_all.deb")) | .browser_download_url' | head -1)
  [ -z "${url:-}" ] && url="https://github.com/angryip/ipscan/releases/download/3.9.3/ipscan_3.9.3_all.deb"
  if curl -fsSL --retry 2 -o /tmp/ipscan.deb "$url" && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq /tmp/ipscan.deb >/dev/null 2>&1; then
    ok "angry-ip-scanner" "$(command -v ipscan || echo kuruldu)"
  else skip "angry-ip-scanner" "indirilemedi (opsiyonel)"; fi
else ok "angry-ip-scanner" "zaten kurulu"; fi

# ---------- 3) pip araçları ----------
step "3/6 PIP ARAÇLARI"
for t in wafw00f theHarvester; do
  if command -v "${t,,}" >/dev/null 2>&1 || command -v "$t" >/dev/null 2>&1; then ok "$t" "zaten kurulu"; continue; fi
  if pipx install "$t" >/dev/null 2>&1 || pip3 install --user --break-system-packages "$t" >/dev/null 2>&1; then
    ok "$t" "kuruldu"
  else skip "$t" "kurulamadı (opsiyonel)"; fi
done

# ---------- 4) testssl.sh (git) ----------
step "4/6 testssl.sh"
if [ ! -d "$HOME/testssl.sh" ]; then
  git clone --depth 1 https://github.com/drwetter/testssl.sh.git "$HOME/testssl.sh" >/dev/null 2>&1 \
    && ok "testssl.sh" "$HOME/testssl.sh/testssl.sh" || skip "testssl.sh" "klonlanamadı"
else ok "testssl.sh" "zaten var"; fi

# ---------- 5) kısayollar ----------
step "5/6 KISAYOLLAR"
DESTDIR="$HOME/Desktop/WiFi-Araclari/LAN-Araclari"; mkdir -p "$DESTDIR" "$HOME/.local/bin"
mkapp(){ # isim, komut, ikon, terminal
  local name="$1" exec="$2" icon="$3" term="${4:-false}"
  cat > "$DESTDIR/$name.desktop" <<EOS
[Desktop Entry]
Type=Application
Name=$name
Exec=$exec
Icon=$icon
Terminal=$term
Categories=Network;Security;
EOS
}
mkdir -p "$HOME/.local/share/applications"

# Zenmap
if command -v zenmap >/dev/null 2>&1; then
  mkapp "1 - Zenmap (nmap GUI)" "pkexec env DISPLAY=\$DISPLAY XAUTHORITY=\$XAUTHORITY zenmap" "network-wired" false
fi
# Wireshark
if command -v wireshark >/dev/null 2>&1; then mkapp "2 - Wireshark" "wireshark" "network-wired" false; fi
# Angry IP Scanner
if command -v ipscan >/dev/null 2>&1; then mkapp "3 - Angry IP Scanner" "ipscan" "network-wired" false; fi
# Ettercap
if command -v ettercap >/dev/null 2>&1; then mkapp "4 - Ettercap (GUI)" "pkexec ettercap -G" "security-high" false; fi
# Bettercap Web UI (varsa)
if [ -x "$HOME/.local/bin/bettercap-ui" ]; then
  ln -sf "$HOME/.local/bin/bettercap-ui" "$HOME/.local/bin/bcap-ui" 2>/dev/null || true
  mkapp "5 - Bettercap Web UI" "$HOME/.local/bin/bettercap-ui" "network-wireless" true
fi
# ntopng web paneli
if command -v ntopng >/dev/null 2>&1; then
cat > "$HOME/.local/bin/ntopng-start" <<'EOS'
#!/usr/bin/env bash
IFACE="enp2s0"
for d in /sys/class/net/*; do n=$(basename "$d"); [ "$n" = "enp2s0" ] && { IFACE=$n; break; }; done
(sleep 4; xdg-open http://127.0.0.1:3000 >/dev/null 2>&1) &
sudo ntopng -i "$IFACE" -d /var/lib/ntopng
EOS
chmod 755 "$HOME/.local/bin/ntopng-start"
mkapp "6 - ntopng (ağ paneli)" "$HOME/.local/bin/ntopng-start" "network-workgroup" true
fi
# mitmproxy web
if command -v mitmweb >/dev/null 2>&1; then
  mkapp "7 - mitmproxy (web)" "mitmweb" "applications-internet" true
fi
# Lynis (terminal)
cat > "$HOME/.local/bin/lynis-audit" <<'EOS'
#!/usr/bin/env bash
sudo lynis audit system --quick | tee "$HOME/wifi-test/rapor/lynis-$(date +%Y%m%d).txt"
read -p "Enter ile kapat..."
EOS
chmod 755 "$HOME/.local/bin/lynis-audit"
if command -v lynis >/dev/null 2>&1; then mkapp "8 - Lynis (sertleştirme)" "$HOME/.local/bin/lynis-audit" "system-run" true; fi
# Ağ raporu (hızlı keşif)
cat > "$HOME/.local/bin/lan-rapor" <<'EOS'
#!/usr/bin/env bash
# Hızlı LAN raporu: cihazlar + modem portları + modem parmak izi
OUT="$HOME/wifi-test/rapor/lan-rapor-$(date +%Y%m%d-%H%M).txt"; mkdir -p "$(dirname "$OUT")"
exec > >(tee "$OUT") 2>&1
GW=$(ip route | awk '/default/{print $3; exit}'); GW=${GW:-192.168.1.1}
echo "=== LAN RAPORU $(date) ==="
echo "--- arayüzler ---"; ip -br a | grep -v '^lo'
echo "--- ARP tarama ---"; sudo arp-scan --localnet 2>/dev/null | tail -30
echo "--- nmap ping sweep ---"; sudo nmap -sn "$(echo $GW | awk -F. '{print $1"."$2"."$3".0/24}')" 2>/dev/null | grep -E 'Nmap scan report|MAC Address'
echo "--- modem portları ---"; sudo nmap -Pn -T4 -sV -p 22,23,53,80,443,445,7547,8000,8080,8443,9100 "$GW" 2>/dev/null | head -40
echo "--- modem web ---"; whatweb -a 1 "http://$GW" 2>/dev/null | head -5
read -p "Enter ile kapat (rapor: $OUT)..."
EOS
chmod 755 "$HOME/.local/bin/lan-rapor"
mkapp "9 - LAN Raporu (hepsi)" "$HOME/.local/bin/lan-rapor" "text-x-generic" true

# Link: rapor klasörü
cat > "$DESTDIR/0 - Raporlar.desktop" <<EOS
[Desktop Entry]
Type=Link
Name=Raporlar
URL=file://$HOME/wifi-test/rapor
Icon=folder
EOS
chmod 755 "$DESTDIR"/*.desktop 2>/dev/null
command -v gio >/dev/null 2>&1 && for f in "$DESTDIR"/*.desktop; do gio set "$f" metadata::trusted true 2>/dev/null || true; done
update-desktop-database "$HOME/.local/share/applications" >/dev/null 2>&1 || true
ok "kısayollar" "$DESTDIR ($(ls -1 "$DESTDIR" | wc -l) öğe)"

# ---------- 6) tablo ----------
step "6/6 ÖZET"
echo
printf "%-16s %-10s %s\n" "ADIM" "DURUM" "NOT"
printf "%-16s %-10s %s\n" "----------------" "----------" "-------------------------------------------"
while IFS='|' read -r st adim nt; do
  if [ "$st" = "OK" ]; then c=$G; s="TAMAM"; else c=$Y; s="ATLANDI"; fi
  printf "${c}%-16s %-10s %s${N}\n" "$adim" "$s" "$nt"
done < "$RES"
echo
echo "Kısayollar: $DESTDIR"
echo "Log: $LOG"
