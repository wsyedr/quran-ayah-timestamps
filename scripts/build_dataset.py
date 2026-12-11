#!/usr/bin/env python3
"""
Build the normalized open-source Quran Ayah Timestamps dataset from a
Quranically master reciter catalog JSON.

Usage:
    python3 scripts/build_dataset.py \
        --source ../Quranically/Quranically/master_reciters_segmented_working.json
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
RECITERS_DIR = DATA_DIR / "reciters"
SURAHS_PATH = DATA_DIR / "surahs.json"
INDEX_PATH = DATA_DIR / "reciters.json"
CATALOG_MD_PATH = REPO_ROOT / "CATALOG.md"

SCHEMA_VERSION = "1.0.0"
DATASET_VERSION = "1.0.0"

RIWAYAH_DISPLAY = {
    "hafs": "Hafs 'an 'Asim",
    "warsh": "Warsh 'an Nafi'",
    "qalun": "Qalun 'an Nafi'",
    "shubah": "Shu'bah 'an 'Asim",
    "al-duri": "Al-Duri 'an Abi 'Amr",
    "al-bazzi": "Al-Bazzi 'an Ibn Kathir",
}

# Explicit riwayah overrides for URLs that do not encode riwayah in their path.
RIWAYAH_BY_HOST_PATH = {
    "cdn.mp3quran.net/audio/abdelmoujib-benkirane/r1/": "warsh",
    "cdn.mp3quran.net/audio/okasha-kameny/r2/": "al-bazzi",
}

# Upstream Tarteel source omits ayah 1 for Maher Al-Muaqily in these surahs.
MAHER_TARTEEL_MISSING_FIRST_AYAH = {55, 69, 100}

# Known upstream MP3Quran recordings with native non-Hafs verse numbering.
NATIVE_VERSE_NUMBERING = {
    "server9.mp3quran.net/huthifi_qalon/": "madani",
    "cdn.mp3quran.net/audio/okasha-kameny/r2/": "makki",
}


def normalize_base_url(raw_url: str) -> str:
    """Normalize an HTTPS base URL, collapsing duplicate path slashes."""
    parts = urlsplit(raw_url.strip())
    if parts.scheme != "https" or not parts.netloc:
        raise ValueError(f"Expected HTTPS base URL, got: {raw_url!r}")
    clean_path = re.sub(r"/{2,}", "/", parts.path)
    if not clean_path.endswith("/"):
        clean_path += "/"
    return urlunsplit((parts.scheme, parts.netloc, clean_path, "", ""))


def host_path_key(base_url: str) -> str:
    parts = urlsplit(base_url)
    return f"{parts.netloc}{parts.path}"


def infer_riwayah(base_url: str) -> str:
    key = host_path_key(base_url)
    if key in RIWAYAH_BY_HOST_PATH:
        return RIWAYAH_BY_HOST_PATH[key]
    lower = base_url.lower()
    if "warsh" in lower:
        return "warsh"
    if "qalon" in lower or "qalun" in lower:
        return "qalun"
    if "sho-bah" in lower or "shubah" in lower:
        return "shubah"
    if "aldori" in lower or "duri" in lower:
        return "al-duri"
    if "albizi" in lower or "bazzi" in lower:
        return "al-bazzi"
    return "hafs"


def infer_style(name: str, raw_style: str | None) -> str | None:
    if raw_style:
        return raw_style
    lower = name.lower()
    if "(mujawwad)" in lower:
        return "Mujawwad"
    if "(murattal)" in lower:
        return "Murattal"
    if "(muallim)" in lower:
        return "Muallim"
    return None


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def base_person_slug(name: str) -> str:
    stripped = re.sub(r"\s*\([^)]*\)", "", name)
    return slugify(stripped)


def assign_reciter_id(reciter: dict, shared_base_slugs: set[str]) -> str:
    name = reciter["reciter_name"]
    base = base_person_slug(name)
    style = infer_style(name, reciter.get("style"))
    base_url = normalize_base_url(reciter["base_url"])
    host = urlsplit(base_url).netloc

    if base in shared_base_slugs:
        if style:
            return f"{base}-{slugify(style)}"
        if "quranicaudio" in host:
            return f"{base}-quranicaudio"
        if "mp3quran" in host:
            return f"{base}-mp3quran"
        if "tarteel" in host:
            return f"{base}-tarteel"
        return f"{base}-{slugify(host.split('.')[0])}"

    return slugify(name)


def classify_source(raw_version: str | None, host: str) -> tuple[str | None, str | None]:
    if not raw_version or raw_version == "manual_v1":
        return None, None
    if raw_version == "mms_ctc_v1":
        return "quranically-mms-ctc", raw_version
    if raw_version.startswith("mp3quran"):
        return "mp3quran", raw_version
    if raw_version == "v1":
        if "tarteel" in host:
            return "tarteel", raw_version
        if "quranicaudio" in host:
            return "qul-quranicaudio", raw_version
    raise ValueError(f"Unrecognized timings_version={raw_version!r} for host={host!r}")


def format_reciter_json(doc: dict) -> str:
    """Pretty-print reciter JSON while keeping ayah_start_ms compact on one line."""
    raw = json.dumps(doc, indent=2, ensure_ascii=False)
    compact = re.sub(
        r'"ayah_start_ms": \[\n(?:\s+\d+,?\n)+\s+\]',
        lambda m: '"ayah_start_ms": ['
        + ", ".join(re.findall(r"\d+", m.group(0)))
        + "]",
        raw,
    )
    return compact + "\n"


def render_catalog_markdown(index_doc: dict) -> str:
    stats = index_doc["stats"]
    lines = [
        "# Reciter Catalog",
        "",
        "Complete index of all reciters in the **Quran Ayah Timestamps** dataset, "
        "curated and maintained by [Quranically](https://apps.apple.com/us/app/quranically/id6758282111) "
        "([Sandala Labs](https://www.sandalalabs.com)).",
        "",
        f"- **Reciters:** {stats['reciters']} ({stats['complete_quran_reciters']} complete 114-surah recordings)",
        f"- **Surah recordings:** {stats['surah_entries']:,} ({stats['timed_surahs']:,} with ayah timestamps; "
        f"{stats['complete_timed_surahs']:,} complete, {stats['partial_timed_surahs']} partial, "
        f"{stats['unavailable_timed_surahs']} unavailable)",
        f"- **Total ayah timestamps:** {stats['total_ayah_timestamps']:,}",
        "",
        "## Reciters",
        "",
        "| # | Reciter | Style | Riwayah | Verse Count | Surahs (Timed / Total) | Timing Sources | Audio Host | JSON |",
        "| ---: | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |",
    ]

    for idx, rec in enumerate(index_doc["reciters"], start=1):
        style = rec["style"] or "-"
        sources = ", ".join(f"`{s}`" for s in rec["timings_sources"]) or "-"
        coverage = f"{rec['timed_surah_count']} / {rec['surah_count']}"
        link = f"[`{rec['id']}.json`]({rec['file']})"
        lines.append(
            f"| {idx} | {rec['name']} | {style} | {rec['riwayah_name']} | "
            f"`{rec['verse_numbering']}` | {coverage} | {sources} | "
            f"`{rec['audio_host']}` | {link} |"
        )

    lines.append("")
    lines.append(
        "> This file is auto-generated by `scripts/build_dataset.py`. "
        "Do not edit manually."
    )
    lines.append("")
    return "\n".join(lines)


def build_dataset(source_path: Path, generated_date: str | None = None) -> dict:
    surahs_doc = json.loads(SURAHS_PATH.read_text(encoding="utf-8"))
    hafs_counts = {s["surah"]: s["ayah_count_hafs"] for s in surahs_doc["surahs"]}

    raw_catalog = json.loads(source_path.read_text(encoding="utf-8"))
    base_slug_counts = Counter(base_person_slug(r["reciter_name"]) for r in raw_catalog)
    shared_base_slugs = {k for k, v in base_slug_counts.items() if v > 1}

    RECITERS_DIR.mkdir(parents=True, exist_ok=True)
    written_files: set[Path] = set()

    reciter_entries = []
    seen_ids: set[str] = set()
    source_surah_counts: Counter[str] = Counter()
    total_surah_entries = 0
    total_timed_surahs = 0
    total_complete_timed = 0
    total_partial_timed = 0
    total_unavailable_timed = 0
    total_ayah_timestamps = 0

    for raw_rec in raw_catalog:
        rec_id = assign_reciter_id(raw_rec, shared_base_slugs)
        if rec_id in seen_ids:
            raise ValueError(f"Duplicate reciter id generated: {rec_id}")
        seen_ids.add(rec_id)

        name = raw_rec["reciter_name"].strip()
        style = infer_style(name, raw_rec.get("style"))
        base_url = normalize_base_url(raw_rec["base_url"])
        host = urlsplit(base_url).netloc
        hp_key = host_path_key(base_url)
        riwayah = infer_riwayah(base_url)
        riwayah_name = RIWAYAH_DISPLAY[riwayah]
        verse_numbering = NATIVE_VERSE_NUMBERING.get(hp_key, "hafs")

        surahs_out = []
        rec_sources: set[str] = set()
        rec_timed = 0
        rec_complete = 0
        rec_ayah_total = 0

        for raw_s in sorted(raw_rec["surahs"], key=lambda item: int(item["surah"])):
            surah_num = int(raw_s["surah"])
            filename = raw_s["file"].strip()
            audio_url = base_url + filename
            raw_version = raw_s.get("timings_version")
            raw_starts = raw_s.get("ayah_start_ms") or []
            hafs_expected = hafs_counts[surah_num]

            timings_source, timings_version = classify_source(raw_version, host)
            note: str | None = None

            if raw_version == "manual_v1":
                starts: list[int] = []
                status = "unavailable"
                first_ayah: int | None = None
                note = (
                    "Coarse non-ayah checkpoints omitted; ayah-level timestamps "
                    "are not yet available for this recording."
                )
            elif not raw_starts:
                starts = []
                status = "unavailable"
                first_ayah = None
                note = "Ayah-level timestamps are not yet available for this recording."
            else:
                starts = [int(ms) for ms in raw_starts]
                if starts[0] < 0 or any(a >= b for a, b in zip(starts, starts[1:])):
                    raise ValueError(
                        f"Non-monotonic timestamps in {rec_id} surah {surah_num}"
                    )

                is_maher_tarteel = (
                    "tarteel" in host
                    and "maher-al-muaiqly" in base_url
                    and surah_num in MAHER_TARTEEL_MISSING_FIRST_AYAH
                )
                if is_maher_tarteel:
                    first_ayah = 2
                    status = "partial"
                    note = (
                        "Starts at ayah 2; ayah 1 timestamp is omitted in the "
                        "upstream Tarteel source."
                    )
                elif verse_numbering != "hafs":
                    first_ayah = 1
                    status = "complete"
                elif len(starts) == hafs_expected:
                    first_ayah = 1
                    status = "complete"
                else:
                    first_ayah = 1
                    status = "partial"
                    note = (
                        f"Upstream {timings_source} timing array has {len(starts)} "
                        f"entries vs {hafs_expected} canonical Hafs ayahs."
                    )

            matches_hafs = (
                status != "unavailable"
                and first_ayah == 1
                and len(starts) == hafs_expected
            )

            entry = {
                "surah": surah_num,
                "file": filename,
                "audio_url": audio_url,
                "timings_source": timings_source,
                "timings_version": timings_version,
                "timings_status": status,
                "first_ayah": first_ayah,
                "ayah_count": len(starts),
                "matches_hafs_count": matches_hafs,
                "ayah_start_ms": starts,
            }
            if note:
                entry["note"] = note

            surahs_out.append(entry)
            total_surah_entries += 1
            if status == "unavailable":
                total_unavailable_timed += 1
            else:
                rec_timed += 1
                total_timed_surahs += 1
                rec_ayah_total += len(starts)
                total_ayah_timestamps += len(starts)
                assert timings_source is not None
                rec_sources.add(timings_source)
                source_surah_counts[timings_source] += 1
                if status == "complete":
                    rec_complete += 1
                    total_complete_timed += 1
                else:
                    total_partial_timed += 1

        sorted_sources = sorted(rec_sources)
        is_complete_quran = len(surahs_out) == 114

        reciter_doc = {
            "$schema": "../../schemas/reciter-timings.schema.json",
            "schema_version": SCHEMA_VERSION,
            "id": rec_id,
            "name": name,
            "style": style,
            "riwayah": riwayah,
            "riwayah_name": riwayah_name,
            "verse_numbering": verse_numbering,
            "audio_base_url": base_url,
            "audio_host": host,
            "surah_count": len(surahs_out),
            "timed_surah_count": rec_timed,
            "complete_timed_surah_count": rec_complete,
            "ayah_timestamp_count": rec_ayah_total,
            "is_complete_quran": is_complete_quran,
            "timings_sources": sorted_sources,
            "surahs": surahs_out,
        }

        rel_file = f"data/reciters/{rec_id}.json"
        out_path = REPO_ROOT / rel_file
        out_path.write_text(
            format_reciter_json(reciter_doc), encoding="utf-8"
        )
        written_files.add(out_path)

        reciter_entries.append(
            {
                "id": rec_id,
                "name": name,
                "style": style,
                "riwayah": riwayah,
                "riwayah_name": riwayah_name,
                "verse_numbering": verse_numbering,
                "audio_base_url": base_url,
                "audio_host": host,
                "surah_count": len(surahs_out),
                "timed_surah_count": rec_timed,
                "complete_timed_surah_count": rec_complete,
                "ayah_timestamp_count": rec_ayah_total,
                "is_complete_quran": is_complete_quran,
                "timings_sources": sorted_sources,
                "file": rel_file,
            }
        )

    reciter_entries.sort(key=lambda r: r["id"])

    # Remove only stale files that are no longer part of the catalog.
    for existing in RECITERS_DIR.glob("*.json"):
        if existing not in written_files:
            existing.unlink()

    index_doc = {
        "$schema": "../schemas/reciters-index.schema.json",
        "schema_version": SCHEMA_VERSION,
        "dataset_version": DATASET_VERSION,
        "generated_at": generated_date or date.today().isoformat(),
        "project": {
            "name": "Quran Ayah Timestamps",
            "maintainer": "Quranically (Sandala Labs)",
            "app_store_url": "https://apps.apple.com/us/app/quranically/id6758282111",
            "website_url": "https://www.sandalalabs.com",
            "repository_url": "https://github.com/wsyedr/quran-ayah-timestamps",
            "license": "CC-BY-4.0",
        },
        "stats": {
            "reciters": len(reciter_entries),
            "complete_quran_reciters": sum(
                1 for r in reciter_entries if r["is_complete_quran"]
            ),
            "surah_entries": total_surah_entries,
            "timed_surahs": total_timed_surahs,
            "complete_timed_surahs": total_complete_timed,
            "partial_timed_surahs": total_partial_timed,
            "unavailable_timed_surahs": total_unavailable_timed,
            "total_ayah_timestamps": total_ayah_timestamps,
            "by_timings_source": dict(
                sorted(source_surah_counts.items(), key=lambda kv: (-kv[1], kv[0]))
            ),
        },
        "reciters": reciter_entries,
    }

    INDEX_PATH.write_text(
        json.dumps(index_doc, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    CATALOG_MD_PATH.write_text(
        render_catalog_markdown(index_doc), encoding="utf-8"
    )
    return index_doc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        required=True,
        help="Path to Quranically master_reciters_segmented_working.json",
    )
    parser.add_argument(
        "--date",
        default=None,
        help="Override generated_at date (YYYY-MM-DD); defaults to today",
    )
    args = parser.parse_args()
    index_doc = build_dataset(args.source, generated_date=args.date)
    stats = index_doc["stats"]
    print(
        f"Built dataset: {stats['reciters']} reciters, "
        f"{stats['timed_surahs']:,}/{stats['surah_entries']:,} timed surahs, "
        f"{stats['total_ayah_timestamps']:,} ayah timestamps."
    )


if __name__ == "__main__":
    main()
