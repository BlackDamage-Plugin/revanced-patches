# ANA BELGE — PC (Ubuntu 24.04 · blackdamage)

**Kapsam:** adaptörsüz (kablolu ağ) + adaptörlü (USB Wi-Fi) tüm testler.
**Cihaz:** i5-9400F · RX 550 (Rusticl, hashcat WPA 24.146 H/s) · 15 GiB RAM · NVMe 455G (340G boş) · enp2s0 192.168.1.100/24 · kablosuz arayüz YOK
**Kernel:** 6.8.0-163-generic · XFCE · Masaüstü: `~/Desktop/WiFi-Araclari/`

---

## 1. Kurulu sistem — özet
| Katman | Durum | Nerede |
|---|---|---|
| Kablolu ağ araçları (40+) | ✅ kuruldu | apt · `~/Desktop/WiFi-Araclari/LAN-Araclari/` |
| Wi-Fi Lab (tıkla-çalıştır menü) | ✅ | `~/Desktop/WiFi-Araclari/0 - WiFi Lab.desktop` |
| Bettercap Web UI | ✅ | `~/Desktop/WiFi-Araclari/1 - Bettercap Web UI.desktop` |
| Airgeddon / Wifite2 | ✅ klon | `~/airgeddon` · `~/wifite2` (adaptör gerekir) |
| hashcat + Rusticl | ✅ | `RUSTICL_ENABLE=radeonsi hashcat -m 22000 -d 1 -w 3` |
| Kelime listeleri | ✅ | `/opt/wordlists/rockyou.txt` (14.344.391) · `turkce.txt` (303.384) · `sayisal8-kisa.txt` (11.000) · `gen-sayisal8.py` |
| WiFi Lab scriptleri | ✅ | `~/wifi-test/scripts/01..07 + run-all` |
| Raporlar | — | `~/wifi-test/rapor/` |
| **USB Wi-Fi adaptör** | ❌ **henüz yok** | sXs Twin MT7612U (1.600 TL) |

## 2. Kurulum linkleri (tekrar gerekirse)
| İş | Komut / link |
|---|---|
| Ana kurulum (araçlar, wordlist, script) | `curl -fsSL -o ~/install-wifi-lab.sh https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/install-wifi-lab.sh && bash ~/install-wifi-lab.sh` |
| Grafik arayüz (WiFi Lab) | `.../install-wifi-gui.sh` |
| Hazır araçlar (bettercap UI, airgeddon, wifite2) | `.../install-bettercap-ui.sh` |
| **Adaptörsüz tam paket (40+ araç)** | `.../install-lan-toolkit.sh` |
| Raw taban: `https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/<dosya>` | Drive aynası: 10 - PC klasörü |
| Adaptör satın alma | sxs.academy/urun/twin (MT7612U, 1.600 TL) · yedek AR9271 400–450 TL |
| VR300 router (bedava lab hedefi) | elinde · `http://192.168.1.2` (WDS Scan için) |
| Modem (ana) | `http://192.168.1.1` · admin · şifre modem etiketinde |

---

## 3. ADAPTÖRSÜZ — bugün yapılabilecek her şey
### 3.1 Kısayollar (tıkla-çalıştır)
`~/Desktop/WiFi-Araclari/`
```
0 - WiFi Lab            → menü: ağ cihazları, modem portları, durum
1 - Bettercap Web UI    → tarayıcı 127.0.0.1:8081 (kablolu ağ keşfi/MITM)
8 - Raporlar            → ~/wifi-test/rapor
9 - Scriptler           → ~/wifi-test/scripts
LAN-Araclari/
  0 - Raporlar          · 1 - Zenmap (nmap GUI)    · 2 - Wireshark
  3 - Angry IP Scanner  · 4 - Ettercap (GUI)       · 5 - Bettercap Web UI
  6 - ntopng (web)      · 7 - mitmproxy (web)      · 8 - Lynis  · 9 - LAN Raporu
```
### 3.2 Komut karşılıkları
| Amaç | Komut |
|---|---|
| Ağdaki tüm cihazlar | `sudo arp-scan --localnet` · `sudo netdiscover -r 192.168.1.0/24` · `sudo nmap -sn 192.168.1.0/24` |
| Modem portları | `sudo nmap -Pn -T4 -sV -p 22,23,53,80,443,445,7547,8000,8080,8443,9100 192.168.1.1` |
| Modem parmak izi | `whatweb http://192.168.1.1` · `curl -sI http://192.168.1.1` |
| Modem web zafiyet | `nikto -h http://192.168.1.1` |
| Modem TLS | `~/testssl.sh/testssl.sh 192.168.1.1` |
| TV/telefon/tablet | `sudo nmap -Pn -T4 -p 22,80,443,554,445,3389,8080,9100 192.168.1.115 192.168.1.128 192.168.1.159` |
| SMB paylaşımları | `smbclient -L //192.168.1.1` · `enum4linux -a 192.168.1.1` |
| Trafik izleme | `sudo tshark -i enp2s0 -a duration:30 -w ~/wifi-test/captures/lan.pcapng` |
| Canlı trafik paneli | ntopng kısayolu → `http://127.0.0.1:3000` |
| MITM lab | bettercap: `set arp.spoof.targets 192.168.1.128; arp.spoof on; net.sniff on` |
| HTTPS proxy | mitmproxy kısayolu (`mitmweb` → 127.0.0.1:8081) |
| Sistem sertleştirme | `sudo lynis audit system` · `sudo chkrootkit` · `sudo rkhunter --check` |
| Parola denemesi (kendi cihazın) | `hydra -l admin -P /opt/wordlists/turkce.txt 192.168.1.1 http-get /` |
| Wi-Fi komşu ağlar (2.4G) | **VR300 WDS Scan** (aşağıda) |
| IDS | `sudo suricata -i enp2s0 -c /etc/suricata/suricata.yaml` |

### 3.3 VR300 ile Wi-Fi tarama (bedava)
1. VR300'ü PC'ye LAN kablosuyla bağla; PC'ye geçici statik IP `192.168.1.50`
2. `http://192.168.1.1` (VR300) → Advanced → Network → LAN Settings → IP `192.168.1.2`, DHCP **Disable** → Save
3. `http://192.168.1.2` → **Advanced → Wireless → Wireless Settings** → **WDS Bridging** işaretle → **Scan**
4. Liste: SSID · BSSID · kanal · sinyal (dBm) · şifreleme → not al
5. İşin bitince WDS işaretini kaldır → Save (WDS kurma)

### 3.4 Ana modem (Zyxel EX3501-T0) sınırları
- Bağlı cihaz listesi: Ağ Ayarları → Ev Ağı → İstemci Listesi
- WPS durumu: Ağ Ayarları → Kablosuz → WPS (WPS'yi **kapat**) · TR-069 portu 7547 → kapalı olmalı
- Komşu ağ taraması YOK · USB portu sadece dosya paylaşımı + 3G/4G dongle
- İleri (şimdi değil): `ASTRAL9900/zyxel-ex3501-openwrt` — UART lehim gerektirir, riskli

---

## 4. ADAPTÖRLÜ — adaptör gelince (sXs Twin MT7612U)
### 4.1 Sipariş/doğrulama
- Ürün: **sXs WiFi Pentest Twin** — MediaTek **MT7612U**, 1.600 TL, 2 sabit 5 dBi anten, 14 dBm (2.4G)/12 dBm (5G), 2 yıl garanti, 15 gün iade (kullanım sonrası iade yok → kutu açılışını videoya al)
- USB ID: **0e8d:7612** · muadil: AR9271 `0cf3:9271` · RTL8812AU `0bda:8812`
- Kernel 6.8'de `mt76x2u` gömülü → **sürücü derleme yok**

### 4.2 6 adımlık akış (scriptler)
```bash
bash ~/wifi-test/scripts/02-adapter.sh        # çip tanı → monitor → injection testi
bash ~/wifi-test/scripts/03-scan.sh wlan0mon  # ağ tarama (60 sn, csv)
bash ~/wifi-test/scripts/04-capture.sh <BSSID> <kanal> wlan0mon   # handshake yakala
bash ~/wifi-test/scripts/05-convert.sh ~/wifi-test/captures/hs-*.cap
bash ~/wifi-test/scripts/06-crack.sh ~/wifi-test/hs/<ad>.hc22000 /opt/wordlists/rockyou.txt
bash ~/wifi-test/scripts/07-cleanup.sh        # managed'a dön
```
**Kontrol noktaları:** `lsusb` 0e8d:7612 → `aireplay-ng --test` "Injection is working!" → `WPA handshake: <BSSID>` → `✓ Oluştu: *.hc22000` → `Recovered: <şifre>`

### 4.3 Alternatif arayüzler (aynı motor)
| Araç | Ne zaman | Kısayol |
|---|---|---|
| **Bettercap Web UI** | Tarayıcıdan: wifi.recon → deauth → handshake otomatik kaydı | `1 - Bettercap Web UI` |
| **Airgeddon** | WPS (Pixie/PIN), PMKID, evil twin, menülü (Türkçe) | `2 - Airgeddon` |
| **Wifite2** | Hiç seçmeden otomatik dene | `3 - Wifite2` |
| **WiFi Lab** | Adım adım kendi scriptlerimiz | `0 - WiFi Lab` |

### 4.4 Kırma süreleri (RX 550 · 24.146 H/s)
| Liste | Süre |
|---|---|
| rockyou (14,3M) | ~10 dk |
| Türkçe (303K) | ~13 sn |
| 8 haneli sayı (100M) | ~1,15 saat |
| rockyou + best64 kural | ~30 dk |
Komut: `RUSTICL_ENABLE=radeonsi hashcat -m 22000 -d 1 -w 3 --hwmon-temp-abort=90 -a 0 <dosya.hc22000> <liste>`

### 4.5 Bilinen sınırlar (net)
| Konu | Durum |
|---|---|
| WPS (IRMAK1861) | ❌ M1'de kesiyor → Pixie çalışmaz |
| 2.4 GHz vs 5 GHz TX | 14 dBm → menzil kısa; modeme yakın çalış |
| VMware/VirtualBox | Monitor mod sorunlu → host'ta çalış |
| WPA3 / PMF | Deauth çalışmaz |
| Uzun rastgele şifre | Kelime listesinde yoksa çıkmaz |

---

## 5. Raporlama ve bakım
- Rapor klasörü: `~/wifi-test/rapor/` (bugun-adaptorsuz.md, bakim.md, lynis-*.txt, lan-rapor-*.txt)
- Log: `~/wifi-test/logs/`
- Bakım: `~/wifi-test/rapor/bakim.md` (haftalık/aylık/3 aylık/6 aylık)

## 6. Notlar / yasal
- Test edilen ağ: kendi modem (192.168.1.1) ve kendi VR300 lab hedefi. Başka ağ = TCK 243/244.
- Ana modeme deauth atma; VR300'ü lab hedefi yap (kısa şifre: `deneme1234`).
