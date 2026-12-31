# Adaptörsüz Wi-Fi Tarama — modem / router ile ne yapılır

## Kısa cevap
| Cihaz | Wi-Fi taraması yapabilir mi? | Nasıl |
|---|---|---|
| **TP-Link Archer VR300** (boştaki router) | ✅ **EVET** | WDS Bridging → **Scan** → komşu ağlar (SSID, kanal, sinyal, şifreleme) |
| **Zyxel EX3501-T0** (ana modem) | ❌ hayır | Arayüzde "survey/scan" yok. Sadece **bağlı cihazları** ve kanalı gösterir |
| **Modemin USB portu** | ❌ hayır | Sadece dosya paylaşımı + belirli 3G/4G dongle. Monitor mod yok, `airodump` çalışmaz |
| **Pad 6 (StrykerOSS)** | ✅ evet | Küçük Wi-Fi taraması (11 ağ, BSSID/kanal/sinyal/WPS) |
| **Telefon (POCO X6 Pro)** | ✅ evet | WiFi Analyzer / WifiMan uygulaması |
| **PC** | ❌ Wi-Fi yok | Sadece **kablolu** ağ taraması (nmap) |

**Monitor mod + handshake + deauth = hâlâ adaptör ister.** Ama "ağları görmek/listelemek" adaptörsüz mümkün.

---

## 1. VR300 ile Wi-Fi tarama (bugün, bedava)

Hazırlık: VR300'ü PC'ye **LAN kablosuyla** bağla (WAN'a değil).
> ⚠️ VR300'ün fabrika IP'si de `192.168.1.1`. Ana modem de `192.168.1.1`. Çakışmasın diye VR300'ün IP'sini değiştir:
> Bilgisayara **statik IP 192.168.1.50** ver → tarayıcıda `192.168.1.1` (VR300) → `Advanced > Network > LAN Settings` →
> IP `192.168.1.2`, DHCP: **Disable** → Save → artık VR300'e `192.168.1.2`'den gir.
> (Ya da ana modemi kapat, sadece VR300 açıkken çalış.)

Tarama adımları:
1. Tarayıcı → `http://192.168.1.2` (veya `tplinkmodem.net`)
2. **Advanced → Wireless → Wireless Settings** (2.4 GHz seçili olsun)
3. **"WDS Bridging"** kutusunu işaretle → **Scan** butonu çıkar
4. **Scan**'e bas → liste gelir: **SSID | BSSID (MAC) | kanal | sinyal (dBm) | şifreleme**
5. Listeyi gör → (WDS'yi gerçekten kurmak istemiyorsan) işareti geri kaldır → Save

**Not:** VR300'de WDS 2.4 GHz'de çalışır (5 GHz'de olmayabilir). 5 GHz ağları için Pad 6 veya telefon kullan.
**Sınır:** Bu tarama **pasif değil**, modem kendi radyosuyla etrafı dinler. İstemci (client) listesi vermez, handshake yakalamaz, monitor mod yok.

---

## 2. Ana modem (Zyxel EX3501) ile ne yapılır
Giriş: `http://192.168.1.1` · kullanıcı `admin` · şifre **modem arkasındaki etikette**
| Yapılabilir | Yol |
|---|---|
| Bağlı cihazları gör (Wi-Fi + kablolu) | Ana sayfa / Ağ Ayarları > Ev Ağı > İstemci Listesi |
| Kanal ve bant bilgisi | Ağ Ayarları > Kablosuz |
| WPS açık mı | Ağ Ayarları > Kablosuz > WPS |
| Yapılamaz | Komşu ağ taraması (survey yok) |

**Modemin USB portu:** sadece "Dosya Paylaşımı" + sınırlı 3G/4G dongle. **USB Wi-Fi adaptörü takıp monitor mod alamazsın** — firmware izin vermez.
**İleri seviye (şimdi değil):** EX3501'e OpenWrt port eden bir proje var (`ASTRAL9900/zyxel-ex3501-openwrt`, Linux 6.18, Airoha EN7523, Wi-Fi 6 MT7916 çalışıyor) ama **UART lehim + risk** gerektiriyor. Ana modemi bozma riski yüksek → sonraya.

---

## 3. Pad 6 ile tarama (adaptörsüz, şu an hazır)
StrykerOSS → Wi-Fi taraması:
- Ağ listesi: SSID, BSSID, kanal, bant, sinyal %, LOCK/WPS/5GHz etiketi, router modeli
- Zaten yaptın: 11 ağ, IRMAK1861 WPS'li (M1'de kesiyor → Pixie çalışmaz)

Bu listeyi birleştir: **VR300 (2.4 GHz + sinyal dBm) + Pad 6 (2.4/5 GHz + WPS)** → adaptör gelince hedef seçmek için hazır envanter.

---

## 4. Telefonla tarama
POCO X6 Pro → Play Store → **WiFi Analyzer (VREM)** veya **WifiMan (Ubiquiti)**:
- SSID, BSSID, kanal, sinyal, 2.4/5 GHz, kanal yoğunluğu grafiği
- Ücretsiz, reklamlı; reklamsız: WifiMan

---

## 5. Ne tarama, ne değil
| İş | Adaptörsüz | Adaptör gerekir |
|---|---|---|
| Ağ listesi (SSID, kanal, sinyal) | ✅ VR300 / Pad 6 / telefon | — |
| BSSID + WPS durumu | ✅ Pad 6 | — |
| Bağlı cihaz listesi (ağ içi) | ✅ nmap / modem arayüzü | — |
| **Monitor mod (ham paket)** | ❌ | ✅ |
| **Handshake yakalama (.cap)** | ❌ | ✅ |
| **Deauth / Pixie Dust** | ❌ | ✅ |

---

## 6. Özet
```
Bugün:  VR300 → WDS Scan → komşu ağ listesi (SSID+kanal+sinyal+şifreleme)
        Pad 6  → 2.4/5 GHz + WPS bilgisi
        Telefon→ WiFi Analyzer grafiği
        Bunları birleştir → "ağ envanteri" hazır

Hâlâ gerekli: monitor + handshake için USB adaptör (sXs Twin, MT7612U, 1.600 TL)
```
