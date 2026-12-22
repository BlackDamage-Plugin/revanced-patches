package org.jellyfin.androidtv.ui.playback

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.focusable
import androidx.compose.ui.focus.onFocusChanged
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.ComposeView
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch
import org.jellyfin.androidtv.ui.base.JellyfinTheme
import org.jellyfin.androidtv.ui.base.Text as JellyfinText
import org.jellyfin.androidtv.ui.base.button.Button as JellyfinButton
import org.jellyfin.androidtv.ui.base.dialog.DialogBase
import org.jellyfin.androidtv.ui.composable.rememberPlayerPositionInfo
import org.jellyfin.androidtv.ui.composable.rememberQueueEntry
import org.jellyfin.androidtv.ui.settings.trsub.TrsubApi
import org.jellyfin.playback.core.PlaybackManager
import org.jellyfin.playback.core.queue.queue
import org.jellyfin.playback.jellyfin.queue.baseItem
import org.jellyfin.playback.jellyfin.queue.baseItemFlow
import org.json.JSONObject
import org.koin.compose.koinInject
import kotlin.time.Duration.Companion.milliseconds

private data class TrsubWord(val timeMs: Long, val endMs: Long, val text: String)

private data class TrsubRow(val timeMs: Long?, val text: String, val words: List<TrsubWord> = emptyList())

// Hafif istemci tarafi romanizasyon (Kiril / Kana / Hangul -> Latin), mobil paritesi.
private val CYR_MAP = mapOf(
	'а' to "a", 'б' to "b", 'в' to "v", 'г' to "g", 'д' to "d", 'е' to "e", 'ё' to "yo", 'ж' to "zh",
	'з' to "z", 'и' to "i", 'й' to "y", 'к' to "k", 'л' to "l", 'м' to "m", 'н' to "n", 'о' to "o",
	'п' to "p", 'р' to "r", 'с' to "s", 'т' to "t", 'у' to "u", 'ф' to "f", 'х' to "kh", 'ц' to "ts",
	'ч' to "ch", 'ш' to "sh", 'щ' to "shch", 'ъ' to "", 'ы' to "y", 'ь' to "", 'э' to "e", 'ю' to "yu", 'я' to "ya",
)
private val KANA_MAP = mapOf(
	'あ' to "a", 'い' to "i", 'う' to "u", 'え' to "e", 'お' to "o", 'か' to "ka", 'き' to "ki", 'く' to "ku", 'け' to "ke", 'こ' to "ko",
	'さ' to "sa", 'し' to "shi", 'す' to "su", 'せ' to "se", 'そ' to "so", 'た' to "ta", 'ち' to "chi", 'つ' to "tsu", 'て' to "te", 'と' to "to",
	'な' to "na", 'に' to "ni", 'ぬ' to "nu", 'ね' to "ne", 'の' to "no", 'は' to "ha", 'ひ' to "hi", 'ふ' to "fu", 'へ' to "he", 'ほ' to "ho",
	'ま' to "ma", 'み' to "mi", 'む' to "mu", 'め' to "me", 'も' to "mo", 'や' to "ya", 'ゆ' to "yu", 'よ' to "yo",
	'ら' to "ra", 'り' to "ri", 'る' to "ru", 'れ' to "re", 'ろ' to "ro", 'わ' to "wa", 'を' to "wo", 'ん' to "n",
	'が' to "ga", 'ぎ' to "gi", 'ぐ' to "gu", 'げ' to "ge", 'ご' to "go", 'ざ' to "za", 'じ' to "ji", 'ず' to "zu", 'ぜ' to "ze", 'ぞ' to "zo",
	'だ' to "da", 'ぢ' to "ji", 'づ' to "zu", 'で' to "de", 'ど' to "do", 'ば' to "ba", 'び' to "bi", 'ぶ' to "bu", 'べ' to "be", 'ぼ' to "bo",
	'ぱ' to "pa", 'ぴ' to "pi", 'ぷ' to "pu", 'ぺ' to "pe", 'ぽ' to "po",
	'ア' to "a", 'イ' to "i", 'ウ' to "u", 'エ' to "e", 'オ' to "o", 'カ' to "ka", 'キ' to "ki", 'ク' to "ku", 'ケ' to "ke", 'コ' to "ko",
	'サ' to "sa", 'シ' to "shi", 'ス' to "su", 'セ' to "se", 'ソ' to "so", 'タ' to "ta", 'チ' to "chi", 'ツ' to "tsu", 'テ' to "te", 'ト' to "to",
	'ナ' to "na", 'ニ' to "ni", 'ヌ' to "nu", 'ネ' to "ne", 'ノ' to "no", 'ハ' to "ha", 'ヒ' to "hi", 'フ' to "fu", 'ヘ' to "he", 'ホ' to "ho",
	'マ' to "ma", 'ミ' to "mi", 'ム' to "mu", 'メ' to "me", 'モ' to "mo", 'ヤ' to "ya", 'ユ' to "yu", 'ヨ' to "yo",
	'ラ' to "ra", 'リ' to "ri", 'ル' to "ru", 'レ' to "re", 'ロ' to "ro", 'ワ' to "wa", 'ヲ' to "wo", 'ン' to "n", 'ー' to "-",
)
private val KO_INI = listOf("g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj", "ch", "k", "t", "p", "h")
private val KO_MED = listOf("a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo", "u", "wo", "we", "wi", "yu", "eu", "ui", "i")
private val KO_FIN = listOf("", "k", "k", "ks", "n", "nj", "nh", "t", "l", "lk", "lm", "lb", "ls", "lt", "lp", "lh", "m", "p", "ps", "t", "t", "ng", "t", "t", "k", "t", "p", "h")

private fun romanizeTrsub(text: String): String {
	val sb = StringBuilder()
	var changed = false
	for (ch in text) {
		val code = ch.code
		when {
			code in 0xAC00..0xD7A3 -> {
				val syl = code - 0xAC00
				sb.append(KO_INI[syl / 588])
				sb.append(KO_MED[(syl % 588) / 28])
				sb.append(KO_FIN[syl % 28])
				changed = true
			}
			KANA_MAP.containsKey(ch) -> {
				sb.append(KANA_MAP[ch])
				changed = true
			}
			else -> {
				val low = ch.lowercaseChar()
				val rep = CYR_MAP[low]
				if (rep != null) {
					if (ch != low && rep.isNotEmpty()) sb.append(rep.replaceFirstChar { it.uppercaseChar() }) else sb.append(rep)
					changed = true
				} else {
					sb.append(ch)
				}
			}
		}
	}
	return if (changed) sb.toString() else text
}

private val LyricSourceLabels = mapOf(
	"lrclib" to "LRCLIB",
	"simpmusic" to "SimpMusic",
	"netease" to "NetEase",
	"kugou" to "Kugou",
	"qq" to "QQ Music",
	"petitlyrics" to "PetitLyrics",
	"lyricsovh" to "Lyrics.ovh",
	"lyrist" to "Lyrist",
	"genius" to "Genius",
	"musixmatch" to "Musixmatch",
)

private val DefaultLyricSourceOrder = listOf("lrclib", "simpmusic", "netease", "kugou", "qq", "petitlyrics", "lyricsovh", "lyrist", "genius", "musixmatch")

/** Java AudioNowPlayingFragment tarafından çağrılan giriş noktası (AudioNowPlayingFragmentHelper deseni). */
fun initializeTrsubLyricsPanel(
	composeView: ComposeView,
	playbackManager: PlaybackManager,
) {
	composeView.setContent {
		JellyfinTheme {
			TrsubLyricsPanel(playbackManager = playbackManager)
		}
	}
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun TrsubLyricsPanel(playbackManager: PlaybackManager) {
	val api = koinInject<org.jellyfin.sdk.api.client.ApiClient>()
	val scope = rememberCoroutineScope()

	val entry by rememberQueueEntry(playbackManager)
	val baseItem = entry?.run { baseItemFlow.collectAsState(baseItem).value }
	val currentItemId: String? = baseItem?.id?.toString()

	// Pozisyon takibi (200 ms hassasiyet) — Kotlin Duration, Java fragment'e taşınmaz.
	val positionInfo by rememberPlayerPositionInfo(playbackManager, precision = 200.milliseconds)
	val positionMs = positionInfo.active.inWholeMilliseconds

	var rows by remember { mutableStateOf<List<TrsubRow>>(emptyList()) }
	var translated by remember { mutableStateOf<List<String>>(emptyList()) }
	var selectedSource by remember { mutableStateOf("") }
	var isSynced by remember { mutableStateOf(false) }
	var sourcesList by remember { mutableStateOf<List<JSONObject>>(emptyList()) }

	var loading by remember { mutableStateOf(false) }
	var translating by remember { mutableStateOf(false) }
	var statusText by remember { mutableStateOf("Şarkı sözleri hazırlanıyor…") }
	var displayMode by remember { mutableStateOf("dual") }
	var lyricOffsetMs by remember { mutableStateOf(0L) }
	var showSourceDialog by remember { mutableStateOf(false) }
	var showTranslateProviderDialog by remember { mutableStateOf(false) }
	var selectedTranslateProvider by remember { mutableStateOf("") }
	var targetLang by remember { mutableStateOf("tr") }
	var romanize by remember { mutableStateOf(false) }
	var lyricFontSp by remember { mutableStateOf(18) }
	var syncEnabled by remember { mutableStateOf(true) }
	var scrollPaused by remember { mutableStateOf(false) }
	var lastUserScrollAt by remember { mutableStateOf(0L) }
	var showLangDialog by remember { mutableStateOf(false) }
	var nextTitles by remember { mutableStateOf<List<String>>(emptyList()) }

	var metaLoaded by remember { mutableStateOf(false) }
	var autoLoad by remember { mutableStateOf(true) }
	var autoTranslate by remember { mutableStateOf(false) }
	var lastAutoLoadedItem by remember { mutableStateOf<String?>(null) }

	val listState = rememberLazyListState()

	// Aktif satır indeksi (senkron satırlar arasında son timeMs <= positionMs + lyricOffsetMs)
	val activeIndex = remember(rows, positionMs, lyricOffsetMs, syncEnabled) {
		if (!syncEnabled) {
			-1
		} else {
			var idx = -1
			for (i in rows.indices) {
				val t = rows[i].timeMs
				if (t != null && t <= positionMs + lyricOffsetMs + 120L) idx = i
			}
			idx
		}
	}

	// Enstrumantal bosluk: aktif satir ile sonraki satir arasi >8 sn ve konum aradaysa goster.
	val instrumental = remember(rows, activeIndex, positionMs, lyricOffsetMs) {
		if (activeIndex >= 0 && activeIndex + 1 < rows.size) {
			val curT = rows[activeIndex].timeMs
			val nxtT = rows[activeIndex + 1].timeMs
			curT != null && nxtT != null && nxtT - curT > 8000L &&
				positionMs + lyricOffsetMs >= curT && positionMs + lyricOffsetMs < nxtT
		} else {
			false
		}
	}

	// Kullanici manuel kaydirirsa otomatik kaydirma duraklatilir ("Aktif satira don" hapi cikar).
	LaunchedEffect(listState) {
		snapshotFlow { listState.isScrollInProgress }.collect { scrolling ->
			if (scrolling && !scrollPaused) {
				lastUserScrollAt = System.currentTimeMillis()
				scrollPaused = true
			}
		}
	}

	LaunchedEffect(activeIndex, rows.isNotEmpty(), scrollPaused, syncEnabled) {
		if (activeIndex >= 0 && rows.isNotEmpty() && !scrollPaused && syncEnabled) {
			try {
				listState.animateScrollToItem((activeIndex - 2).coerceAtLeast(0))
			} catch (_: Exception) {
			}
		}
	}

	suspend fun applyLyricsResponse(res: JSONObject) {
		val arr = res.optJSONArray("sources")
		val merged = LinkedHashMap<String, JSONObject>()
		// Önce önceki 5 kaynak sırasını koru, gelen canlı durumları üzerine yaz.
		sourcesList.forEach { o -> merged[o.optString("source")] = o }
		if (arr != null) {
			for (i in 0 until arr.length()) {
				val o = arr.optJSONObject(i) ?: continue
				merged[o.optString("source")] = o
			}
		}
		sourcesList = merged.values.toList()

		val linesArr = res.optJSONArray("lines")
		val newRows = mutableListOf<TrsubRow>()
		if (linesArr != null) {
			for (i in 0 until linesArr.length()) {
				val o = linesArr.optJSONObject(i) ?: continue
				val tms: Long? = if (o.isNull("timeMs")) null else o.optLong("timeMs")
				val words = mutableListOf<TrsubWord>()
				val wArr = o.optJSONArray("words")
				if (wArr != null) {
					for (wi in 0 until wArr.length()) {
						val wo = wArr.optJSONObject(wi) ?: continue
						val wt = if (wo.isNull("timeMs") && !wo.has("timeMs")) -1L else wo.optLong("timeMs", -1L)
						if (wt < 0L) continue
						val wEnd = wo.optLong("endMs", wt + 600L)
						words.add(TrsubWord(wt, if (wEnd > wt) wEnd else wt + 600L, wo.optString("text", "")))
					}
				}
				newRows.add(TrsubRow(tms, o.optString("text", ""), words))
			}
		}
		rows = newRows
		translated = emptyList()
		selectedSource = res.optString("selectedSource", selectedSource)
		isSynced = res.optBoolean("synced", false)
		statusText = when {
			res.optBoolean("ok") -> {
				val srcName = LyricSourceLabels[selectedSource] ?: selectedSource
				"$srcName • ${if (isSynced) "senkronlu (LRC)" else "düz metin [unsynced]"} • ${newRows.size} satır"
			}
			rows.isEmpty() -> res.optString("message", "Şarkı sözü bulunamadı")
			else -> statusText
		}
	}

	suspend fun fetchTranslation() {
		val id = currentItemId
		val snapshot = rows.toList()
		if (id.isNullOrBlank() || snapshot.isEmpty()) {
			statusText = "Çevrilecek söz satırı bulunamadı — önce söz yükleyin"
			return
		}
		translating = true
		try {
			val payload = snapshot.map { Pair(it.timeMs, it.text) }
			val resp = TrsubApi.translateLyrics(
				api,
				id,
				payload,
				targetLang,
				provider = selectedTranslateProvider.ifBlank { null },
			)
			if (resp.optBoolean("ok")) {
				val arr = resp.optJSONArray("lines")
				val list = MutableList(snapshot.size) { snapshot[it].text }
				if (arr != null) {
					for (i in 0 until minOf(arr.length(), snapshot.size)) {
						val o = arr.optJSONObject(i) ?: continue
						val t = if (o.has("translated")) o.optString("translated", snapshot[i].text) else o.optString("text", snapshot[i].text)
						if (t.isNotEmpty()) list[i] = t
					}
				}
				translated = list
				val cachedNote = if (resp.optBoolean("fromCache")) " (önbellekten)" else ""
				statusText = "${targetLang.uppercase()} çeviri hazır$cachedNote • ${if (displayMode == "tr_only") "Sadece çeviri" else "Çift satır"} görünüm"
			} else {
				statusText = "Çeviri başarısız: ${resp.optString("error", "sağlayıcı yanıt vermedi")}"
			}
		} catch (e: Exception) {
			statusText = "Çeviri hatası: ${e.message ?: "bağlantı hatası"}"
		} finally {
			translating = false
		}
	}


	suspend fun fetchLyrics(source: String?, refresh: Boolean, thenTranslate: Boolean) {
		val id = currentItemId
		if (id.isNullOrBlank()) {
			statusText = "Şu anda çalan bir müzik parçası yok"
			return
		}
		loading = true
		try {
			val res = TrsubApi.getLyrics(api, id, source, refresh)
			applyLyricsResponse(res)
		} catch (e: Exception) {
			statusText = "Söz alınamadı: ${e.message ?: "bağlantı hatası"}"
		} finally {
			loading = false
		}
		if (thenTranslate && rows.isNotEmpty()) {
			fetchTranslation()
		}
	}


	// Görünüm modu / otomatik yükleme tercihlerini sunucudan oku (normal kullanıcı yetkisiyle okunabilir).
	LaunchedEffect(Unit) {
		try {
			val info = TrsubApi.getLyricsSources(api)
			autoLoad = info.optBoolean("autoLoadLyrics", true)
			autoTranslate = info.optBoolean("autoTranslateLyrics", false)
			val dm = info.optString("lyricsDisplayMode", "dual")
			displayMode = if (dm == "tr_only") "tr_only" else "dual"
			val sArr = info.optJSONArray("sources")
			if (sArr != null) {
				val list = mutableListOf<JSONObject>()
				for (i in 0 until sArr.length()) {
					sArr.optJSONObject(i)?.let { list.add(it) }
				}
				if (list.isNotEmpty()) sourcesList = list
			}
		} catch (_: Exception) {
			// Varsayılanlarla devam edilir
		} finally {
			metaLoaded = true
		}
	}

	// Up Next prefetch: sonraki 2 parçanın sözlerini arka planda çek (sunucu önbelleği ısınır).
	LaunchedEffect(currentItemId) {
		if (currentItemId.isNullOrBlank()) return@LaunchedEffect
		try {
			val next = playbackManager.queue.peekNext(2)
			nextTitles = next.mapNotNull { it.baseItem?.name }
			for (e in next) {
				val nid = e.baseItem?.id?.toString() ?: continue
				try {
					TrsubApi.getLyrics(api, nid, null, false)
				} catch (_: Exception) {
				}
			}
		} catch (_: Exception) {
		}
	}

	// Parça değiştiğinde sözleri otomatik yükle (AutoLoadLyrics açıksa)
	LaunchedEffect(currentItemId, metaLoaded) {
		if (metaLoaded && !currentItemId.isNullOrBlank() && currentItemId != lastAutoLoadedItem) {
			lastAutoLoadedItem = currentItemId
			if (autoLoad) {
				fetchLyrics(null, false, autoTranslate)
			} else {
				rows = emptyList()
				translated = emptyList()
				statusText = "Otomatik yükleme kapalı — 'Türkçeye Çevir' veya 'Söz Kaynağı Seç' ile söz alın"
			}
		}
	}

	Column(
		modifier = Modifier
			.fillMaxWidth()
			.background(Color(0xAA121820), RoundedCornerShape(14.dp))
			.padding(18.dp),
	) {
		Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
			JellyfinText(
				text = "TRSub Şarkı Sözleri",
				color = Color(0xFFFFD54F),
				fontSize = 20.sp,
				fontWeight = FontWeight.Bold,
			)
			Spacer(modifier = Modifier.width(16.dp))
			JellyfinText(
				text = if (loading) "Yükleniyor…" else statusText,
				color = Color(0xCCFFFFFF),
				fontSize = 14.sp,
				maxLines = 2,
				overflow = TextOverflow.Ellipsis,
				modifier = Modifier.weight(1f),
			)
		}

		Spacer(modifier = Modifier.height(10.dp))

		// İstenen 3 Türkçe düğme (D-pad uyumlu, ≥48dp yükseklik)
		Row(horizontalArrangement = Arrangement.spacedBy(12.dp), modifier = Modifier.fillMaxWidth()) {
			JellyfinButton(
				onClick = {
					scope.launch {
						if (rows.isEmpty()) fetchLyrics(selectedSource.ifBlank { null }, false, true)
						else fetchTranslation()
					}
				},
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				JellyfinText(text = if (translating) "Çevriliyor…" else "Türkçeye Çevir")
			}

			JellyfinButton(
				onClick = {
					showSourceDialog = true
					if (sourcesList.isEmpty()) {
						scope.launch { fetchLyrics(null, false, false) }
					}
				},
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				JellyfinText(text = "Söz Kaynağı Seç")
			}

			JellyfinButton(
				onClick = {
					displayMode = when (displayMode) {
						"dual" -> "tr_only"
						"tr_only" -> "orig"
						else -> "dual"
					}
				},
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				val mText = when (displayMode) {
					"tr_only" -> "Sadece TR"
					"orig" -> "Orijinal"
					else -> "Çift Satır"
				}
				JellyfinText(text = "Görünüm: $mText")
			}

			if (translated.isNotEmpty()) {
				JellyfinButton(
					onClick = {
						translated = emptyList()
						displayMode = "orig"
						statusText = "Çeviri geri alındı — orijinal sözler"
					},
					modifier = Modifier.heightIn(min = 48.dp),
				) {
					JellyfinText(text = "Orijinale Dön")
				}
			}

			JellyfinButton(
				onClick = { showTranslateProviderDialog = true },
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				val pName = selectedTranslateProvider.ifBlank { "Ayarlı" }
				JellyfinText(text = "Çeviri: $pName")
			}

			JellyfinButton(
				onClick = { lyricOffsetMs -= 500L },
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				JellyfinText(text = "-0.5s")
			}

			JellyfinButton(
				onClick = { lyricOffsetMs += 500L },
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				val offSec = String.format(java.util.Locale.US, "%+.1fs", lyricOffsetMs / 1000.0)
				JellyfinText(text = if (lyricOffsetMs == 0L) "+0.5s" else "$offSec (+)")
			}

			JellyfinButton(
				onClick = { showLangDialog = true },
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				JellyfinText(text = "Hedef Dil: ${targetLang.uppercase()}")
			}

			JellyfinButton(
				onClick = { romanize = !romanize },
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				JellyfinText(text = if (romanize) "Romanizasyon: Açık" else "Romanizasyon: Kapalı")
			}

			JellyfinButton(
				onClick = {
					val steps = listOf(14, 16, 18, 20, 22, 24, 28, 32, 36)
					lyricFontSp = steps[(steps.indexOf(lyricFontSp) + 1).mod(steps.size)]
				},
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				JellyfinText(text = "Yazı: ${lyricFontSp}sp")
			}

			JellyfinButton(
				onClick = { syncEnabled = !syncEnabled },
				modifier = Modifier.heightIn(min = 48.dp),
			) {
				JellyfinText(text = if (syncEnabled) "Senkron: Açık" else "Senkron: Kapalı")
			}
		}

		if (scrollPaused && syncEnabled) {
			Spacer(modifier = Modifier.height(6.dp))
			Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.Start) {
				JellyfinButton(
					onClick = { scrollPaused = false },
					modifier = Modifier.heightIn(min = 48.dp),
				) {
					JellyfinText(text = "↓ Aktif Satıra Dön")
				}
			}
		}

		Spacer(modifier = Modifier.height(6.dp))
		val modeDesc = when (displayMode) {
			"tr_only" -> "Sadece Türkçe"
			"orig" -> "Sadece Orijinal"
			else -> "Çift satır (Orijinal + Türkçe)"
		}
		JellyfinText(
			text = "Aktif görünüm: $modeDesc" +
				(if (lyricOffsetMs != 0L) String.format(java.util.Locale.US, "  •  Senkron: %+.1fs", lyricOffsetMs / 1000.0) else "") +
				(if (selectedSource.isNotEmpty()) "  •  Kaynak: ${LyricSourceLabels[selectedSource] ?: selectedSource}" else "") +
				(if (nextTitles.isNotEmpty()) "  •  Sıradaki: ${nextTitles.joinToString(", ")}" else "") +
				"  •  Satıra OK basmak zamanlamayı o satıra sarar",
			color = Color(0xAAFFFFFF),
			fontSize = 12.sp,
		)

		Spacer(modifier = Modifier.height(8.dp))

		if (rows.isEmpty()) {
			JellyfinText(
				text = statusText,
				color = Color(0xBFFFFFFF),
				fontSize = 15.sp,
				modifier = Modifier
					.fillMaxWidth()
					.heightIn(min = 80.dp)
					.padding(vertical = 12.dp),
			)
		} else {
			if (instrumental) {
				JellyfinText(
					text = "• • • Enstrümantal • • •",
					color = Color(0xFFFFD54F),
					fontSize = 14.sp,
					fontWeight = FontWeight.Bold,
					modifier = Modifier.padding(vertical = 4.dp),
				)
			}
			LazyColumn(
				state = listState,
				modifier = Modifier
					.fillMaxWidth()
					.height(240.dp),
			) {
				itemsIndexed(rows) { index, row ->
					val isActive = index == activeIndex
					val trText = translated.getOrNull(index)
					var rowFocused by remember { mutableStateOf(false) }
					Column(
						modifier = Modifier
							.fillMaxWidth()
							.heightIn(min = 48.dp)
							.background(
								when {
									rowFocused -> Color(0x6640C4FF)
									isActive -> Color(0x55AA6C00)
									else -> Color.Transparent
								},
								RoundedCornerShape(8.dp),
							)
							.then(
								if (rowFocused) Modifier.border(1.dp, Color(0xFF40C4FF), RoundedCornerShape(8.dp))
								else Modifier
							)
							.onFocusChanged { rowFocused = it.isFocused }
							.focusable()
							.clickable {
								val target = row.timeMs
								if (target != null && syncEnabled) {
									playbackManager.state.seek(target.milliseconds)
								}
							}
							.padding(horizontal = 14.dp, vertical = 8.dp),
					) {
						val origDisp = if (romanize) romanizeTrsub(row.text) else row.text
						val trDisp = trText?.let { if (romanize) romanizeTrsub(it) else it }
						val baseSp = lyricFontSp
						val mainSp = (if (isActive) baseSp + 2 else baseSp).sp
						val subSp = (if (isActive) baseSp else (baseSp - 2).coerceAtLeast(12)).sp
						// Kelime karaoke: aktif satirda ve kelime zamanlari varsa kelime kelime vurgula, yoksa satira dus.
						val karaoke: (@Composable () -> Unit)? = if (isActive && row.words.isNotEmpty()) {
							{
								FlowRow {
									row.words.forEach { w ->
										val wPos = positionMs + lyricOffsetMs
										val wActive = wPos >= w.timeMs && wPos < w.endMs
										val wPast = wPos >= w.endMs
										JellyfinText(
											text = (if (romanize) romanizeTrsub(w.text) else w.text) + " ",
											color = when {
												wActive -> Color(0xFFFFD54F)
												wPast -> Color(0xFFFFFFFF)
												else -> Color(0x99FFFFFF)
											},
											fontSize = mainSp,
											fontWeight = if (wActive) FontWeight.Bold else FontWeight.Normal,
										)
									}
								}
							}
						} else {
							null
						}
						if (displayMode == "tr_only") {
							JellyfinText(
								text = trDisp ?: origDisp,
								color = if (isActive) Color(0xFFFFD54F) else Color(0xE6FFFFFF),
								fontSize = mainSp,
								fontWeight = if (isActive) FontWeight.Bold else FontWeight.Normal,
							)
						} else if (displayMode == "orig") {
							if (karaoke != null) {
								karaoke()
							} else {
								JellyfinText(
									text = origDisp,
									color = if (isActive) Color(0xFFFFD54F) else Color(0xE6FFFFFF),
									fontSize = mainSp,
									fontWeight = if (isActive) FontWeight.Bold else FontWeight.Normal,
								)
							}
						} else {
							if (karaoke != null) {
								karaoke()
							} else {
								JellyfinText(
									text = origDisp,
									color = if (isActive) Color(0xFFFFD54F) else Color(0xE6FFFFFF),
									fontSize = mainSp,
									fontWeight = if (isActive) FontWeight.Bold else FontWeight.Normal,
								)
							}
							if (trDisp != null) {
								JellyfinText(
									text = trDisp,
									color = if (isActive) Color(0xFF80DEEA) else Color(0xB380DEEA),
									fontSize = subSp,
								)
							}
						}
					}
				}
			}
		}
	}

	// "Söz Kaynağı Seç" diyaloğu — ilk isteğin yanıtındaki canlı `sources` durumlarını gösterir.
	DialogBase(visible = showSourceDialog, onDismissRequest = { showSourceDialog = false }) {
		Column(
			modifier = Modifier
				.width(680.dp)
				.background(Color(0xF218202B), RoundedCornerShape(14.dp))
				.padding(22.dp),
		) {
			JellyfinText(
				text = "Şarkı Sözü Kaynağı Seç",
				color = Color(0xFFFFD54F),
				fontSize = 21.sp,
				fontWeight = FontWeight.Bold,
			)
			Spacer(modifier = Modifier.height(6.dp))
			JellyfinText(
				text = "Kaynak durumları canlı sorgulardan gelir ('risk' engellenen/kısıtlı kaynak anlamına gelir). Bir kaynak seçin:",
				color = Color(0xCCFFFFFF),
				fontSize = 13.sp,
			)
			Spacer(modifier = Modifier.height(10.dp))

			val orderedSources: List<JSONObject> = run {
				val byName = sourcesList.associateBy { it.optString("source").ifBlank { it.optString("name") } }
				DefaultLyricSourceOrder.map { name ->
					byName[name] ?: JSONObject().put("source", name).put("label", LyricSourceLabels[name] ?: name).put("status", "idle")
				}
			}

			LazyColumn(modifier = Modifier.heightIn(max = 330.dp)) {
				itemsIndexed(orderedSources) { _, s ->
					val sKey = s.optString("source").ifBlank { s.optString("name") }
					val sLabel = s.optString("label", LyricSourceLabels[sKey] ?: sKey)
					val st = s.optString("status", "idle")
					val detail = s.optString("detail", "")
					val count = s.optInt("lineCount", 0)
					val stColor = when (st) {
						"ok" -> Color(0xFF66BB6A)
						"risk", "error", "timeout" -> Color(0xFFEF9A9A)
						else -> Color(0xB3FFFFFF)
					}
					var srcFocused by remember { mutableStateOf(false) }
					Column(
						modifier = Modifier
							.fillMaxWidth()
							.heightIn(min = 56.dp)
							.background(
								when {
									srcFocused -> Color(0x5540C4FF)
									selectedSource == sKey -> Color(0x33FFD54F)
									else -> Color.Transparent
								},
								RoundedCornerShape(8.dp),
							)
							.then(
								if (srcFocused) Modifier.border(1.dp, Color(0xFF40C4FF), RoundedCornerShape(8.dp))
								else Modifier
							)
							.onFocusChanged { srcFocused = it.isFocused }
							.focusable()
							.clickable {
								showSourceDialog = false
								scope.launch { fetchLyrics(sKey, false, false) }
							}
							.padding(horizontal = 12.dp, vertical = 10.dp),
					) {
						Row(verticalAlignment = Alignment.CenterVertically) {
							JellyfinText(text = sLabel, color = Color.White, fontSize = 17.sp, fontWeight = FontWeight.Bold, modifier = Modifier.weight(1f))
							JellyfinText(text = st.uppercase(), color = stColor, fontSize = 14.sp, fontWeight = FontWeight.Bold)
						}
						val caption = if (count > 0) "$count satır • $detail" else detail
						if (caption.isNotEmpty()) {
							JellyfinText(text = caption, color = Color(0xBBFFFFFF), fontSize = 12.sp, maxLines = 2, overflow = TextOverflow.Ellipsis)
						}
					}
				}
			}

			Spacer(modifier = Modifier.height(12.dp))
			Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
				JellyfinButton(onClick = { showSourceDialog = false }, modifier = Modifier.heightIn(min = 48.dp)) {
					JellyfinText(text = "Kapat")
				}
			}
		}
	}

	DialogBase(visible = showTranslateProviderDialog, onDismissRequest = { showTranslateProviderDialog = false }) {
		val tpOptions = listOf(
			"" to "Sunucu Ayarı (Varsayılan)",
			"google" to "Google Translate (Ücretsiz, Anahtarsız)",
			"pollinations" to "Pollinations AI (Ücretsiz, Anahtarsız)",
			"deepl" to "DeepL API",
			"gemini" to "Google Gemini",
			"openrouter" to "OpenRouter",
			"openai" to "OpenAI",
			"groq" to "Groq",
			"deepseek" to "DeepSeek",
			"xai" to "xAI Grok",
			"anthropic" to "Anthropic Claude",
			"mistral" to "Mistral AI",
			"together" to "Together AI",
			"qwen" to "Qwen (DashScope)",
			"glm" to "Z.AI (GLM)",
			"moonshot" to "Moonshot (Kimi)",
			"custom" to "Özel API (Custom)",
		)
		Column(
			modifier = Modifier
				.width(560.dp)
				.background(Color(0xF218202B), RoundedCornerShape(14.dp))
				.padding(22.dp),
		) {
			JellyfinText(
				text = "Şarkı Çeviri Sağlayıcısı Seç",
				color = Color(0xFFFFD54F),
				fontSize = 20.sp,
				fontWeight = FontWeight.Bold,
			)
			Spacer(modifier = Modifier.height(8.dp))
			LazyColumn(modifier = Modifier.heightIn(max = 330.dp)) {
				itemsIndexed(tpOptions) { _, (key, label) ->
					var focused by remember { mutableStateOf(false) }
					Row(
						verticalAlignment = Alignment.CenterVertically,
						modifier = Modifier
							.fillMaxWidth()
							.heightIn(min = 48.dp)
							.background(
								when {
									focused -> Color(0x5540C4FF)
									selectedTranslateProvider == key -> Color(0x33FFD54F)
									else -> Color.Transparent
								},
								RoundedCornerShape(8.dp),
							)
							.then(
								if (focused) Modifier.border(1.dp, Color(0xFF40C4FF), RoundedCornerShape(8.dp))
								else Modifier
							)
							.onFocusChanged { focused = it.isFocused }
							.focusable()
							.clickable {
								selectedTranslateProvider = key
								showTranslateProviderDialog = false
								if (rows.isNotEmpty()) {
									scope.launch { fetchTranslation() }
								}
							}
							.padding(horizontal = 12.dp, vertical = 10.dp),
					) {
						JellyfinText(text = label, color = Color.White, fontSize = 16.sp)
					}
				}
			}
			Spacer(modifier = Modifier.height(10.dp))
			Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
				JellyfinButton(onClick = { showTranslateProviderDialog = false }, modifier = Modifier.heightIn(min = 48.dp)) {
					JellyfinText(text = "Kapat")
				}
			}
		}
	}

	DialogBase(visible = showLangDialog, onDismissRequest = { showLangDialog = false }) {
		val langOptions = listOf(
			"tr" to "Türkçe (TR)",
			"en" to "English (EN)",
			"de" to "Deutsch (DE)",
			"fr" to "Français (FR)",
			"es" to "Español (ES)",
			"ja" to "日本語 (JA)",
			"ko" to "한국어 (KO)",
			"ar" to "العربية (AR)",
			"ru" to "Русский (RU)",
		)
		Column(
			modifier = Modifier
				.width(520.dp)
				.background(Color(0xF218202B), RoundedCornerShape(14.dp))
				.padding(22.dp),
		) {
			JellyfinText(
				text = "Çeviri Hedef Dili Seç",
				color = Color(0xFFFFD54F),
				fontSize = 20.sp,
				fontWeight = FontWeight.Bold,
			)
			Spacer(modifier = Modifier.height(8.dp))
			LazyColumn(modifier = Modifier.heightIn(max = 330.dp)) {
				itemsIndexed(langOptions) { _, (key, label) ->
					var focused by remember { mutableStateOf(false) }
					Row(
						verticalAlignment = Alignment.CenterVertically,
						modifier = Modifier
							.fillMaxWidth()
							.heightIn(min = 48.dp)
							.background(
								when {
									focused -> Color(0x5540C4FF)
									targetLang == key -> Color(0x33FFD54F)
									else -> Color.Transparent
								},
								RoundedCornerShape(8.dp),
							)
							.then(
								if (focused) Modifier.border(1.dp, Color(0xFF40C4FF), RoundedCornerShape(8.dp))
								else Modifier
							)
							.onFocusChanged { focused = it.isFocused }
							.focusable()
							.clickable {
								targetLang = key
								showLangDialog = false
								if (rows.isNotEmpty() && translated.isNotEmpty()) {
									scope.launch { fetchTranslation() }
								}
							}
							.padding(horizontal = 12.dp, vertical = 10.dp),
					) {
						JellyfinText(text = label, color = Color.White, fontSize = 16.sp)
					}
				}
			}
			Spacer(modifier = Modifier.height(10.dp))
			Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
				JellyfinButton(onClick = { showLangDialog = false }, modifier = Modifier.heightIn(min = 48.dp)) {
					JellyfinText(text = "Kapat")
				}
			}
		}
	}
}
