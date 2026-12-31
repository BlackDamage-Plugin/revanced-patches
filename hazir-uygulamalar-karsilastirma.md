# Hazır Uygulamalar — sıfırdan yazmak yerine kullan (araştırma)

**Kısa sonuç:** En kapsamlı ve gerçek GUI'li hazır araç **Bettercap Web Arayüzü** (browser'da açılır, tıkla-çalışır).
Zaten PC'nde kurulu. İkinci sırada **Airgeddon** (menülü, WPS+PMKID+handshake+evil twin, hepsi bir arada).

---

## 1. Karşılaştırma (doğrulanmış, Aralık 2026)

| Araç | Arayüz | Ne kapsar | Durum | PC'nde var? |
|---|---|---|---|---|
| **Bettercap** (web UI) | **Tarayıcı GUI** (`http://127.0.0.1:8081`) | Wi-Fi tarama, deauth, handshake/PMKID yakalama + kablolu ağ keşfi, MITM | Aktif (18,9K★, son push 2025-12) | ✅ **kurulu** |
| **Airgeddon** | Terminal menüsü (numara ile seç) | WPS (Pixie/PIN), WPA handshake, PMKID, evil twin, 5 GHz, offline kırma | Aktif (7,8K★, 2026-06) | ❌ eklenebilir |
| **Wifite2** | Terminal, otomatik ("hepsini dene") | WEP/WPS/WPA yakalama + otomatik kırma | Bakımda | ❌ |
| **Fern WiFi Cracker** | Qt GUI | WEP/WPA/WPS | Eski, bakım zayıf | ❌ |
| **Sparrow-WiFi** | Masaüstü GUI | 2.4/5 GHz spektrum + analiz (sadece görüntüleme) | Kali'de var | ❌ |
| **Kismet** | Web GUI | Pasif dinleme, IDS | Aktif | ❌ |
| **Wifiphisher / Fluxion / Wifipumpkin3** | Terminal | Sahte AP / phishing | Aktif | ❌ |
| **Wireshark** | GUI | .cap inceleme | Aktif | ✅ kurulu |

**Kritik gerçek:** bu araçların hepsi **motoru paylaşır** (aircrack-ng, hcxdumptool, hostapd, mdk4, hashcat).
Fark sadece **arayüz ve otomasyon**. Yani "daha kapsamlı" araç = daha çok buton, daha az komut.

---

## 2. Bettercap Web Arayüzü — neden birinci
- **Gerçek GUI:** `sudo bettercap -iface wlan0 --ui` → Chrome/Firefox'ta `http://127.0.0.1:8081` açılır.
- **WiFi sekmesi:** ağ listesi tablosu, her ağın yanında **Deauth / Handshake** butonu.
- Handshake'i kendi kaydeder (`wifi.handshakes.file`), sonra `hcxpcapngtool` + `hashcat`.
- Wi-Fi dışında: kablolu ağ keşfi, ARP/DNS, MITM → **adaptörsüz de çalışır** (bugünkü 192.168.1.0/24 için).
- Kurulum: zaten kurulu; sadece `caplets.update` + `ui.update` indirmesi gerek (bir kez, internet ister).
- Sınır: WPS (Pixie/PIN) yok → WPS için airgeddon/wifite.

## 3. Airgeddon — neden ikinci
- **Tek menüde her şey:** monitor mode, WPS (Pixie Dust, PIN), WPA handshake, PMKID, evil twin, Enterprise, offline kırma.
- Kurulum: `git clone https://github.com/v1s1t0r1sh3r3/airgeddon.git` → `sudo bash airgeddon.sh`.
- Dil desteği: Türkçe dahil. Menü numaralı: `6` = WPS, `5` = handshake, vs.
- Eksik: GUI yok (terminalde menü); adaptör şart.
- Hedef: adaptör gelince **WPS/PMKID/evil twin** denemeleri burada.

## 4. Wifite2 — "benim hiç seçmem gerekmesin" modu
- `sudo wifite` → tüm ağları bulur, sırayla dener (WPS → handshake → PMKID → kırma). Otomatik.
- Yavaş ama düşünmeye gerek yok. Adaptör gelince ilk denenecek: `sudo wifite --kill --no-wep`.
- Kurulum: `git clone https://github.com/derv82/wifite2.git` → `sudo python3 Wifite.py`.

## 5. Wireshark / Sparrow / Kismet — izleme & kanıt
- **Wireshark:** `.cap` açıp "el sıkışma var mı" kontrol (kurulu).
- **Sparrow-WiFi:** ağ yoğunluğu, grafik (GUI). `sudo apt install sparrow-wifi`.
- **Kismet:** pasif dinleme + cihaz tespiti, web GUI (`http://127.0.0.1:2501`).

## 6. Ne zaman hangisi?
| İhtiyaç | Araç |
|---|---|
| Tıkla-çalıştır, tarayıcıdan yönet | **Bettercap Web UI** |
| WPS (Pixie/PIN) denemesi | **Airgeddon** (veya wifite/reaviter) |
| "Ben karışmadan dene" | **Wifite2** |
| PMKID (deauth'suz) | Airgeddon #7 / Bettercap `wifi.assoc` |
| Evil twin / phishing (lab) | Wifiphisher / Fluxion / Airgeddon |
| .cap inceleme | **Wireshark** |
| Ağ tarama/spektrum | Sparrow-WiFi / Kismet |
| Kırma (dosya elde) | **hashcat** (RX 550, 24.146 H/s) |

## 7. Hangisi KRİTİK değil (zaman kaydı)
- Fern WiFi Cracker: eski, Qt bağımlılık çilesi, bakım zayıf → atla.
- Wifiphisher/Fluxion: phishing sosyal mühendislik — senin senaryoda (kendi ağın) gerek yok, sadece lab eğitimi.
- Hak5 WiFi Pineapple: donanım, 3.000 TL+ → gerek yok.
- Kali VM: Sanal makinede USB adaptörü "geçirsen" bile monitor mod sorunlu (daha önce yazdık: VMware tanımadı, VirtualBox tanıdı) → **host'ta kal**.

## 8. Kurulum (tek dosya)
`install-bettercap-ui.sh` çalıştır → 
1. bettercap caplets/ui indirir (`caplets.update; ui.update`)
2. masaüstüne **"Bettercap Web UI"** ikonu koyar
3. masaüstüne **"Airgeddon"** ikonu koyar (git clone ile indirir)
Sonra ikona çift tıkla → tarayıcı açılır / menü açılır.

## 9. Kaynaklar
| Konu | Link |
|---|---|
| Bettercap deauth rehberi | bettercap.org/how-to/wifi/deauthenticate-wifi-clients/ |
| Bettercap handshake | bettercap.org/how-to/wifi/capture-wpa-handshake/ |
| Bettercap WPS/PMKID | bettercap.org/how-to/wifi/hack-a-wifi-router/ |
| Airgeddon | github.com/v1s1t0r1sh3r3/airgeddon |
| Wifite2 | github.com/derv82/wifite2 |
| Sparrow-WiFi | kali.org/tools/sparrow-wifi/ |
| HackTricks araç haritası | hacktricks.wiki/…/pentesting-wifi/wifi-tools-reference.html |
