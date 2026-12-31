# 32 - Kelime Listeleri (PC'de /opt/wordlists)

Bu klasör: kırma için hazır wordlist'ler (PC'de `/opt/wordlists/` altında).

| Dosya | Satır | Ne için |
|---|---|---|
| **modem-varsayilanlari.txt** | 40 | Türk Telekom / Zyxel / TP-Link / TTNet / Superonline varsayılanları (`turktelekom`, `admin`, `ttnet1234`, `zyxel123`...) — ilk denenecek |
| **turkce-kombinasyon.txt** | 43.286 | Türkçe kelime + sayı/nokta/_/@ kombinasyonları (isimler, şehirler, takımlar, aile, evcil hayvan...) |
| **ssid-bazli-ornekler.txt** | 28 | SSID'den türetilmiş örnekler (IRMAK1861 → irmak1861, irmak123, irmak2026...) |
| rockyou.txt (kendi dosyamız) | 14.344.391 | Genel dünya listesi → `/opt/wordlists/rockyou.txt` |
| turkce.txt | 303.384 | utkusen Türkçe kelime listesi → `/opt/wordlists/turkce.txt` |
| sayisal8-kisa.txt | 11.000 | 8 haneli sayı örnekleri (hazır) |
| gen-sayisal8.py | — | 00000000–99999999 streaming üretici |

## Kullanım (hashcat sırası)
```bash
# 1) önce küçük, hedefe özel listeler (saniyeler)
RUSTICL_ENABLE=radeonsi hashcat -m 22000 -d 1 -w 3 hash.hc22000 /opt/wordlists/modem-varsayilanlari.txt
hashcat -m 22000 -d 1 hash.hc22000 /opt/wordlists/ssid-bazli-ornekler.txt
# 2) Türkçe kombinasyon (dakikalar)
hashcat -m 22000 -d 1 hash.hc22000 /opt/wordlists/turkce-kombinasyon.txt
# 3) turkce + rockyou (hızlı → yavaş)
hashcat -m 22000 -d 1 -w 3 hash.hc22000 /opt/wordlists/turkce.txt
hashcat -m 22000 -d 1 -w 3 hash.hc22000 /opt/wordlists/rockyou.txt
# 4) kural ile (kapsam 10x)
hashcat -m 22000 -a 0 -d 1 -w 3 hash.hc22000 /opt/wordlists/rockyou.txt -r /usr/share/hashcat/rules/best64.rule
# 5) 8 haneli sayı (streaming)
python3 /opt/wordlists/gen-sayisal8.py | hashcat -m 22000 -a 0 -d 1 hash.hc22000
```
## SSID'e özel aday üretimi (hcxpsktool)
```bash
hcxpsktool -o /tmp/aday.txt -e "IRMAK1861" --networks=~/wifi-test/hs/essids.txt
hashcat -m 22000 -d 1 /tmp/aday.txt hash.hc22000
```
## Notlar
- RX 550 hızı **24.146 H/s** → rockyou ≈ 10 dk · Türkçe kombinasyon ≈ 2 dk · 8 haneli sayı ≈ 1,15 saat
- Listede olmayan uzun rastgele şifre çıkmaz (14+ karakter) → kural/maske denenir
- Yasal: yalnızca kendi ağın / yazılı izinli ağlar (TCK 243/244)
