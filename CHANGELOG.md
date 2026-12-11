# Changelog

All notable changes to the **Quran Ayah Timestamps** dataset and schema will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html) for schema compatibility.

## [1.0.0] - 2026-12-11

### Added
- Initial open-source release extracted and normalized from the **Quranically** catalog:
  - **125 reciters** (`102` complete 114-surah recordings) across 6 riwayat (`Hafs`, `Warsh`, `Qalun`, `Shu'bah`, `Al-Duri`, `Al-Bazzi`).
  - **13,183 surah recordings** with canonical HTTPS reference MP3 links (`audio_url`).
  - **13,175 timed surahs** (`13,169` complete, `6` partial) totaling **713,963 strictly monotonic ayah start timestamps**:
    - `5,317` surahs freshly aligned by Quranically (`quranically-mms-ctc` via Meta MMS CTC + windowed Silero VAD).
    - `4,666` surahs unified from `mp3quran`.
    - `2,964` surahs unified from `qul-quranicaudio`.
    - `228` surahs unified from `tarteel`.
- Per-reciter JSON files (`data/reciters/<id>.json`), master catalog index (`data/reciters.json`), and canonical 114-surah reference metadata (`data/surahs.json`).
- Formal JSON Schema (Draft 2020-12) definitions in `schemas/`.
- Reproducible build, export (`json`, `ndjson`, `csv`, `.gz`), and validation tooling in `scripts/` plus unit tests in `tests/`.
- Dependency-free usage examples in Python, JavaScript (ESM), and Swift.
- Auto-generated searchable reciter directory (`CATALOG.md`) and transparent provenance documentation (`DATA_PROVENANCE.md`).
