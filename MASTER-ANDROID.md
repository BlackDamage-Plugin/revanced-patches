# ANA BELGE — ANDROID (Xiaomi Pad 6 · root · KernelSU 3.2.0)

**Cihaz:** pipa · Android 13 (SDK 33) · MIUI V14.0.10.0.TMZCNXM · sm8250 SD870 · RAM 7.4G · /data 226G **%90 dolu**
**Kernel:** 4.19.325-20261211-95509e4e-perf+ (GKI değil) · **Bootloader AÇIK** · root: **KernelSU 3.2.0 (13375)**, `su` = `/system/bin/su`
**Wi-Fi çipi:** WCN6855 (qcacld-3.0) — dahili monitor **engelli**, `CONFIG_DEBUG_FS=n`, **harici USB Wi-Fi sürücüsü yok**
**Kurulu ana araç:** **StrykerOSS 6.5.1** (chroot Debian trixie arm64, `/data/local/stryker/release`), Termux + Termux:X11

---

## 1. Kurulum linkleri / uygulamalar
| Uygulama | Ne | Kaynak | Durum |
|---|---|---|---|
| **StrykerOSS 6.5.1** | WiFi + ağ araç kutusu (chroot motorlu) | github.com/zalexdev/strykerapp (GPLv3, ★2612) | ✅ kurulu |
| **KernelSU 3.2.0** | root yöneticisi | kernelsu.org / github.com/tiann/KernelSU | ✅ |
| **Termux** (F-Droid) | terminal + paketler | f-droid.org/packages/com.termux | ✅ |
| **Termux:X11** | grafik (XFCE) | github.com/termux/termux-x11 | ✅ |
| **tsu** | Termux'ta root | `pkg install tsu` | önerilir |
| **NetHunter (rootlu tam)** | Kali araç seti | kali.org/nethunter | ⚠️ cihaz kernel derlemesi ister |
| **StrykerOSS ROOTLESS (QEMU)** | adaptörsüz VM motoru | Stryker → Ayarlar → Engine | ⚠️ 8 GB disk + 4 GB RAM; /data %90 → yer açmak gerekir |
| **RouterKeygen / WPSApp** | modem WPS/QR deneme | Play Store | opsiyonel (dolandırıcı "kırıcı" uygulamalardan uzak dur) |
| **WiFi Analyzer / WifiMan** | ağ grafiği | Play Store | ✅ telefon için |

## 2. StrykerOSS — ne yapar, ne yapamaz
### 2.1 Adaptörsüz çalışanlar (şu an kullanılabilir)
| Modül | İş |
|---|---|
| **WiFi → Scan** | Ağ listesi: SSID, BSSID, kanal, bant, sinyal %, LOCK/WPS (`PIXIE ✓`), router modeli — ⚠️ uygulama `wlan0`'ı "external USB" sanıyor olabilir (chroot içinde yanıltıcı) |
| **Passphrase bruteforce** | Kelimeleri modeme **bağlanarak** dener — adaptörsüz çalışır ama ~10-30/dk → 14M ≈ 1 yıl; 10-20 adayın varsa işe yarar |
| **Pixie Dust / WPS PIN** | Denendi (IRMAK1861) → **WPS-FAIL at M1** → modem kendini koruyor, bu yolla kırılmaz |
| **Local Network** | Ağdaki cihazlar (IP/MAC/üretici) |
| **Nmap** | Port/servis tarama (Quick/Full/Intense profiller) |
| **Hydra** | SSH/FTP/SMB/RDP/MySQL/PostgreSQL/Telnet/VNC denemesi (chroot'a kurulur) |
| **Cameradar** | RTSP kamera keşfi + varsayılan şifre |
| **Exploit Hub / SearchSploit / Nuclei** | Zafiyet veritabanı / web şablonları |
| **Wordlists** | rockyou / Türkçe / sayı listeleri |
| **Handshakes (dosya)** | `/sdcard/Stryker/captured` — dosya varsa listeler, OnlineHashCrack'e yükler |
| **Hashcrack** | hashcat (CPU) — cihazda yavaş |
| **MAC Changer / GeoMac / USB Arsenal / HID / VNC / Core manager / Logs** | root işleri |

### 2.2 Adaptör gerekli olanlar
| Modül | Neden |
|---|---|
| **Handshake capture** | monitor + injection |
| **Deauthentication** | injection |
| **PMKID** | association gerektirir (injection destekli çip) |
| **WPS PIN brute / Pixie gerçek deneme** | dahili çipte monitor yok |

### 2.3 Ayarlar (⚙) — doğru değerler
| Ayar | Değer |
|---|---|
| Network interfaces | dahili için `wlan0` · adaptör gelince `wlan1` |
| Turn interface down | dahili: **açık** · harici adaptör: **kapalı** |
| Deauth with internal adapter | **kapalı** |
| Custom monitor commands | `$ifc` / `$ch` |
| Auto-enable WiFi | açık |
| Engine | CHROOT (varsayılan) · adaptör yoksa ROOTLESS (QEMU) denemesi |

## 3. Pad 6 için 3 yol — hangisi ne verir
| Yol | Ne verir | Ne gerektirir | Uygunluk |
|---|---|---|---|
| **A: StrykerOSS + USB adaptör** | Tam WiFi zinciri (monitor, handshake, deauth, Pixie) | **Kernel'de harici Wi-Fi sürücüsü** (stok kernelde YOK) | ❌ bugün değil |
| **B: StrykerOSS ROOTLESS (QEMU) + USB passthrough** | Adaptörü QEMU VM'e geçirip aynı zincir | 8 GB+ disk, 4 GB RAM, yer açma, USB passthrough | ⚠️ zor, /data %90 |
| **C: Termux + chroot + PC işbirliği** | Tarama, nmap, hydra, dosya transferi, PC'de hashcat | sadece root | ✅ **şimdi** |
| **D: NetHunter (rootlu tam)** | Kali araç seti | kernel derleme (kernel-pipa) + NetHunter port | ⏸ sonraya |

**Karar:** Handshake/kırma işini **PC** yapar (adaptör PC'de). Pad 6: saha taraması (Stryker + WPS durumu), ağ keşfi (nmap/hydra), chroot araçları, modeme bağlı cihaz kontrolü.

## 4. Termux / chroot komutları (root ile)
```bash
# root kabuğu
tsu            # veya: su -
# Stryker chroot
stryker        # uygulama içi Terminal
# veya chroot'a gir
su -c "chroot /data/local/stryker/release /bin/bash"

# ağ keşfi (root)
nmap -sn 192.168.1.0/24
nmap -sV 192.168.1.1
hydra -l admin -P /opt/wordlists/turkce.txt 192.168.1.1 http-get /

# dosya transferi (PC ↔ Pad 6)
# PC'de: python3 -m http.server 8000 --directory ~/wifi-test
# Pad 6: curl -O http://192.168.1.100:8000/captures/hs-01.cap
```
**Not:** Termux içinden `sudo` yok; `tsu` veya `su -c` kullan. Busybox: `/data/adb/ksu/bin/busybox`. KernelSU modülleri: `/data/adb/modules`.

## 5. Yer / RAM sorunu (kritik)
- `/data` %90 dolu (226G) → ROOTLESS QEMU (8 GB disk + 4 GB RAM) için **en az 20 GB boşalt**
- Hızlı temizlik: `pm trim-caches 999G` (root), büyük dosya taraması: `su -c "du -sh /data/* 2>/dev/null | sort -h | tail -20"`
- RAM 7.4G → ağır (VNC/XFCE/QEMU) işlerden kaçın; Termux'ta hafif kal

## 6. Kernel durumu (harici Wi-Fi için)
| Konu | Gerçek |
|---|---|
| Stok kernel 4.19.325 | Harici USB WiFi sürücüsü YOK (`CONFIG_QCA_CLD_WLAN=y/qca6390`) → AR9271 çalışmaz |
| `ruik3z/kernel-pipa` | 4.19.325 tabanlı, RTL8XXXU + RTL8187 açık; AR9271/MT7612U **kapalı**; hazır release yok, AOSPA tabanlı (MIUI 14 uyumu belirsiz) |
| GKI modülleri (5.10+) | Pad 6'ya uymaz (kernel 4.19) |
| NetHunter kernel (`lavender-nethunter-android17`) | WEXT+CFI_CLANG panic düzeltmeli; başka cihaz için → uyarlama gerekir |
| `avalon-firmware` | listesinde MT7612U / RTL8812AU yok |
| Kural | **Dahili WiFi'ye asla `airmon-ng`** → kernel panic. Monitor modülü firmware'i kilitlerse reboot |
| **Doğru yol** | Adaptörü **PC'de** kullan. Pad 6'da adaptör işi = kernel derleme projesi |

## 7. Tablet için günlük işler (adaptörsüz, şimdi)
1. StrykerOSS → **Local Network** → cihaz listesi
2. **Nmap** → `192.168.1.0/24` → Quick · sonra `192.168.1.1` Intense
3. **Hydra** → kendi modem/PC'nde deneme (SSH yoksa sadece HTTP)
4. **Wordlists** → rockyou + Türkçe indir → PC'ye aktar (curl ile)
5. **Logs / Handshakes** → boş olduğunu teyit et
6. **Passphrase bruteforce** → kendi ağında 10-20 aday
7. **WPS (Pixie)** → WPS'li ağlarda dene (IRMAK1861'de M1'de kesilir → bekleme)

## 8. Bilinen tuzaklar
- "WiFi şifre kırıcı" Android uygulamaları: **dolandırıcı** (reklam/abonelik). Stryker/Termux dışına çıkma.
- Stryker'da "wlan0 harici USB adaptör" mesajı: chroot içinde yanıltıcı olabilir — `lsusb` ile teyit et.
- QEMU/ROOTLESS motoru: adaptörsüz çalışır ama RAM/disk ister, yavaş (kırma süresi saatler).
- `/sdcard/Stryker/captured` handshake klasörü — yedek (34 - Yedek) klasöründe sakla.

## 9. Yasal
Sadece kendi ağın (192.168.1.1, kendi VR300'ü) ve yazılı izinli ağlar. Başkasının ağı → TCK 243/244.
