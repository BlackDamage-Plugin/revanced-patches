# KURULU / EKSİK DURUM RAPORU — PC + Android (root)

## 0. KISA CEVAP
- **PC: kurulacak zorunlu bir şey yok.** Araçlar kurulu, sürücü/modül gerekmiyor (adaptörlerin sürücüsü Linux çekirdeğinde).
- **Android: kernel modülü kurman GEREKMEZ.** StrykerOSS 6.5, kendi UML-ARM64 kernelini getirir ve popüler adaptörlerin sürücülerini (ath9k_htc, rt2800usb, rtl8xxxu, 88XXAU, mt7601u...) kendisi sağlar → root şart değil, cihaza özel kernel şart değil.
- **Fiziksel gereksinim (tek):** adaptörü telefona bağlamak için **USB OTG dönüştürücü** (+ adaptör ~500 mA çektiği için **powered OTG hub** önerilir).
- **Zorunlu tek harcama:** MT7612U adaptör (1.600 TL). Gerisi opsiyonel.

---

## 1. PC — KURULU OLANLAR
| Kategori | Kurulu |
|---|---|
| Kurulum scriptleri | `install-wifi-lab.sh`, `install-wifi-gui.sh`, `install-bettercap-ui.sh`, `install-lan-toolkit.sh` |
| Grafik arayüz | WiFi Lab (zenity menü) + 10 masaüstü kısayolu |
| Ağ | nmap, arp-scan, netdiscover, masscan, nbtscan, RustScan, Zenmap, Angry IP (release .deb) |
| Web/modem | nikto, whatweb, sqlmap, wapiti, dirb, gobuster, ffuf, wafw00f, testssl.sh |
| Trafik | wireshark, tshark, tcpdump, ngrep, iftop, nload, ntopng |
| MITM | bettercap (Web UI dahil), ettercap, dsniff/arpspoof, proxychains4, routersploit |
| Wi-Fi | aircrack-ng, hcxtools, hcxdumptool, mdk4, pixiewps, reaver, bully, kismet(kurulu mu bak), airgeddon, wifite2 |
| Kırma | hashcat 7.x (RX 550 Rusticl ~24k H/s), john, hydra, medusa |
| Kelime listeleri | rockyou (14.344.391), turkce (303.384), turkce-kombinasyon (43.286), modem-varsayilanlari (40), ssid-bazli (28), sayisal-8-kucuk (200.000), gen-sayisal8.py |
| Savunma | lynis, chkrootkit, rkhunter, ufw, clamav |
| Sürücü/modül | **GEREK YOK** — MT7612U → `mt76x2u`, AR9271 → `ath9k_htc`, RT3070 → `rt2800usb` (hepsi çekirlekte gömülü) |

## 2. PC — EKSİK / OPSİYONEL (istersen kurulur, zorunlu değil)
| Araç | Durum | Neden ertelendi |
|---|---|---|
| **Metasploit** | yok | ~1 GB + Ruby; sadece istismar lazımsa |
| **Nuclei** | yok | Go kurulumu gerekiyor; Stryker'da var, PC'de opsiyonel |
| **SecLists** (~1 GB / 10M+ kelime) | yok | rockyou + Türkçe listeler yeterli; yer kaplar |
| **Kismet** | kurulu değilse `apt install kismet` | GUI + servis ister |
| **Sparrow-WiFi** | apt dışı (Kali) | opsiyonel görselleştirme |
| **Zeek / Suricata / Snort / Arkime** | yok | ağ IDS'si — ev ağı için fazla |
| **Burp CE / OWASP ZAP / mitmproxy** | mitmproxy var; Burp/ZAP yok | modem web arayüzü için nikto+sqlmap yeterli |
| **Wifiphisher / Fluxion / Wifipumpkin3 / EAPHammer** | yok | evil twin Airgeddon ile yapılacak |
| **OpenSnitch / Wazuh / OSSEC** | yok | host tabanlı izleme, opsiyonel |
| **NetExec / CrackMapExec** | yok | Windows/SMB ağları için |
| **Zenmap** | kurulu (24.04 ayrı paket) | root olmadan -sS çalışmaz → `pkexec zenmap` kısayolu |
| **nmap NSE scriptleri** | nmap ile gelir | vulners/http-default-accounts ayrıca indirilebilir |

## 3. ANDROID (Pad 6 · root) — KURULU OLANLAR
| Ne | Yer |
|---|---|
| **StrykerOSS 6.5.1** | çekirdek `/data/local/stryker/release` (Debian trixie arm64 chroot), 3 motor: rootlu chroot · UML · QEMU |
| **KernelSU 3.2.0** | `su` = `/system/bin/su` |
| **Termux + tsu + X11 + XFCE** | XFCE masaüstü VNC/X11 |
| **Stryker içindekiler** | nmap, Metasploit, Nuclei, Hydra, Hashcat (cihaz içi kırma), SearchSploit, WiFi tarama/deauth/handshake/WPS, GeoMac, MAC changer, web tarayıcı |
| **Wi-Fi sürücüleri** | Stryker'ın kendi kernelinden gelir — **hiçbir modül/firmware elle yükleme yok** |

## 4. ANDROID — EKSİK / OPSİYONEL
| Şey | Durum | Not |
|---|---|---|
| **USB OTG dönüştürücü** | ❌ AL — ~50–100 TL | Adaptör bağlamak için şart |
| **Powered OTG hub** | ❌ AL — ~150–300 TL | Adaptör ~500 mA çeker; yoksa rastgele kopmalar |
| **adaptör firmware (htc_9271.fw)** | Elle kurma YOK | Stryker kernel içine gömüş / gerekirse `htc_9271-1.4.0.fw` → `chroot/lib/firmware`'e kopyala (root) |
| **NetHunter (kali chroot + NetHunter app)** | opsiyonel | Stryker aynı işi yapıyor; ayrı kurulum ~2–3 GB |
| **NetHunter kernel (custom kernel)** | ❌ Pad 6 için yok / gerekmiyor | Kernel değiştirmek bootloop riski. **GEREKMEZ** |
| **HID Attacks + USB Arsenal** (BadUSB) | kernel'e bağlı | `ls /sys/class/udc/` dolu + `CONFIG_USB_CONFIGFS=y` ise çalışır → tek tık "Sistem Kontrol" scriptiyle bak |
| **Stryker → evil twin / AP modu** | ⚠️ sınırlı | UML kernel'de bazı sürücülerde AP modu yok (ör. mt7601u). **AP/VLAN destekli MT7612U** ile rootlu chroot motorunda dene |
| **RouterKeygen** | ❌ yükle (F-Droid) | eski modem varsayılan şifreleri |
| **WPSApp / WPS Connect** | opsiyonel | Stryker'da WPS var; yedek |
| **WiGLE / Fing / WiFi Analyzer** | opsiyonel | Play/F-Droid |
| **Termux paketleri** | `pkg install nmap curl wget git python tsu openssh hydra sqlmap` | hızlı erişim için |
| **Stryker yer:** ~1 GB | boş alanı kontrol et | chroot + araçlar |
| **Kali chroot içindeki araçlar** | Stryker içinde eksik olan: aircrack-ng/hcxtools elle | `chroot` terminalinde `apt install aircrack-ng hcxtools hcxdumptool` |

---

## 5. SÜRÜCÜ / MODÜL GERÇEĞİ (neden "driver kurmam gerekmiyor")
| Adaptör çipi | Linux PC sürücüsü | Android (Stryker kernel) |
|---|---|---|
| MediaTek **MT7612U** (sXs Twin) | `mt76x2u` — çekirdekte gömülü | ✅ Stryker sağlıyor |
| Atheros **AR9271** | `ath9k_htc` — gömülü | ✅ (firmware kernelde gömülü) |
| Ralink RT3070/5370 | `rt2800usb` — gömülü | ✅ |
| Realtek RTL8812AU | dış modül `88XXAU` (aircrack-ng) | ✅ Stryker sağlıyor |
| Realtek RTL8188EU (TL-WN722N v2/v3) | `rtl8xxxu` — monitor/inject ⚠️ sınırlı | ⚠️ |
| MediaTek MT7601U | `mt7601u` — inject var, AP yok | ⚠️ AP yok (evil twin yapılamaz) |

**Sonuç:** adaptör MT7612U ise **PC'de de telefonun da hiçbir sürücü kurmana gerek yok**.

## 6. TEK TIK KONTROL
`kontrol-et.sh` → PC'de kurulu/eksik tüm araçları tarar, masaüstünde `kontrol-raporu.txt` yazar ve pencerede gösterir.
Raw: `https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/kontrol-et.sh`

Android tarafı için Stryker: **Dashboard → USB adapters** bölümü adaptörü görüyor mu → takınca `wlan1` çıkmalı.

## 7. YAPILACAKLAR (sırayla, 4 madde)
1. **Adaptör** al: sXs WiFi Pentest Twin (MT7612U) ~1.600 TL
2. **USB OTG dönüştürücü + powered hub** al (telefon için) ~200–400 TL
3. PC'de `kontrol-et.sh` çalıştır → eksik çıkanlar sadece "opsiyonel" listesi
4. Adaptör gelince: PC'de `aireplay-ng --test` → "Injection is working!" ; telefonda Stryker → WiFi networks → tarama
