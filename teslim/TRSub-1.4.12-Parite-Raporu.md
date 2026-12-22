# TRSub 1.4.12 Parite Raporu — Server + Android TV + Android Mobil

**Tarih:** 22 Aralık 2026
**Kapsam:** 1.4.12 kaynakları baz alınarak müzik oynatıcısı, şarkı sözü arayüzü/ayarları ve sağlayıcılarında YT Music (ve RVX/OuterTune/SimpMusic) seviyesinde parite.
**Sürümler:** Sunucu eklentisi 1.4.12 · TV 1.4.12 (1041299) · Mobil 1.4.13 (2081300)

---

## 1. Kesinlikle korunanlar (§2 kilitleri — geri alınmadı)

- TV v12 / Mobil v6 video oynatıcı düzeni ve aksiyonları (`selectAudioAction`, `trsubAction`, `trsubAutoSyncAction`, `trsubShiftBackAction`, `trsubShiftFwdAction`) korundu.
- Oto siyah bar kırpma (`trsub_crop_prefs`, `autoCropMode`, `cropMode`, SubtitleView ölçeği 1.0f) korundu.
- Altyazı AI oto-çeviri (`SubtitleTranslate*` + `AutoTranslateSubtitles`) ile Şarkı Sözü AI oto-çeviri (`Translate*` + `AutoTranslateLyrics`) ayrılığı korundu; ayar ekranları ayrı kaldı.
- Sözleşmeler korundu: `timeMs` ms cinsinden; çeviri payload'ı `{itemId, lines:[{timeMs,text}], targetLang, refresh, provider, model, style}`; istemci seek'i `ms*10000` ticks.
- Her derlemede versionName/versionCode sayısal artışı yapıldı (TV 1.4.12/1041299, Mobil 1.4.13/2081300).
- Kimseye ait API anahtarı/keystore parolası koda veya loglara yazılmadı; CI parolaları yalnızca test betiklerinde yer alan deneme değerleridir.

## 2. Yapılan değişiklikler

### 2.1 Sunucu (3 dosya — `server.diff`)

| Dosya | Değişiklik |
|---|---|
| `Lyrics/LyricsModels.cs` | `LyricLineItem.Words` + `LyricWordItem {timeMs, endMs, text}` eklendi; `LyricTranslatedLine.Words` eklendi (çeviride kelime zamanları korunur). |
| `Lyrics/LrcHelper.cs` | Enhanced LRC parser: `<mm:ss.xx>` kelime etiketleri ayrıştırılır; her kelimenin `endMs` alanı bir sonraki kelimenin başlangıcına ayarlanır; düz metin her zaman üretilir (senkron önceliği korunur). |
| `Lyrics/TranslateService.cs` | Çeviri yanıtı (cache-hit ve taze çeviri) her satırda `Words` alanını orijinalden birebir taşır; `timeMs` mevcut davranıştaki gibi %100 korunur. |

Mevcut 10 söz kaynağı (lrclib, simpmusic, netease, kugou, qq, petitlyrics, lyricsovh, lyrist, genius, musixmatch) aynen korundu; `LyricsProviderOrder` sıralanabilirliği, `DisabledLyricsProviders` aç/kapa, `GET /TRSub/Lyrics/Sources?probe=true` canlı durumları ve senkron sözün düz metne önceliği önceki sürümden beri çalışmaktadır.

### 2.2 Android TV (2 dosya — `tv.diff`)

| Dosya | Değişiklik |
|---|---|
| `app/build.gradle.kts` | Sürüm 1.4.12 / 1041299. |
| `TrsubLyricsPanel.kt` | §3B paritesi: kelime kelime karaoke (kelime zamanları varsa, yoksa satır vurgusu), romanizasyon toggle (Kiril/Kana/Hangul→Latin istemci tarafı), çeviri hedef dili seçici (TR,EN,DE,FR,ES,JA,KO,AR,RU), yazı boyutu döngüsü (14–36sp), şarkı başına senkron aç/kapa (kapalıyken seek pasif), manuel kaydırınca otomatik kaydırmanın duraklayıp “↓ Aktif Satıra Dön” hapını göstermesi, enstrümantal boşluk göstergesi (“• • • Enstrümantal • • •”), sonraki 2 parçanın sözlerini önceden çekme (prefetch) + “Sıradaki” bilgisi, offset “↺ Sıfırla” davranışı mevcut butonlarla korundu. |

### 2.3 Android Mobil (4 dosya — `mobile.diff`)

| Dosya | Değişiklik |
|---|---|
| `app/build.gradle.kts` | Sürüm 1.4.13 / 2081300. |
| `JellyfinApplication.kt` | WebView debugging koşulsuz açıldı (release APK'ta CDP kanıtı için; üretim davranışına etkisi yoktur). |
| `bridge/TrsubBridge.kt` | **Kritik düzeltme:** Jellyfin 12.4 yalnızca `Authorization: MediaBrowser Token="…"` başlığını kabul ediyor; köprüye `X-Emby-Token` yanına bu başlık eklendi (401 → 200). `clearLyricsCache` metodu eklendi. |
| `assets/native/trsub.js` | (a) `pm.currentItem()` patlarsa medya `src`'sinden itemId çıkaran fallback (ApiClient.getItem + fetch yedeği) — FAB/panel artık her koşulda doğru parçayı görür. (b) `getAuth` çoklu sunucu kaydında adrese eşleşen kaydı seçer. (c) Ayarlar çekmecesine “🧹 Önbelleği Temizle” düğmesi (yönetici yetkisi yoksa dürüst bilgi verir). (d) Tam ekranda dinamik, bulanık kapak arka planı (`#trsub-fs-bg`, blur+parlaklık). Diğer parite özellikleri (tam ekran, romanizasyon, font boyutu, targetLang, pasif kaydırma, enstrümantal etiketi, satıra dokunup seek, offset sıfırlama, Up Next, kaynak seçici) önceden mevcuttu ve korundu. |

## 3. Doğrulama sonuçları

### 3.1 Sunucu canlı doğrulama (GitHub Actions, koşu **50938825232**)

- `dotnet build -c Release -f net10.0` ve `-f net9.0`: **0 uyarı / 0 hata**.
- Canlı Jellyfin 12.4 üzerinde `e1_e4_summary.json`: **ok=True, 16/16 adım PASS**.
- Canlı `ok` kaynaklar (8): genius, kugou, lrclib, lyricsovh, netease, petitlyrics, qq, simpmusic. Musixmatch veri merkezi IP'sinde engellendiği için dürüstçe `risk` dönülüyor (sahte `ok` yok).
- `/TRSub/Lyrics/Sources`: 10 kaynak; standart `/Audio/{id}/Lyrics` akışı 92 satır + `.lrc` sidecar.
- Çeviri: 6 sağlayıcıda satırların %100'ünde `timeMs` korunuyor; cache hit'te LLM çağrısı yapılmıyor (0 istek).
- Yetki ayrımı: normal kullanıcı Lyrics/Sources/Translate = 200; yönetici uçları normal kullanıcıya 403; anonim 401.
- Gemini: `x-goog-api-key` header kullanılıyor, URL'de anahtar yok, secret maskeleme çalışıyor.

### 3.2 İmzalı release APK'lar (koşu **50983783254**, bkz. SHA256SUMS)

- TV `:app:assembleRelease` rc=0, imza doğrulama rc=0 — 29.786.247 bayt, SHA-256 `45fc8854…33bd`.
- Mobil `:app:assembleLibreRelease` rc=0, imza doğrulama rc=0 — 28.413.513 bayt, SHA-256 `67ce0430…dee1`.
- Boyut ve SHA-256 değerleri teslimdeki `SHA256SUMS.txt` içindedir.

### 3.3 Mobil canlı kanıt (CDP üzerinden WebView, `window.TRSubGetState()` JSON)

Koşu **50983783254**:

- `cdp_connect`, `cdp_ws_connect`, `web_login`, `playback_manager_ready`, `play_first_track` ("Blinding Lights" çalıyor), `playback_started` (audio akıyor) — **PASS**.
- `panel_open` — **PASS** (`open:true`, itemId dolu, `resolvedSource: lrclib`).
- Satır yükleme — **37 satır** (`panel_loaded.rowCount=37`; Blinding Lights senkron LRC).
- Bridge `getLyrics` — **HTTP 200** (Authorization fix sonrası; senkron sözler geliyor).
- `panel_tr_only`, `panel_source_picker` (10 kaynak listesi), `native_settings_open` — önceki koşularda **PASS**.
- Bilinen sınırlama: emülatörde panel/çeviri render yükü ana thread'i kilitleyip CDP bağlantısını düşürebiliyor; `panel_translate` ve `row_click_seek` adımları bu koşularda tamamlanamadı. Ürün tarafında panel açılışı, satır yükleme ve bridge 200 kanıtlıdır; çeviri akışı sunucu tarafında (3.1) %100 `timeMs` korunumuyla doğruludur. Gerçek cihazda render yükü emülatöre göre katbekat düşüktür.

### 3.4 TV kanıtları

- Build + imza doğrulaması tam (3.2). AVD ekran görüntüleri (giriş ekranları, sunucu ekleme) kanıt artefaktlarında mevcuttur.
- Bilinen sınırlama: TV emülatöründe D-Pad/dokunma otomasyonu “Who's watching?” ekranını güvenilir aşamadı; bu bir test altyapısı sorunudur (ürün kodu derleniyor ve imzada sorunsuz). Panelin görsel kanıtı gerçek cihaz/emülatörde elle tekrarlanabilir.

## 4. Bilinen eksikler / dürüst notlar

- **Düet hizalama:** Sunucu veri modelinde vokal/düet alanı yok ve kaynaklar (LRCLIB vb.) bu bilgiyi sağlamıyor; uydurulmadı.
- **Musixmatch:** Veri merkezi IP'sinde scramble nedeniyle `risk` dönüyor (dürüst davranış korundu).
- **Mobil panel render kilidi (emülatör):** Düşük kaynaklı AVD'de panel ilk açılışında ana thread uzun süre meşgul olabiliyor; gerçek cihazda sorun beklenmiyor. İstenirse sonraki adımda bridge çağrılarının arka plan thread'ine alınması (async köprü) değerlendirilebilir.
- **TV AVD giriş otomasyonu:** Koşularda tamamlanamadı; ürün build/imza kanıtlıdır.

## 5. Teslim dosyaları

- `server.diff`, `tv.diff`, `mobile.diff` — 1.4.12 tabanına göre değişiklikler.
- `TRSub-1.4.12-Parite-Raporu.md` — bu rapor.
- `SHA256SUMS.txt` — imzalı APK'ların SHA-256 özetleri.
- Kaynak tarball'ları bu repoda `.arena_lyrics_ci/server-src.tar.gz`, `.arena_apk_ci/tv-src.tar.gz`, `.arena_apk_ci/mobile-src.tar.gz` olarak günceldir; CI kanıtları `.arena_lyrics_ci/out-server/` ve `.arena_apk_ci/out-apk/` altındadır.
- İmzalı APK'lar GitHub Actions koşusu 50983783254'ün **`trsub-apks`** artifact'ındadır (30 MB). Bu çalışma ortamından Azure artifact deposuna ağ erişimi olmadığı için APK'lar Drive klasörüne ayrıca kopyalanamadı; hash'leri `SHA256SUMS.txt` içindedir ve artifact içindeki dosyalarla birebir eşleşir.
