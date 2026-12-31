# Adaptörsüz Tam Paket — PC'de yapılabilecek HER ŞEY (Aralık 2026)

> Amaç: USB Wi-Fi adaptörü almadan önce, kablolu ağ üzerinde yapılabilecek tüm keşif/analiz/güvenlik testlerinin
> araçlarını kurmak. Kurulum tek komut: `install-lan-toolkit.sh` → masaüstüne **WiFi-Araclari** klasörüne kısayollar.

## 0. Ne yapılabilir, ne yapılamaz (net sınır)
| Yapılabilir (adaptörsüz) | Yapılamaz (adaptör şart) |
|---|---|
| Ağdaki tüm cihazlar (IP, MAC, üretici) | Wi-Fi monitor mod (ham 802.11 paketi) |
| Cihazların portları/servisleri (nmap, zenmap) | Handshake (.cap) yakalama |
| Modem/web arayüzü analizi (nikto, whatweb) | Deauth, Pixie Dust, WPS PIN |
| SMB/paylaşım taraması (enum4linux, smbclient) | Wi-Fi şifre kırma (hashcat için dosya yok) |
| Trafik dinleme/analiz (wireshark, tshark, tcpdump) | Monitor ile kanal tarama |
| MITM/ARP testi (bettercap, ettercap, mitmproxy) | Sahte AP (hostapd ile evil twin) |
| DNS/WHOIS/alt alan adı keşfi (dnsrecon, whois) | |
| Web zafiyet taraması (nikto, whatweb, sqlmap, wapiti) | |
| Parola denemesi (hydra, john) | |
| Sertleştirme kontrolü (lynis, chkrootkit, rkhunter) | |
| Trafik akışı paneli (ntopng, iftop, nload) | |
| IDS/IPS kurulumu (suricata, snort) | |
| Wi-Fi ağ listesi (VR300 WDS Scan / Pad 6 / telefon) | |

**Modemin USB portu:** dosya paylaşımı + belirli 3G/4G dongle dışında işe yaramaz; USB Wi-Fi adaptörü takıp monitor mod alınamaz (firmware izin vermez).

---

## 1. ARAÇ LİSTESİ (Ubuntu 24.04'te apt'te olanlar)

### A) Keşif / envanter (adaptörsüzün kalbi)
| Araç | Paket | Ne yapar |
|---|---|---|
| **Nmap 7.94** | `nmap` | Port/servis/OS taraması, NSE scriptleri |
| **Zenmap** | `zenmap` | Nmap'in **grafik arayüzü** (harita + tarama geçmişi) — 24.04'te ayrı paket |
| **arp-scan** | `arp-scan` | Layer-2 ARP taraması (ping'i kapatan cihazları da bulur) |
| **netdiscover** | `netdiscover` | Pasif/aktif ARP keşfi, üretici adı |
| **masscan** | `masscan` | Çok hızlı port tarayıcı (LAN'da dikkatli: `--rate 1000`) |
| **zmap** | `zmap` | Tek paketlik hızlı tarama (genelde internet ölçeği) |
| **nbtscan** | `nbtscan` | NetBIOS isim taraması (Windows makineler) |
| **Angry IP Scanner** | `.deb` (GitHub) | **GUI** IP tarayıcı, çapraz platform |
| **mtr** | `mtr-tiny` | traceroute + ping birleşik |
| **whois / dnsutils** | `whois dnsutils` | Alan adı / DNS sorguları |

### B) Ağ paylaşımı / SMB
| Araç | Paket | Ne yapar |
|---|---|---|
| **smbclient** | `smbclient` | Paylaşımları listeleme/bağlanma |
| **enum4linux** | `enum4linux` | SMB/Samba kullanıcı, paylaşım, grup sayımı |
| **smbmap** | `smbmap` | Paylaşım izinleri görme |

### C) Web / modem arayüzü analizi
| Araç | Paket | Ne yapar |
|---|---|---|
| **Nikto** | `nikto` | 6.700+ tehlikeli dosya/servis yapılandırma kontrolü |
| **WhatWeb** | `whatweb` | CMS/framework/sunucu parmak izi |
| **sqlmap** | `sqlmap` | SQL injection testi (lab) |
| **wapiti** | `wapiti` | Web zafiyet tarayıcı |
| **dirb / gobuster / ffuf** | `dirb gobuster ffuf` | Dizin/dosya brute force |
| **wafw00f** | pip | WAF tespiti |
| **testssl.sh** | git | TLS/SSL yapılandırma denetimi (modem HTTPS'i için) |
| **Gobuster** | `gobuster` | Alt alan adı/dizin |

### D) Trafik / paket analizi
| Araç | Paket | Ne yapar |
|---|---|---|
| **Wireshark** | `wireshark` | **GUI** paket analizi (kurulu) |
| **tshark** | `tshark` | CLI paket analizi (kurulu) |
| **tcpdump** | `tcpdump` | Hafif yakalama |
| **ngrep** | `ngrep` | Paket içinde regex arama |
| **iftop / nload** | `iftop nload` | Anlık bant genişliği |
| **ntopng** | `ntopng` | **Web paneli**: kim konuşuyor, hangi protokol, ne kadar |
| **Sniffnet** | GitHub (Rust) | Modern GUI trafik izleyici (opsiyonel) |

### E) MITM / ağ saldırı testi (kendi ağında, lab)
| Araç | Paket | Ne yapar |
|---|---|---|
| **Bettercap** | `bettercap` | Arp/DNS spoof, sniff, **web UI** (kurulu) |
| **Ettercap** | `ettercap-graphical` | **GUI** ARP zehirleme/analiz |
| **mitmproxy** | `mitmproxy` | HTTPS araya girme proxy'si + web arayüzü |
| **proxychains4** | `proxychains4` | Trafiği proxy üzerinden geçirme |
| **arpspoof** | `dsniff` | Klasik ARP spoof (eğitim) |

### F) Parola / kimlik denemesi (kendi cihazında)
| Araç | Paket | Ne yapar |
|---|---|---|
| **Hydra** | `hydra` | SSH/FTP/SMB/RDP/MySQL/Web parola denemesi |
| **John the Ripper** | `john` | Hash kırma (CPU) |
| **hashcat** | `hashcat` | GPU kırma (RX 550, 24.146 H/s) — kurulu |
| **Medusa** | `medusa` | Alternatif paralel parola denemesi |

### G) Sertleştirme / savunma (kendi makinende)
| Araç | Paket | Ne yapar |
|---|---|---|
| **Lynis** | `lynis` | Sistem güvenlik denetimi + skor |
| **chkrootkit / rkhunter** | `chkrootkit rkhunter` | Rootkit kontrolü |
| **ufw** | `ufw` | Firewall durumu |
| **OpenSnitch** | pip/apt dışı | Uygulama bazlı çıkış firewall'ı (opsiyonel) |
| **Suricata** | `suricata` | IDS/IPS motoru (kendi ağında trafik uyarısı) |
| **Snort** | `snort` | Klasik IDS |

### H) Kelime listeleri / ekstra
| Araç | Paket | Ne |
|---|---|---|
| **seclists** | `seclists` | Kapsamlı kelime listesi koleksiyonu (~1 GB, opsiyonel) |
| rockyou / turkce | (kurulu) | `/opt/wordlists/` |
| **theHarvester** | pip | E-posta/alt alan adı toplama (kendi domainin) |
| **gh** | `gh` | GitHub CLI (proje/araç takibi) |

---

## 2. KURULUM — tek komut
```bash
curl -fsSL -o ~/lan-kur.sh https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/install-lan-toolkit.sh && bash ~/lan-kur.sh
```
Script:
1. apt paketlerini kurar (yukarıdaki A–H; olmayan/opsiyonel olanlar atlanır, hata dururmaz)
2. Angry IP Scanner `.deb`'ini indirir (GitHub release)
3. pip ile wafw00f + theHarvester (varsa) kurar
4. Masaüstünde **WiFi-Araclari/LAN-Araclari/** klasörü açar ve GUI kısayolları koyar:
   - `Zenmap` · `Wireshark` · `Angry IP Scanner` · `Ettercap` · `Bettercap Web UI`
   - `ntopng` (web paneli, tarayıcıda) · `mitmproxy` (web)
5. Sonda **tablo** basar: kuruldu | atlandı · yollar.

---

## 3. BUGÜN yapılacak 6 iş (adaptörsüz, hepsi kablolu ağda)
| # | İş | Araç |
|---|---|---|
| 1 | Ağdaki tüm cihazlar + MAC üretici | `arp-scan -l` / Zenmap "Ping scan" |
| 2 | Modem portları + servisler (192.168.1.1) | `nmap -Pn -T4 -sV -p 22,23,53,80,443,445,7547,8000,8080,8443 192.168.1.1` |
| 3 | Modem web arayüzü parmak izi + zafiyet | `whatweb http://192.168.1.1` · `nikto -h http://192.168.1.1` |
| 4 | TV/telefon/tablet açık portları | `nmap -Pn -T4 -p 22,80,443,554,445,3389,8080,9100 192.168.1.115 192.168.1.128 192.168.1.159` |
| 5 | Ağ trafiğini izle (30 sn) | `sudo tshark -i enp2s0 -a duration:30 -w ~/wifi-test/captures/lan.pcapng` → Wireshark'ta aç |
| 6 | Sistem sertleştirme skoru | `sudo lynis audit system` |

Uzun rapor: `~/wifi-test/rapor/` altına yazılır.

---

## 4. Wi-Fi tarafı (adaptörsüz, kalıcı yollar)
| Yol | Ne verir | Nerede |
|---|---|---|
| **VR300 WDS Scan** | 2.4 GHz komşu ağlar: SSID, BSSID, kanal, sinyal, şifreleme | `http://192.168.1.2` → Advanced → Wireless → WDS Bridging → Scan |
| **StrykerOSS** | 2.4+5 GHz, BSSID, kanal, sinyal %, WPS | Pad 6 |
| **WiFi Analyzer / WifiMan** | Kanal grafiği, sinyal trendi | Telefon (POCO X6 Pro) |
| **Ana modem (EX3501)** | Bağlı cihaz listesi, kanal, WPS durumu | `http://192.168.1.1` |

Bunlar **envanter** verir; **monitor/handshake/deauth** hâlâ USB adaptör ister (sXs Twin MT7612U, 1.600 TL).

---

## 5. Ne zaman hangisi
| Soru | Araç |
|---|---|
| "Ağda kim var?" | arp-scan, netdiscover, Zenmap |
| "Bu cihazda ne açık?" | nmap -sV, Zenmap |
| "Modem arayüzü zafiyetli mi?" | whatweb, nikto, testssl.sh |
| "Trafikte ne geçiyor?" | Wireshark, tshark, ntopng |
| "Paylaşım var mı?" | smbclient, enum4linux |
| "Ağımda şüpheli cihaz var mı?" | arp-scan + netdiscover pasif + Suricata |
| "Kendi makinem sertleşmiş mi?" | lynis, chkrootkit, rkhunter, ufw |
| "Parolam zayıf mı?" (kendi cihazım) | hydra |
| "Wi-Fi komşu ağlar?" | VR300 WDS Scan, Pad 6, telefon |

---

## 6. Kaynaklar (bu turda doğrulandı)
- Ubuntu 24.04 paket adları: nmap 7.94SVN, zenmap ayrı paket (Universe), arp-scan, nikto, dnsrecon, whatweb, netdiscover (fosslinux, linuxcapable)
- Angry IP Scanner `.deb`: github.com/angryip/ipscan/releases (apt'te yok)
- Zenmap GUI 24.04: ayrı paket veya .deb (archive.ubuntu.com pool)
- Wireshark/tshark, bettercap (kurulu), ettercap-graphical, mitmproxy, ntopng, suricata/snort, lynis
- VR300 WDS Scan: tp-link.com/support/faq/2048 (Scan → SSID listesi)
- EX3501-T0: USB portu yalnız dosya paylaşımı + 3G/4G dongle (Zyxel datasheet)
