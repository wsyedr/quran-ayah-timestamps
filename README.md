<p>
  <a href="https://apps.apple.com/us/app/quranically/id6758282111">
    <img src="assets/quranically-wordmark.png" alt="Quranically" width="260">
  </a>
</p>

# Quran Ayah Timestamps

[![Dataset License: CC BY 4.0](https://img.shields.io/badge/Data%20License-CC%20BY%204.0-lightgrey.svg)](LICENSE)
[![Code License: MIT](https://img.shields.io/badge/Code%20License-MIT-blue.svg)](LICENSE-CODE)
[![Validate Dataset](https://github.com/wsyedr/quran-ayah-timestamps/actions/workflows/validate.yml/badge.svg)](https://github.com/wsyedr/quran-ayah-timestamps/actions/workflows/validate.yml)
[![Reciters](https://img.shields.io/badge/Reciters-125-2e7d32.svg)](CATALOG.md)
[![Timed Surahs](https://img.shields.io/badge/Timed%20Surahs-13%2C175-2e7d32.svg)](CATALOG.md)
[![Ayah Timestamps](https://img.shields.io/badge/Ayah%20Timestamps-713%2C963-2e7d32.svg)](data/reciters.json)

An open-source, schema-validated dataset of **ayah-level start timestamps** paired with **reference MP3 audio URLs** across **125 Quran reciters**, **13,175 timed surah recordings**, and **713,963 individual ayah boundaries**.

## Why We Built This (Quranically & Sandala Labs)

- **The Purpose:** While building Quranically, we ran into a common bottleneck in Quran audio software: many widely loved reciters had no ayah-level timestamps at all, while existing timings were scattered across different hosts and schemas. To bridge that gap, we forced-aligned over 5,300 previously untimed surahs and unified our entire catalog into one clean, validated schema. We shared it openly with the intention that this may be sadaqah jaariyah for the team behind Sandala Labs, so other Muslim developers, apps, and researchers can build on top of it freely.
- **About [Quranically](https://apps.apple.com/us/app/quranically/id6758282111):** A simple, serene iOS app for discovering and listening to beautiful Quran recitations throughout your day. Pick how much time you have, and Quranically curates a recitation from 125 reciters, using these timestamps to start and stop cleanly on full ayahs and Ruku' breaks, save favorites, and follow along verse by verse.
- **About [Sandala Labs](https://www.sandalalabs.com):** The studio behind Quranically, building thoughtful digital tools and apps for the modern Muslim with a focus on everyday utility and deeper intention, including *Quranically*, *Islamic History: Snapshot Timeline*, and upcoming projects at [sandalalabs.com](https://www.sandalalabs.com).

---

## Dataset Overview

| Metric | Count |
| :--- | ---: |
| **Reciters** | **125** (`102` complete 114-surah recordings) |
| **Surah audio recordings indexed** | **13,183** |
| **Surahs with ayah timestamps** | **13,175** (`13,169` complete, `6` partial, `8` unavailable) |
| **Total ayah start timestamps** | **713,963** |
| **Riwayat represented** | 6 (`Hafs`, `Warsh`, `Qalun`, `Shu'bah`, `Al-Duri`, `Al-Bazzi`) |

### Breakdown by Timing Source

| `timings_source` | Timed Surahs | Description |
| :--- | ---: | :--- |
| `quranically-mms-ctc` | **5,317** | Newly forced-aligned by Quranically using Meta MMS CTC (`ctc-forced-aligner`) + windowed Silero VAD |
| `mp3quran` | **4,666** | Upstream ayah timings from [MP3Quran](https://mp3quran.net), validated & normalized |
| `qul-quranicaudio` | **2,964** | Upstream ayah timings from [QUL](https://qul.tarteel.ai) / [QuranicAudio](https://quranicaudio.com), validated & normalized |
| `tarteel` | **228** | Upstream ayah timings from [Tarteel](https://tarteel.ai), validated & normalized |

Browse all 125 reciters in **[CATALOG.md](CATALOG.md)** or inspect the machine-readable manifest at **[`data/reciters.json`](data/reciters.json)**.

---

## Quick Start

Each reciter lives in its own lightweight JSON file (`~40–90 KB`), so you can fetch only the reciter(s) you need directly over HTTPS or clone the repository.

### 1. Fetch Directly via GitHub Raw or jsDelivr

```bash
# Master reciter index (~76 KB)
curl -sL https://raw.githubusercontent.com/wsyedr/quran-ayah-timestamps/main/data/reciters.json | head -n 40

# Single reciter (audio URLs + millisecond ayah start timestamps for every surah)
curl -sL https://raw.githubusercontent.com/wsyedr/quran-ayah-timestamps/main/data/reciters/mishari-rashid-al-afasy.json
```

Via jsDelivr CDN (recommended for web/mobile clients; pin to a release tag like `@v1.0.0` in production):

```text
https://cdn.jsdelivr.net/gh/wsyedr/quran-ayah-timestamps@main/data/reciters.json
https://cdn.jsdelivr.net/gh/wsyedr/quran-ayah-timestamps@main/data/reciters/mishari-rashid-al-afasy.json
```

### 2. Look Up an Ayah Timestamp & Reference Audio Link

#### Python

```python
import bisect, json, urllib.request

url = "https://raw.githubusercontent.com/wsyedr/quran-ayah-timestamps/main/data/reciters/mishari-rashid-al-afasy.json"
reciter = json.loads(urllib.request.urlopen(url).read())

baqarah = next(s for s in reciter["surahs"] if s["surah"] == 2)
ayah = 255  # Ayat al-Kursi
start_ms = baqarah["ayah_start_ms"][ayah - baqarah["first_ayah"]]
end_ms = baqarah["ayah_start_ms"][ayah - baqarah["first_ayah"] + 1]

print("MP3:", baqarah["audio_url"])
print(f"2:{ayah} -> {start_ms} ms .. {end_ms} ms")

# Reverse lookup: which ayah is playing at 100,000 ms?
idx = bisect.bisect_right(baqarah["ayah_start_ms"], 100_000) - 1
print("Ayah at 100s:", baqarah["first_ayah"] + idx)
```

#### JavaScript / TypeScript

```js
const res = await fetch(
  "https://cdn.jsdelivr.net/gh/wsyedr/quran-ayah-timestamps@main/data/reciters/mishari-rashid-al-afasy.json"
);
const reciter = await res.json();
const surah = reciter.surahs.find((s) => s.surah === 2);

const ayah = 255;
const startMs = surah.ayah_start_ms[ayah - surah.first_ayah];
console.log({ audioUrl: surah.audio_url, startMs });
```

See runnable examples in **[`examples/`](examples/README.md)** for **Python**, **JavaScript**, and **Swift**.

### 3. Export Combined Bundles (JSON, NDJSON, CSV)

Need a single-file bundle or flat table for Pandas, DuckDB, SQL, or ML pipelines? Use the zero-dependency exporter:

```bash
# Single compressed JSON containing all reciters
python3 scripts/export_bundle.py --format json --output dist/quran-ayah-timestamps.json.gz

# Flat CSV with one row per ayah (713,963 rows)
python3 scripts/export_bundle.py --format csv --output dist/ayah-timestamps.csv

# Export only Quranically's freshly MMS-aligned surahs as NDJSON
python3 scripts/export_bundle.py \
  --format ndjson \
  --granularity surah \
  --source quranically-mms-ctc \
  --output dist/quranically-mms-ctc.ndjson
```

---

## Repository Structure

```text
quran-ayah-timestamps/
├── data/
│   ├── reciters.json           # Master index of all 125 reciters + aggregate stats
│   ├── surahs.json             # Canonical metadata for all 114 surahs (Hafs ayah counts)
│   └── reciters/
│       └── <reciter-id>.json   # One clean JSON file per reciter (125 files)
├── schemas/
│   ├── reciters-index.schema.json
│   ├── reciter-timings.schema.json
│   └── surahs.schema.json
├── scripts/
│   ├── build_dataset.py        # Rebuilds data/ and CATALOG.md from Quranically catalog
│   ├── export_bundle.py        # Exports combined JSON, NDJSON, or CSV bundles
│   └── validate.py             # Validates integrity, monotonicity, URLs, and schemas
├── examples/
│   ├── python/lookup_ayah.py
│   ├── javascript/lookup_ayah.mjs
│   └── swift/AyahTimeline.swift
├── tests/
│   └── test_dataset.py
├── CATALOG.md                  # Full human-readable table of all 125 reciters
└── DATA_PROVENANCE.md          # Alignment methodology, upstream credits & edge-case notes
```

---

## Data Schema

Formal JSON Schema (Draft 2020-12) definitions live in [`schemas/`](schemas/).

### Per-Reciter File (`data/reciters/<reciter-id>.json`)

```json
{
  "$schema": "../../schemas/reciter-timings.schema.json",
  "schema_version": "1.0.0",
  "id": "abdul-basit-abdul-samad-murattal",
  "name": "Abdul Basit Abdul Samad",
  "style": "Murattal",
  "riwayah": "hafs",
  "riwayah_name": "Hafs 'an 'Asim",
  "verse_numbering": "hafs",
  "audio_base_url": "https://download.quranicaudio.com/qdc/abdul_baset/murattal/",
  "audio_host": "download.quranicaudio.com",
  "surah_count": 114,
  "timed_surah_count": 114,
  "complete_timed_surah_count": 114,
  "ayah_timestamp_count": 6236,
  "is_complete_quran": true,
  "timings_sources": ["qul-quranicaudio"],
  "surahs": [
    {
      "surah": 1,
      "file": "1.mp3",
      "audio_url": "https://download.quranicaudio.com/qdc/abdul_baset/murattal/1.mp3",
      "timings_source": "qul-quranicaudio",
      "timings_version": "v1",
      "timings_status": "complete",
      "first_ayah": 1,
      "ayah_count": 7,
      "matches_hafs_count": true,
      "ayah_start_ms": [0, 5977, 13440, 17915, 22329, 27368, 33663]
    }
  ]
}
```

### Key Field Guarantees

- **`audio_url`**: Canonical HTTPS link to the exact MP3 recording that `ayah_start_ms` aligns to (`audio_base_url + file`, with no duplicate path slashes).
- **`ayah_start_ms`**: Strictly increasing non-negative integers in **milliseconds** (`t[0] >= 0` and `t[i] < t[i + 1]`). Element `i` corresponds to 1-based ayah `first_ayah + i`.
  - For surahs beginning with a recited Basmalah (other than Surah Al-Fatihah), `ayah_start_ms[0]` marks the start of Ayah 1 (so seeking to `0` plays from the Basmalah, while seeking to `ayah_start_ms[0]` starts at Ayah 1).
- **`first_ayah`**: Usually `1` (or `2` on the 3 partial Maher Al-Muaqily surahs where upstream omitted ayah 1; `null` when `timings_status == "unavailable"`). Always index with `ayah - first_ayah` rather than hardcoding `ayah - 1`.
- **`timings_status`**:
  - `"complete"`: Full per-ayah coverage for the surah (`13,169` surahs).
  - `"partial"`: Per-ayah timestamps exist, with a documented upstream gap (`6` surahs; see `note`).
  - `"unavailable"`: Audio URL is present, but ayah-level timestamps are not yet available (`8` surahs; `ayah_start_ms` is `[]`).
- **`riwayah` vs. `verse_numbering`**:
  - `riwayah` is the spoken recitation tradition (`hafs`, `warsh`, `qalun`, `shubah`, `al-duri`, `al-bazzi`).
  - `verse_numbering` is the verse-counting scheme indexed by `ayah_start_ms`: `hafs` (Kufi, 6,236), `madani` (6,214, Ali al-Hudhayfi Qalun), or `makki` (6,220, Okasha Kameny Al-Bazzi).
  - `matches_hafs_count` is `true` iff `first_ayah == 1` and `ayah_count == surahs[surah].ayah_count_hafs`.

---

## Important Notes

1. **No audio files are hosted in this repository.** All `audio_url` fields are reference links to upstream public audio hosts (`mp3quran.net`, `download.quranicaudio.com`, and `audio-cdn.tarteel.ai`). Please respect those hosts' bandwidth and terms of service: avoid aggressive bulk scraping and cache audio responsibly in your apps.
2. **Automated forced-alignment accuracy.** The `5,317` surahs tagged `quranically-mms-ctc` were aligned using **Meta MMS CTC Forced Alignment** followed by **windowed Silero VAD** inter-verse pause refinement and strict monotonicity validation. While verified on diverse pilot surahs and live in Quranically, automated alignment can occasionally drift by a few hundred milliseconds on unusual pauses or non-Hafs recitations. Corrections via issues or pull requests are warmly welcomed!
3. **Full provenance & known edge cases** are documented in **[DATA_PROVENANCE.md](DATA_PROVENANCE.md)**.

---

## Validation & Tests

Zero external dependencies are required (Python 3.10+):

```bash
# Validate all 125 reciter files, URLs, index stats, and strict timestamp monotonicity
python3 scripts/validate.py

# Optional: also run full Draft 2020-12 JSON Schema validation (requires `pip install jsonschema`)
python3 scripts/validate.py --strict-schema

# Run unit tests
python3 -m unittest discover -s tests -v
```

---

## Contributing

Spotted a misaligned ayah, a broken reference MP3 URL, or want to contribute timestamps for a missing surah or new reciter?

- [Report a timestamp correction](https://github.com/wsyedr/quran-ayah-timestamps/issues/new?template=timestamp-correction.yml)
- [Report a broken audio link](https://github.com/wsyedr/quran-ayah-timestamps/issues/new?template=broken-audio-link.yml)
- [Request a reciter](https://github.com/wsyedr/quran-ayah-timestamps/issues/new?template=new-reciter-request.yml)
- Read **[CONTRIBUTING.md](CONTRIBUTING.md)** before opening a pull request.

---

## Licensing & Attribution

This repository uses dual licensing (standard best practice for open-source datasets):

- **Dataset (`data/`, `CATALOG.md`)**: Licensed under **[Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE)**.
- **Code, Schemas, and Examples (`scripts/`, `schemas/`, `examples/`, `tests/`)**: Licensed under the **[MIT License](LICENSE-CODE)**.

### Attribution

When using this dataset in an app, website, or research project, a brief credit such as the following satisfies CC BY 4.0:

> Ayah timestamps from [Quran Ayah Timestamps](https://github.com/wsyedr/quran-ayah-timestamps) by [Quranically](https://apps.apple.com/us/app/quranically/id6758282111) ([Sandala Labs](https://www.sandalalabs.com)), licensed under CC BY 4.0.

Note that upstream timestamps compiled from MP3Quran, QUL/QuranicAudio, and Tarteel carry their respective upstream attributions (see [DATA_PROVENANCE.md](DATA_PROVENANCE.md)), and all linked MP3 audio recordings remain hosted by and subject to their original providers.

### Citing This Dataset

GitHub natively supports [`CITATION.cff`](CITATION.cff) (click **"Cite this repository"** in the sidebar), or use:

```bibtex
@dataset{quranically_quran_ayah_timestamps_2026,
  author       = {WaleedSR and {Sandala Labs}},
  title        = {{Quran Ayah Timestamps: Open-Source Verse Boundaries and Reference Audio Links}},
  year         = {2026},
  version      = {1.0.0},
  publisher    = {GitHub},
  url          = {https://github.com/wsyedr/quran-ayah-timestamps}
}
```

---

<p align="center">
  Built with care for the Ummah by <a href="https://www.sandalalabs.com">Sandala Labs</a> · Try <a href="https://apps.apple.com/us/app/quranically/id6758282111">Quranically on the App Store</a>
</p>
