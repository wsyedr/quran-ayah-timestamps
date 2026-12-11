# Data Provenance & Methodology

This document transparently details where every timestamp and reference audio URL in **Quran Ayah Timestamps** comes from, how the newly aligned timestamps were generated, and every known edge case in the dataset.

---

## 1. Reference Audio Files (No Audio Redistribution)

This repository **does not host or redistribute MP3 audio files**. Every `audio_url` is a canonical HTTPS reference link pointing directly to publicly accessible Quran recitation hosts:

| Audio Host | Reciters | Provider |
| :--- | ---: | :--- |
| `server*.mp3quran.net` & `cdn.mp3quran.net` | 97 | [MP3Quran.net](https://mp3quran.net) |
| `download.quranicaudio.com` | 26 | [QuranicAudio.com](https://quranicaudio.com) / [QUL](https://qul.tarteel.ai) |
| `audio-cdn.tarteel.ai` | 2 | [Tarteel.ai](https://tarteel.ai) |

### URL Normalization
Thirteen `download.quranicaudio.com` base URLs contained a trailing double slash (`//`) in their upstream metadata (for example, `https://download.quranicaudio.com/quran/ali_jaber//`). These have been normalized to single-slash canonical URLs (`https://download.quranicaudio.com/quran/ali_jaber/001.mp3`) and verified against the CDN.

---

## 2. Timestamp Sources & Provenance

Every surah object carries explicit `timings_source` and `timings_version` metadata so consumers can filter or weight timestamps by provenance.

### `quranically-mms-ctc` (`mms_ctc_v1`, 5,317 surahs / 284,513 ayahs)
- **Creator:** Quranically / Sandala Labs
- **Method:**
  1. Each surah MP3 is decoded to a 16 kHz mono waveform in temporary scratch space and immediately deleted after alignment.
  2. Arabic Quran text (normalized Hafs word list, with the opening Basmalah prefix included where recited) is romanized via `uroman` and aligned to the audio using **Meta MMS Forced Alignment** via [`ctc-forced-aligner`](https://github.com/MahmoudAshraf97/ctc-forced-aligner) (CTC emissions + Viterbi forced alignment).
  3. Inter-verse transitions between consecutive ayahs are refined using **windowed [Silero VAD](https://github.com/snakers4/silero-vad)** over a ±500 ms window around each predicted pause so boundaries land cleanly inside silence without clipping verse endings or next-verse beginnings.
  4. All generated arrays are verified for strict monotonicity (`t[0] >= 0` and `t[i] < t[i + 1]`) and exact ayah count matching before merging.

### `mp3quran` (`mp3quran_v3`, `mp3quran-v4-7366`, `mp3quran-v3-51`, 4,666 surahs)
- **Upstream Source:** [MP3Quran.net](https://mp3quran.net) public recitation timing APIs.
- **Post-processing by Quranically:** Unified into the common schema, verified for non-negative strictly ascending millisecond starts, and tagged with native `verse_numbering` where applicable.

### `qul-quranicaudio` (`v1`, 2,964 surahs)
- **Upstream Source:** [Quranic Universal Library (QUL)](https://qul.tarteel.ai) / [QuranicAudio.com](https://quranicaudio.com) surah segment datasets.
- **Post-processing by Quranically:** Negative initial offsets clamped to `0`, monotonicity verified across all surahs, and two verified upstream ordering errors corrected during import (`Abdur Rahman As-Sudais` 23:54 and `Salah Al-Budair` 37:89).

### `tarteel` (`v1`, 228 surahs)
- **Upstream Source:** [Tarteel.ai](https://tarteel.ai) surah segment datasets (`Ahmad Alnufais` and `Maher Al-Muaqily`).
- **Post-processing by Quranically:** Converted from per-verse `timestamp_from` segments to ordered millisecond arrays with monotonicity verification.

---

## 3. Known Data Notes & Edge Cases

To prevent silent off-by-one bugs in downstream apps, every known anomaly in the dataset is explicitly represented in the JSON schema rather than hidden:

### A. Non-Hafs Riwayat & Verse Numbering
Eight reciters in the catalog recite in non-Hafs riwayat:

| Reciter (`id`) | Spoken `riwayah` | `verse_numbering` | Notes |
| :--- | :--- | :--- | :--- |
| `ali-al-hudhayfi` | `qalun` | `madani` | Native Madani verse numbering (`6,214` ayahs; differs from Hafs on 50 surahs) |
| `okasha-kameny` | `al-bazzi` | `makki` | Native Makki verse numbering (`6,220` ayahs; differs from Hafs on 52 surahs) |
| `abdelmoujib-benkirane` | `warsh` | `hafs` | Forced-aligned against Hafs (`6,236`) verse text |
| `mustapha-gharbi` | `warsh` | `hafs` | Forced-aligned against Hafs (`6,236`) verse text |
| `younes-souilass` | `warsh` | `hafs` | Forced-aligned against Hafs (`6,236`) verse text (65 surahs) |
| `ibrahim-kshidan` | `qalun` | `hafs` | Forced-aligned against Hafs (`6,236`) verse text |
| `ahmad-deban` | `shubah` | `hafs` | Forced-aligned against Hafs (`6,236`) verse text |
| `noreen-mohammad-siddiq` | `al-duri` | `hafs` | Forced-aligned against Hafs (`6,236`) verse text |

Always check `verse_numbering` and `matches_hafs_count` when mapping `ayah_start_ms` onto a Mushaf text display.

### B. Partial Surahs (`timings_status: "partial"`, 6 surahs)
- **`maher-al-muaqily` (Surahs 55, 69, 100):** The upstream Tarteel source omits Ayah 1 (`55:1`, `69:1`, `100:1`). These entries set `"first_ayah": 2` so indexing via `ayah - first_ayah` maps every remaining ayah accurately without shifting.
- **`abdullah-basfer` (Surah 2):** Upstream MP3Quran array contains `285` entries vs. `286` canonical Hafs ayahs.
- **`abdulmohsen-al-qasim` (Surahs 4, 27):** Upstream MP3Quran arrays contain `164/176` and `81/93` entries respectively.

### C. Unavailable Surahs (`timings_status: "unavailable"`, 8 surahs)
These surahs include their valid reference `audio_url`, with `"ayah_start_ms": []` and `"first_ayah": null`:
- **`khalid-alsharekh` (Surah 2)** and **`saleh-alquraishi` (Surah 83):** Not yet aligned.
- **`ahmad-deban` (Surahs 2, 4, 5)** and **`khalid-mohammadi` (Surahs 2, 3, 4):** The source catalog contained only coarse ~10-minute manual checkpoints (`3–22` timestamps per surah), which are intentionally omitted here so consumers never mistake coarse checkpoints for ayah-by-ayah timestamps.

### D. Duplicate Reciter Names (Separate Recordings)
Three reciters have two distinct recordings in the catalog, disambiguated by unique `id` slugs:
- `abdul-basit-abdul-samad-murattal` vs. `abdul-basit-abdul-samad-mujawwad`
- `mahmoud-al-husary-murattal` vs. `mahmoud-al-husary-mujawwad`
- `saad-al-ghamdi-quranicaudio` vs. `saad-al-ghamdi-mp3quran`

---

## 4. Reporting Upstream Issues or Improvements

If you verify a corrected timestamp or notice a drifted boundary, please open a [Timestamp Correction issue](https://github.com/wsyedr/quran-ayah-timestamps/issues/new?template=timestamp-correction.yml) or submit a pull request following [CONTRIBUTING.md](CONTRIBUTING.md).
