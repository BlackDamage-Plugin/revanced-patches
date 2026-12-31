# TP-Link Archer VR300 (AC1200) — WiFi adaptörü yerine kullanılır mı?

**Kısa cevap: HAYIR — adaptörün yerini geçmez.** Ama bedava ve işe yarar 5 şey var (aşağıda).

---

## 1. Elindeki cihazın gerçeği (doğrulanmış)
| Özellik | Değer |
|---|---|
| Model | TP-Link Archer **VR300** (AC1200 Wireless VDSL/ADSL Modem Router) |
| SoC | **EcoNet EN7513GT** · MIPS 34Kc · 900 MHz · 1 çekirdek |
| RAM / Flash | 128 MB / 128 MB |
| Wi-Fi 2.4 GHz | MediaTek **MT7592N** (2x2, b/g/n, 300 Mbps) |
| Wi-Fi 5 GHz | MediaTek **MT7612EN** (2x2, a/n/ac, 867 Mbps) |
| Anten | 4 × 5 dBi **sabit** omni |
| TX gücü | < 20 dBm (2.4G) · < 23 dBm (5G) ← **sXs Twin'den güçlü (14 dBm)** |
| Portlar | 3 × 100 Mbps LAN + 1 × 100 Mbps LAN/WAN + 1 × RJ11 (DSL) |
| **USB portu** | **YOK** |
| WPS | **Var** (WPS butonu) |
| Firmware | Stok TP-Link (son V2 firmware: 240913, 2024-11-05) |
| OpenWrt resmi destek | **YOK** (Table of Hardware'da listeli değil) |

Kaynak: TP-Link datasheet, WikiDevi, TechInfoDepot, OpenWrt forum.

---

## 2. Neden adaptör yerine GEÇMEZ (teknik sebepler)
1. **Router'ın radyosu PC'ye takılmaz.** Monitor mod + injection, USB Wi-Fi adaptörünün (veya kernel sürücüsünün) verdiği bir özellik. Router'ın radyosu kendi firmware'iyle kilitli çalışır; PC'den "şu router'ın 5 GHz radyosunu monitor moda al" diyemezsin.
2. **USB portu yok** → router'a USB adaptör takıp "köprü" yapma fikri de kapalı.
3. **Stok firmware'de monitor mode / injection yok.** TP-Link arayüzünde gizli bir CLI menüsünde de yok. `airodump-ng` router üstünde çalışmaz.
4. **OpenWrt resmi desteklenmiyor.** VR300'ün SoC'si (EcoNet EN7513) 2025'e kadar OpenWrt'de hiç desteklenmiyordu.
5. **Kritik:** 5 GHz radyosu MT7612E olsa bile bu bir *router* çipi — PC'nin USB adaptörü gibi davranması için OpenWrt + mt76 sürücüsü + UART müdahalesi gerekir (aşağıda 4. bölüm).

---

## 3. Karşılaştırma: VR300 vs sXs WiFi Pentest Twin (adaptör)

| Kriter | Archer VR300 (elindeki) | sXs WiFi Pentest Twin (1.600 TL) |
|---|---|---|
| Ne | Router/modem (kendi firmware'i) | USB Wi-Fi adaptörü (PC'ye takılır) |
| PC'de monitor mod | ❌ | ✅ (mt76x2u, kernel 6.8'de gömülü) |
| Packet injection | ❌ | ✅ |
| Deauth / handshake yakalama | ❌ | ✅ |
| 5 GHz monitor | ❌ (stok) | ✅ |
| USB portu | yok | kendisi USB |
| Kurulum | hazır (kullan-at) | tak → `airmon-ng start` |
| Taşınabilirlik | masaüstü, 230×144×37 mm | cebe girer |
| TX gücü | 20/23 dBm (daha güçlü) | 14 dBm (2.4G) / 12 dBm (5G) |
| Maliyet | **0 TL (elinde var)** | 1.600 TL |
| Garanti | bitti/var mı bilinmez | 2 yıl + 15 gün iade |
| Risk | firmware/flash riski | yok |

**Sonuç: Kırma işi için VR300 = 0, sXs Twin = tam puan. Ucuz yollu adaptör alternatifi yok (daha önce araştırdık: 500 TL'lik "pentest lite"da injection yok).**

---

## 4. OpenWrt yolu (neden şimdilik "hayır")
**İyi haber (2025):** EcoNet EN75xx desteği OpenWrt'ye eklendi (Haziran 2025). EN751221 ailesi = EN7512/7513/7521/7526. Desteklenen cihazlar arasında **TP-Link Archer VR1200v (v2)** var — senin VR300 ile aynı SoC ailesi ve aynı WiFi çipleri (MT7592N + MT7612E).
**Kötü haber:** Desteklenenler listesinde **VR300 yok**. "Generic EN751221" imajı bootloader'dan RAM'e atılıp zıplatılabiliyor.

Bunu yapmak için gerekenler:
| Gereken | Durum |
|---|---|
| USB-TTL seri adaptör (3.3V) | ~50–100 TL (alınması gerek) |
| Cihazı açıp UART pinlerine lehim/temas | becerinin olması gerek |
| Deneysel OpenWrt imajı (generic) | resmi destek YOK, riskli |
| **xDSL çalışmaz** | ✅ doğrulandı (EcoNet Linux: "❌ xDSL Support (EN7512 & EN7513)") |
| Brick riski | var; geri dönüş UART + TFTP ile |
| Kazanç | monitor mod belki çalışır, tarama router üstünde (128 MB RAM) |

→ Bedava cihazı bozma riski + zaman kaybı. **Adaptör almak %100 daha ucuz/garantili.** OpenWrt'yi denemek istersen ayrı bir hafta sonu projesi olarak not; asıl yol adaptör.

---

## 5. Ama VR300 boşuna değil — bedava 5 işe yarar kullanım

### A) **Test hedefi (en değerli)**
VR300'ü kendi ev laboratuvar ağına çevir:
1. VR300'ü "Wireless Router (Ethernet)" moduna al (WAN'e kabloyla bağla, kendi SSID'sini kur).
2. **Bilerek zayıf/kısa bir şifre** koy (ör. `deneme1234`, `test2026`).
3. Adaptör gelince: handshake yakala → `hashcat` ile kır → **zinciri kendi modemine dokunmadan gerçek veriyle doğrula.**
4. İstediğin kadar deauth at, dosya boz, tekrarla — ana modem etkilenmez.

### B) **WPS deneyi**
VR300'de WPS butonu ve WPS desteği var. Adaptörle **Pixie Dust / PIN** denemesi yapıp hangi yöntem çalışıyor görebilirsin. Ana modem (Zyxel EX3501) WPS'yi M1'de kesiyor → VR300'de deneyip "WPS'li modem nasıl kırılıyor"u öğren.

### C) **Kendi IDS/izleme noktan (ağ segmentasyonu)**
Ana modemi "bridge" yapıp VR300'ü ayrı SSID/alt ağa koy: IoT cihazları ayrı, senin cihazların ayrı. Hem güvenlik artar hem ağ izleme testi yaparsın (VR300'ün trafik istatistikleri/WDS köprü özelliği var). Bedava tekrarlanabilir kurulum.

### D) **Yedek router/modem**
VDSL2 17a + ADSL2+ destekli. Ev modemi bozulursa internetin kesilmez.

### E) **FragAttacks / deauth direnci testi**
Kendi router'ının (VR300) firmware'i güncel mi, WPS kapalı mı, 802.11v/k yönetim çerçeveleri nasıl — adaptörle test edip *sertleştirme raporu* çıkarabilirsin.

---

## 6. Neye YARAMAZ
- PC'de monitor mod / injection → ❌
- Handshake yakalama, deauth → ❌
- WPS/Pixie → ❌ (router üstünde)
- PC'nin Wi-Fi kartı yerine geçme → ❌
- 2.4/5 GHz antenlerini PC'ye bağlama → ❌

---

## 7. Karar
```
Elindeki VR300  →  ✅ Bedava lab hedefi + yedek router + ağ segmentasyonu
                   ❌ Adaptör görevi görmez → sipariş iptal değil
Adaptör (sXs)   →  ✅ Kırma için tek yol, 1.600 TL, 15 gün iade
OpenWrt denemesi→  ⏸  Sonraya (UART + brick riski; kazanç marjinal)
```

**Sipariş: yine sXs Twin (1.600 TL). VR300'ü bu hafta lab hedefine çevir — bedava pratik, adaptör gelince kırılacak ağ zaten hazır olsun.**

## 8. Doğrulanmış kaynaklar
| Konu | Link |
|---|---|
| VR300 SoC + WiFi çipleri (WikiDevi) | wikidevi.wi-cat.ru/TP-LINK_Archer_VR_series |
| VR300 detay (TechInfoDepot) | techinfodepot.shoutwiki.com/wiki/TP-LINK_Archer_VR300 |
| OpenWrt forum: VR300 desteklenmiyor | forum.openwrt.org/t/tp-link-archer-vr300/44279 |
| EcoNet Linux projesi (EN751221 durumu, xDSL yok) | econet-linux.pkt.tv |
| OpenWrt EN75xx platform PR (Haziran 2025 merge) | github.com/openwrt/openwrt/pull/17928 |
| VR1200v (v2) OpenWrt sayfası (aynı aile) | openwrt.org/inbox/toh/tp-link/archer_vr1200v |
| TP-Link VR300 firmware/datasheet | tp-link.com/au/support/download/archer-vr300/ |
