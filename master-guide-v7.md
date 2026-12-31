# 00 - BAŞLA BURADAN (v7) — Klasör Rehberi

**Ana klasör (herkese açık, düzenlenebilir):**
https://drive.google.com/drive/folders/197_TRheSHAbcqx10B61CbyATUF-BchuM

## İki ANA BELGE (önce bunlar)
| Belge | Nerede | Ne için |
|---|---|---|
| **ANA BELGE — PC** | 10 - PC | Adaptörsüz + adaptörlü, tüm PC işleri (araçlar, komutlar, linkler, kırma) |
| **ANA BELGE — ANDROID (root)** | 20 - Android Rootlu | Pad 6: StrykerOSS, KernelSU, Termux, kernel durumu, ne yapılabilir |
| **00 - BASİT ANLATIM** | Kök | Terimsiz 3 adım (DİNLE → YAKALA → DENE) |

## Klasör yapısı
```
10 - PC
   ├─ 11 - Kurulum ve Araçlar
   ├─ 12 - Keşif, Ağ, Router
   ├─ 13 - Kırma (RX 550 · hashcat)
   ├─ 14 - Lab, VM, Yedekleme
   └─ (ANA BELGE — PC burada)
20 - Android Rootlu
   ├─ 21 - Root ve KernelSU
   ├─ 22 - NetHunter ve WiFi Injection
   ├─ 23 - Termux, Keşif, Uygulamalar
   ├─ 24 - Kernel ve Derleme
   └─ (ANA BELGE — ANDROID burada)
30 - Ortak
   ├─ 31 - Raporlar
   ├─ 32 - Kelime Listeleri   ⚠️ boş — doldurulacak
   ├─ 33 - Doğrulanmış Linkler
   ├─ 34 - Yedek (v1 … v19 ZIP)
   └─ 35 - Sertleştirme
```

## PC hızlı kurulum (tek komut)
```bash
curl -fsSL -o ~/install-wifi-lab.sh https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/install-wifi-lab.sh && bash ~/install-wifi-lab.sh
curl -fsSL -o ~/hazir-kur.sh  https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/install-bettercap-ui.sh && bash ~/hazir-kur.sh
curl -fsSL -o ~/lan-kur.sh    https://raw.githubusercontent.com/BlackDamage-Plugin/revanced-patches/arena/7ea64e4f-revanced-patches/install-lan-toolkit.sh && bash ~/lan-kur.sh
```
Masaüstü sonuç: `~/Desktop/WiFi-Araclari/` (WiFi Lab, Bettercap Web UI, Airgeddon, Wifite2, LAN-Araclari/…)

## Android hızlı durum
- **KernelSU 3.2.0** root ✅ · **StrykerOSS 6.5.1** ✅ (chroot çalışıyor)
- Dahili çip **WCN6855** → monitor YOK · stok kernelde **harici Wi-Fi sürücüsü YOK**
- **Kırma işi PC'de** · Pad 6: saha taraması + ağ keşfi + chroot araçları

## Kritik gerçekler (değişmedi)
1. Wi-Fi monitor + handshake + deauth = **USB adaptör** (sXs Twin MT7612U, 1.600 TL) + PC
2. Adaptörsüz yapılabilenler: kablolu ağ keşfi (nmap/zenmap/arp-scan), modem analizi (nikto/whatweb), trafik (wireshark/ntopng), sertleştirme (lynis), Wi-Fi ağ listesi (VR300 WDS Scan / Stryker / telefon)
3. IRMAK1861 modemde WPS **M1'de kesiliyor** → Pixie çalışmaz
4. VR300 = bedava **lab hedefi** (kısa şifre koy) — adaptörün yerine geçmez
5. Yalnızca kendi ağın / yazılı izinli ağlar (TCK 243/244)

## Yedek
`34 - Yedek → WiFi-Guvenlik-Yedek-2026-12-31-v19.zip` (tüm belgeler + kurulum scriptleri)

## Bu sürümde eklenenler (v7)
- ANA BELGE — PC · ANA BELGE — ANDROID
- Adaptörsüz tam paket (40+ araç) + `install-lan-toolkit.sh`
- Hazır uygulamalar karşılaştırması + `install-bettercap-ui.sh` (Bettercap Web UI, Airgeddon, Wifite2)
- WiFi Lab GUI (`wifi-lab-gui.sh`) + `install-wifi-gui.sh`
- VR300 değerlendirmesi · modem/router ile Wi-Fi tarama rehberi
