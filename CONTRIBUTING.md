# Contributing to Quran Ayah Timestamps

Thank you for helping improve open-source Quran recitation timing data! Every fix or addition benefits [Quranically](https://apps.apple.com/us/app/quranically/id6758282111) and every other app, website, or research project using this dataset.

---

## Ways to Contribute

1. **Report a misaligned ayah boundary:** Use the [Timestamp Correction issue template](https://github.com/wsyedr/quran-ayah-timestamps/issues/new?template=timestamp-correction.yml). Include the reciter `id`, `surah:ayah`, current timestamp (`ms`), and the verified corrected timestamp (`ms`).
2. **Report a dead or moved MP3 URL:** Use the [Broken Audio Link issue template](https://github.com/wsyedr/quran-ayah-timestamps/issues/new?template=broken-audio-link.yml).
3. **Submit corrected timestamps via Pull Request:** Edit the reciter's JSON file in `data/reciters/<reciter-id>.json`, verify monotonicity and formatting, and run the validator.
4. **Fill in the 8 unavailable or 6 partial surahs:** Contributions that complete missing surahs (e.g., `khalid-alsharekh` S2, `saleh-alquraishi` S83, `maher-al-muaqily` S55/69/100 ayah 1, or `ahmad-deban` / `khalid-mohammadi` long surahs) are especially welcome!
5. **Add a new reciter:** Open a [New Reciter Request](https://github.com/wsyedr/quran-ayah-timestamps/issues/new?template=new-reciter-request.yml) first so we can confirm the public HTTPS audio host and riwayah metadata.

---

## Guidelines for Data Pull Requests

### 1. Never Commit Audio Files
This repository stores **only metadata, timestamps, and HTTPS reference audio URLs**. Never commit `.mp3`, `.wav`, or other audio binaries.

### 2. Preserve Schema & Formatting Conventions
- All timestamps are non-negative integers in **milliseconds** (`int`, not floats).
- Every `ayah_start_ms` array must be strictly increasing (`t[0] >= 0` and `t[i] < t[i + 1]`).
- Keep `"ayah_start_ms": [...]` formatted on a **single compact line** per surah so diffs remain readable.
- Keep `data/reciters.json` summary counts (`timed_surah_count`, `ayah_timestamp_count`, `stats.*`) and `CATALOG.md` in sync whenever surah counts or coverage change.
- Always document the provenance (`timings_source` and `timings_version`) of any new or replaced timestamps.

### 3. Validate Locally Before Opening a PR

Run the validator and unit test suite (Python 3.10+, zero external dependencies required):

```bash
python3 scripts/validate.py
python3 -m unittest discover -s tests -v
```

If you have `jsonschema` installed, also run strict JSON Schema validation:

```bash
python3 scripts/validate.py --strict-schema
```

All pull requests are automatically checked by GitHub Actions (`.github/workflows/validate.yml`).

---

## Licensing of Contributions

By submitting a pull request, you agree that:
- Your dataset contributions (`data/`, `CATALOG.md`) are licensed under **CC BY 4.0** ([LICENSE](LICENSE)), and you have the right to contribute them.
- Your code, schema, and documentation contributions (`scripts/`, `schemas/`, `examples/`, `tests/`) are licensed under the **MIT License** ([LICENSE-CODE](LICENSE-CODE)).
