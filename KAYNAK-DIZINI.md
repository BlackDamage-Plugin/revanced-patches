# KAYNAK DİZİNİ — tüm araçlar, linkler, kurulumlar (Aralık 2026)

Tek yerde: **ne var, nasıl kurulur, resmi link, doküman linki, bizde var mı**.
Bu dosya "hiçbir eksik kalmasın" belgesidir.

---

## 0. ADAPTÖR SAYISI — net cevap
| Senaryo | Kaç adaptör | Ne alınır |
|---|---|---|
| Monitor + tarama + handshake + PMKID + deauth + WPS + kırma | **1** | sXs WiFi Pentest Twin · MT7612U · 1.600 TL |
| **Evil twin (sahte AP) tek adaptörle** | **1** (yeterli olabilir) | MT7612U **VIF (AP/VLAN) destekli** → airgeddon ≥10.42 kartı iki sanal arayüze böler (biri sahte AP, biri deauth) — `airgeddon` VIF kontrolü otomatik |
| Evil twin + **güvenilirlik / pursuit mode** (kanal değişirse takip) | **2** | 1. sXs Twin (MT7612U) + 2. **Alfa AWUS036NHA (AR9271, 2.4 GHz, ~25-30 $)** veya ucuz AR9271 (~400–450 TL) |
| Aynı anda iki iş (AP + deauth ayrı kartlarda) | **2** | yukarıdaki ikili |
| 5 GHz hedef + yedek 2.4 GHz | **2** | MT7612U (çift bant) + AR9271 (2.4 GHz) |
| 6 GHz (Wi-Fi 6E) | **3. çip gerekir** | MT7921AU — **şimdilik önerilmez** (monitor regresyonu, kernel 6.18) |

**Karar:** **1 adaptör al (sXs Twin, 1.600 TL).** Evil twin'i tek kartla VIF üzerinden dene; sorun olursa 2. kart olarak **AR9271 (~400-450 TL)** ekle → toplam 2 adaptör ~2.100 TL.
**2. kart avantajı:** aynı anda sahte AP + deauth, kanal takibi (pursuit), biri takılırsa diğeri yedek.
**2. kart kuralı:** ucuz Çin dongle'ı **alma** (RTL8811CU/8812BU "Kali uyumlu" ilanları = injection yok). Ya AR9271 ya MT7612U.

### Adaptör doğrulama (her iki kart için aynı)
```bash
lsusb | grep -i -E '0e8d:7612|0cf3:9271|0bda:8812'
iw list | grep -A8 'Supported interface modes'     # monitor + AP/VLAN (VIF) görünmeli
sudo airmon-ng start wlan0 && sudo aireplay-ng --test wlan0mon   # "Injection is working!"
```

---

## 1. PC — Web / modem analizi
| Araç | Kurulum | Resmi | Doküman |
|---|---|---|---|
| **Nikto** | `sudo apt install nikto` | github.com/sullo/nikto | cirt.net/Nikto2-docs |
| **WhatWeb** | `sudo apt install whatweb` | github.com/urbanadventurer/WhatWeb | github wiki |
| **sqlmap** | `sudo apt install sqlmap` | sqlmap.org · github.com/sqlmapproject/sqlmap | wiki |
| **Wapiti** | `sudo apt install wapiti` | wapiti-scanner.github.io | docs |
| **dirb** | `sudo apt install dirb` | dirb.sourceforge.net | — |
| **gobuster** | `sudo apt install gobuster` | github.com/OJ/gobuster | github |
| **ffuf** | `sudo apt install ffuf` | github.com/ffuf/ffuf | github |
| **wafw00f** | `pipx install wafw00f` | github.com/EnableSecurity/wafw00f | github |
| **testssl.sh** | `git clone https://github.com/drwetter/testssl.sh.git` | testssl.sh | testssl.sh/testssl.sh.1 |
| **Nuclei** | `go install github.com/projectdiscovery/nuclei/v3/cmd/nuclei@latest` veya release | github.com/projectdiscovery/nuclei | docs.projectdiscovery.io |
| **Burp Suite CE** | burpsuite.net (ücretsiz Community) | portswigger.net | — |
| **mitmproxy** | `sudo apt install mitmproxy` | mitmproxy.org · github.com/mitmproxy | docs.mitmproxy.org |
| **OWASP ZAP** | `flatpak install zaproxy` veya release | zaproxy.org | — |

## 2. PC — Ağ keşfi / envanter
| Araç | Kurulum | Resmi link |
|---|---|---|
| **Nmap 7.94** | `sudo apt install nmap` | nmap.org · book: nmap.org/book |
| **Zenmap (GUI)** | `sudo apt install zenmap` (24.04 ayrı paket) | nmap.org/zenmap |
| **NSE scriptleri** | nmap ile gelir (`/usr/share/nmap/scripts`) | nmap.org/nsedoc |
| **arp-scan** | `sudo apt install arp-scan` | github.com/royhills/arp-scan |
| **netdiscover** | `sudo apt install netdiscover` | github.com/netdiscover-scanner/netdiscover |
| **masscan** | `sudo apt install masscan` | github.com/robertdavidgraham/masscan |
| **zmap** | `sudo apt install zmap` | zmap.io |
| **nbtscan** | `sudo apt install nbtscan` | github.com/resurrecting-open-source-projects/nbtscan |
| **Angry IP Scanner** | `.deb` (GitHub release) | github.com/angryip/ipscan |
| **RustScan** | `cargo install rustscan` veya release | github.com/bee-san/RustScan |
| **mtr** | `sudo apt install mtr-tiny` | github.com/traviscross/mtr |
| **dnsutils / whois** | `sudo apt install dnsutils whois` | ISC BIND / rfc |
| **Fing / arpwatch** | Fing (Android/iOS) · `sudo apt install arpwatch` | fing.com |

## 3. PC — Trafik analizi
| Araç | Kurulum | Resmi |
|---|---|---|
| **Wireshark / tshark** | `sudo apt install wireshark tshark` | wireshark.org · wiki.wireshark.org |
| **tcpdump** | `sudo apt install tcpdump` | tcpdump.org |
| **ngrep** | `sudo apt install ngrep` | github.com/jpr5/ngrep |
| **ntopng** | `sudo apt install ntopng` | ntop.org |
| **iftop / nload** | `sudo apt install iftop nload` | ex-parrot / roland-rieber |
| **Sniffnet** | release/appimage | github.com/GyulyVGC/sniffnet |
| **Zeek** | repo (docs.zeek.org/install) | zeek.org |
| **Suricata** | `sudo apt install suricata` | suricata.io · docs |
| **Snort** | `sudo apt install snort` | snort.org |
| **Arkime** | arkime.com/releases | github.com/arkime/arkime |

## 4. PC — MITM / lab saldırı
| Araç | Kurulum | Resmi |
|---|---|---|
| **Bettercap** | `sudo apt install bettercap` | bettercap.org · github.com/bettercap/bettercap |
| **Ettercap (GUI)** | `sudo apt install ettercap-graphical` | ettercap.github.io |
| **dsniff (arpspoof)** | `sudo apt install dsniff` | monkey.org/~dugsong/dsniff |
| **proxychains4** | `sudo apt install proxychains4` | github.com/haad/proxychains |
| **RouterSploit** | `pipx install routersploit` | github.com/threat9/routersploit |
| **RouterSploit 2026** | release zip → `pipx install .` | github.com/myaiagenticos-stack/routersploit-2026 |
| **SearchSploit (exploitdb)** | `sudo apt install exploitdb` | exploit-db.com · github.com/offensive-security/exploitdb |
| **Metasploit** | `curl https://raw.githubusercontent.com/rapid7/metasploit-omnibus/master/config/templates/metasploit-framework-wrappers/msfupdate.erb > msfinstall && chmod +x msfinstall && ./msfinstall` | metasploit.com |
| **Hydra** | `sudo apt install hydra` | github.com/vanhauser-thc/thc-hydra |
| **Medusa** | `sudo apt install medusa` | github.com/jmkubicek/medusa |
| **John the Ripper** | `sudo apt install john` | openwall.com/john |
| **hashcat 7.x** | `sudo apt install hashcat` | hashcat.net · hashcat.net/wiki |
| **CrackMapExec / NetExec** | `pipx install netexec` | github.com/Pennyw0rth/NetExec |

## 5. PC — Wi-Fi (adaptör gerekir)
| Araç | Kurulum | Resmi |
|---|---|---|
| **aircrack-ng 1.7** | `sudo apt install aircrack-ng` | aircrack-ng.org · wiki |
| **hcxtools / hcxdumptool** | `sudo apt install hcxtools hcxdumptool` | github.com/ZerBea/hcxtools · hcxdumptool |
| **Kismet** | `sudo apt install kismet` | kismetwireless.net |
| **Airgeddon** | `git clone https://github.com/v1s1t0r1sh3r3/airgeddon` | github.com/v1s1t0r1sh3r3/airgeddon (wiki: VIF, Evil Twin) |
| **Wifite2** | `git clone https://github.com/derv82/wifite2` | github.com/derv82/wifite2 |
| **wifiphisher** | `git clone https://github.com/wifiphisher/wifiphisher` | wifiphisher.org |
| **Fluxion** | `git clone https://github.com/FluxionNetwork/fluxion` | github |
| **Wifipumpkin3** | `pip install wifipumpkin3` | github.com/P0cL4bs/wifipumpkin3 |
| **EAPHammer** | `git clone https://github.com/s0lst1c3/eaphammer` | github (Enterprise/evil twin) |
| **pixiewps / reaver / bully** | `sudo apt install pixiewps reaver bully` | github.com/wiire-a/pixiewps |
| **mdk4** | `sudo apt install mdk4` | github.com/aircrack-ng/mdk4 |
| **Sparrow-WiFi** | `sudo apt install sparrow-wifi` (Kali) | github.com/ghostop14/sparrow-wifi |
| **WiGLE** | wigle.net (Android app) | wigle.net |
| **WiFiAnalyzer** | `sudo apt install wifianalyzer` (24.04) veya snap | github.com/virtualabs/wifi-analyzer |

## 6. PC — Kelime listeleri & kırma
| Araç | Link |
|---|---|
| rockyou | github.com/brannondorsey/naive-hashcat/releases (14.3M) · Kali'de `/usr/share/wordlists/rockyou.txt.gz` |
| SecLists | github.com/danielmiessler/SecLists (~1 GB, `apt install seclists`) |
| utkusen Türkçe | github.com/utkusen/turkce-wordlist (`wordlist.txt` 303K) |
| hashcat kuralları | hashcat.net/wiki/doku.php?id=rule_based_attack · `/usr/share/hashcat/rules/best64.rule` |
| hcxpsktool / hcxeiutool | hcxtools ile gelir (SSID bazlı aday üretimi) |
| sayı üretici | `python3 /opt/wordlists/gen-sayisal8.py` (bizim script) |
| Türkçe kombinasyon / modem varsayılanları | **32 - Kelime Listeleri** klasörü (bizim) |

## 7. PC — Sertleştirme / savunma
| Araç | Kurulum | Resmi |
|---|---|---|
| **Lynis** | `sudo apt install lynis` | cisofy.com/lynis |
| **chkrootkit** | `sudo apt install chkrootkit` | chkrootkit.org |
| **rkhunter** | `sudo apt install rkhunter` | rkhunter.sourceforge.net |
| **ufw** | `sudo apt install ufw` | ubuntu.com |
| **OpenSnitch** | github.com/evilsocket/opensnitch | — |
| **ClamAV** | `sudo apt install clamav` | clamav.net |
| **Wazuh / OSSEC** | wazuh.com | docs |
| **Capability: firewall test** | `sudo ufw status` · `nmap -p- <kendi IP>` | — |

## 8. Android (Pad 6 · root)
| Araç | Link / kurulum | Not |
|---|---|---|
| **StrykerOSS 6.5.1** | github.com/zalexdev/strykerapp (releases) | ✅ kurulu · chroot `/data/local/stryker/release` |
| **KernelSU 3.2.0** | github.com/tiann/KernelSU · kernelsu.org | ✅ kurulu (`su` = /system/bin/su) |
| **Termux** | f-droid.org/packages/com.termux (Play sürümü eski!) | ✅ · `pkg install tsu nmap hydra python curl git` |
| **Termux:X11** | github.com/termux/termux-x11 (release .apk) | ✅ · XFCE için |
| **tsu** | `pkg install tsu` | Termux'ta root |
| **NetHunter (rootlu)** | kali.org/nethunter · github.com/offensive-security/kali-nethunter | ⚠️ kernel gerekir |
| **NetHunter Rootless** | kali.org/nethunter/nethunter-rootless | injection YOK (sadece araç) |
| **WiFi Analyzer** | Play Store / F-Droid | ✅ |
| **WiGLE** | Play Store | wardriving |
| **Fing** | Play Store | ağ taraması |
| **RouterKeygen** | F-Droid | eski modemlerin varsayılan şifreleri |
| **WPSApp / WPS Connect** | Play Store | WPS PIN testi (Stryker'da da var) |
| **Termux packages** | `pkg install nmap curl wget git python tsu openssh hydra sqlmap` | chroot dışı hızlı |
| **Pad 6 kernel projeleri** | github.com/ruik3z/kernel-pipa · github.com/avalon-firmware · github.com/liyafe1997/kernel_xiaomi_sm8250_mod | ⚠️ deneysel |

## 9. Bizim ürettiğimiz dosyalar (PC raw link)
Temel URL: `https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/<Dosya>`
| Dosya | Ne |
|---|---|
| `install-wifi-lab.sh` | ana kurulum (araçlar, kelime listesi, 7 script) |
| `install-wifi-gui.sh` | WiFi Lab grafik arayüz kurulumu |
| `install-bettercap-ui.sh` | Bettercap Web UI + Airgeddon + Wifite2 + masaüstü kısayolları |
| `install-lan-toolkit.sh` | **adaptörsüz 40+ araç** + 10 kısayol |
| `wifi-lab-gui.sh` | zenity menü (tarama, handshake, kırma, ağ) |
| `MASTER-PC.md` | PC ana belgesi |
| `MASTER-ANDROID.md` | Android(root) ana belgesi |
| `ileri-seviye-teknikler.md` | PMKID, RouterSploit, evil twin, kırma |
| `KAYNAK-DIZINI.md` | bu dosya |
| `wifi-guvenlik-yedek-2026-12-31-v21.zip` | tüm belgeler + script + wordlist |

## 10. İndirme/araştırma kaynakları (sürekli güncel)
| Kaynak | Link |
|---|---|
| HackTricks Wi-Fi | hacktricks.wiki/…/pentesting-wifi/ |
| IANA/OUI (MAC üretici) | maclookup.app · `arp-scan` MAC listesi · wireshark manuf |
| CVE/KEV | nvd.nist.gov · cisa.gov/known-exploited-vulnerabilities-catalog |
| Exploit-DB | exploit-db.com (searchsploit) |
| Router güvenlik veritabanları | routercheck.com · shodan.io |
| Türk Telekom modem rehberleri | turktelekom.com.tr/tt-destek/…/Zyxel_TT_EX3501_kilavuz |
| Zyxel destek | zyxel.com/global/en/products/fixed-broadband-access/ex3501-t0 |
| TP-Link VR300 | tp-link.com/au/support/download/archer-vr300/ |
| OpenWrt uyumluluk | openwrt.org/toh/start |
| EcoNet/EN75xx OpenWrt | econet-linux.pkt.tv |
| Bettercap rehberleri | bettercap.org/how-to/wifi/ |
| Airgeddon wiki | github.com/v1s1t0r1sh3r3/airgeddon/wiki |
| hashcat istatistik | hashcat.net/…/performance |

## 11. Doğrulama (her araç kurulunca)
```bash
# hızlı toplu kontrol
for c in nmap arp-scan netdiscover masscan nbtscan nikto whatweb sqlmap wapiti dirb gobuster ffuf \
         wireshark tshark tcpdump ngrep iftop ntopng mitmproxy ettercap hydra john medusa lynis \
         chkrootkit rkhunter ufw suricata snort hashcat aircrack-ng hcxpcapngtool hcxdumptool mdk4 pixiewps; do
  printf '%-16s %s\n' "$c" "$(command -v $c || echo EKSİK)"
done
```
**Eksik olanlar (veri altyapısı):** kismet (opsiyonel), sparrow-wifi (apt dışı), seclists (~1 GB — istersen kur), Metasploit (ağır — isteğe bağlı), Nuclei (Go gerekir).

## 12. Kaynaklar (bu turda doğrulandı)
- wifipassword.org/wifi-adapter-recommendation-2026 — AR9271 (AWUS036NHA) · MT7612U (AWUS036ACM) · TL-WN722N sadece v1 · RTL88x2BU kaçın · Intel AX kaçın
- blackmoreops.com — adaptör önerileri 2026; TL-WN722N v2/v3 = RTL8188EUS injection yok (`2357:010c`)
- Airgeddon wiki FAQ — **VIF (AP/VLAN)**: MT7612U gibi MediaTek çipler destekler; tek kartla evil twin mümkün; 2. kart DoS Pursuit Mode için
- stationx / hackersmanifest / medium — evil twin 2 adaptör (biri monitor+inject, biri AP), EAPHammer resmi kılavuzları
