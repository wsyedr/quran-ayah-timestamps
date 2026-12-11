#!/usr/bin/env python3
"""
Validate the Quran Ayah Timestamps dataset for structural integrity,
schema conformance, monotonic timestamps, URL normalization, and exact index counts.

Usage:
    python3 scripts/validate.py
    python3 scripts/validate.py --strict-schema   # Also validates via jsonschema if installed
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
RECITERS_DIR = DATA_DIR / "reciters"
SCHEMAS_DIR = REPO_ROOT / "schemas"
SURAHS_PATH = DATA_DIR / "surahs.json"
INDEX_PATH = DATA_DIR / "reciters.json"

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FILE_RE = re.compile(r"^\d{1,3}\.mp3$")
VALID_RIWAYAT = {"hafs", "warsh", "qalun", "shubah", "al-duri", "al-bazzi"}
VALID_NUMBERING = {"hafs", "madani", "makki"}
VALID_STYLES = {None, "Murattal", "Mujawwad", "Muallim", "Taraweeh"}
VALID_SOURCES = {"quranically-mms-ctc", "mp3quran", "qul-quranicaudio", "tarteel"}
VALID_STATUSES = {"complete", "partial", "unavailable"}


def validate_url(url: str, require_trailing_slash: bool = False) -> list[str]:
    errs = []
    parts = urlsplit(url)
    if parts.scheme != "https":
        errs.append(f"URL must use https: {url}")
    if not parts.netloc:
        errs.append(f"URL missing host: {url}")
    if "//" in parts.path:
        errs.append(f"URL path contains duplicate slash: {url}")
    if require_trailing_slash and not parts.path.endswith("/"):
        errs.append(f"Base URL must end with '/': {url}")
    if parts.query or parts.fragment:
        errs.append(f"Unexpected query/fragment in canonical audio URL: {url}")
    return errs


def validate_dataset(repo_root: Path = REPO_ROOT, strict_schema: bool = False) -> list[str]:
    errors: list[str] = []
    data_dir = repo_root / "data"
    reciters_dir = data_dir / "reciters"
    surahs_path = data_dir / "surahs.json"
    index_path = data_dir / "reciters.json"
    schemas_dir = repo_root / "schemas"

    # 1. Validate surahs.json
    surahs_doc = json.loads(surahs_path.read_text(encoding="utf-8"))
    surahs = surahs_doc.get("surahs", [])
    if len(surahs) != 114:
        errors.append(f"surahs.json: expected 114 surahs, got {len(surahs)}")
    hafs_counts: dict[int, int] = {}
    for expected_num, entry in enumerate(surahs, start=1):
        if entry.get("surah") != expected_num:
            errors.append(f"surahs.json: expected surah {expected_num}, got {entry.get('surah')}")
        count = entry.get("ayah_count_hafs")
        if not isinstance(count, int) or count <= 0:
            errors.append(f"surahs.json: invalid ayah_count_hafs for surah {expected_num}: {count}")
        else:
            hafs_counts[expected_num] = count
    if sum(hafs_counts.values()) != 6236:
        errors.append(f"surahs.json: total Hafs ayahs is {sum(hafs_counts.values())}, expected 6236")

    # 2. Optional JSON Schema validation
    jsonschema_validators = {}
    if strict_schema:
        try:
            import jsonschema  # type: ignore

            for name in ("surahs", "reciters-index", "reciter-timings"):
                schema = json.loads((schemas_dir / f"{name}.schema.json").read_text(encoding="utf-8"))
                jsonschema_validators[name] = jsonschema.Draft202012Validator(schema)
            for err in jsonschema_validators["surahs"].iter_errors(surahs_doc):
                errors.append(f"surahs.json schema: {err.message}")
        except ImportError:
            errors.append("--strict-schema requested, but 'jsonschema' package is not installed")

    # 3. Validate reciters.json index
    index_doc = json.loads(index_path.read_text(encoding="utf-8"))
    if "reciters-index" in jsonschema_validators:
        for err in jsonschema_validators["reciters-index"].iter_errors(index_doc):
            errors.append(f"reciters.json schema: {err.message}")

    index_reciters = index_doc.get("reciters", [])
    index_ids = [r["id"] for r in index_reciters]
    if index_ids != sorted(index_ids):
        errors.append("reciters.json: reciters list must be sorted alphabetically by id")
    if len(set(index_ids)) != len(index_ids):
        errors.append("reciters.json: duplicate reciter IDs found")

    disk_files = {p.name for p in reciters_dir.glob("*.json")}
    expected_files = {f"{rid}.json" for rid in index_ids}
    if disk_files != expected_files:
        extra = sorted(disk_files - expected_files)
        missing = sorted(expected_files - disk_files)
        if extra:
            errors.append(f"Orphan files in data/reciters/: {extra}")
        if missing:
            errors.append(f"Missing files in data/reciters/: {missing}")

    # 4. Validate every reciter file and recompute aggregate statistics
    agg_surah_entries = 0
    agg_timed = 0
    agg_complete = 0
    agg_partial = 0
    agg_unavailable = 0
    agg_ayahs = 0
    agg_complete_quran = 0
    agg_by_source: Counter[str] = Counter()

    for meta in index_reciters:
        rid = meta["id"]
        if not SLUG_RE.match(rid):
            errors.append(f"{rid}: invalid slug format")
        rec_path = repo_root / meta["file"]
        if not rec_path.exists():
            errors.append(f"{rid}: referenced file missing: {meta['file']}")
            continue

        rec = json.loads(rec_path.read_text(encoding="utf-8"))
        if "reciter-timings" in jsonschema_validators:
            for err in jsonschema_validators["reciter-timings"].iter_errors(rec):
                errors.append(f"{rid}.json schema: {err.message}")

        # Verify header fields match index metadata
        shared_fields = (
            "id",
            "name",
            "style",
            "riwayah",
            "riwayah_name",
            "verse_numbering",
            "audio_base_url",
            "audio_host",
            "surah_count",
            "timed_surah_count",
            "complete_timed_surah_count",
            "ayah_timestamp_count",
            "is_complete_quran",
            "timings_sources",
        )
        for field in shared_fields:
            if rec.get(field) != meta.get(field):
                errors.append(
                    f"{rid}: mismatch between reciters.json and {meta['file']} on '{field}'"
                )

        if rec.get("style") not in VALID_STYLES:
            errors.append(f"{rid}: unexpected style {rec.get('style')!r}")
        if rec.get("riwayah") not in VALID_RIWAYAT:
            errors.append(f"{rid}: unexpected riwayah {rec.get('riwayah')!r}")
        if rec.get("verse_numbering") not in VALID_NUMBERING:
            errors.append(f"{rid}: unexpected verse_numbering {rec.get('verse_numbering')!r}")

        base_url = rec["audio_base_url"]
        for uerr in validate_url(base_url, require_trailing_slash=True):
            errors.append(f"{rid}: {uerr}")
        if urlsplit(base_url).netloc != rec["audio_host"]:
            errors.append(f"{rid}: audio_host does not match audio_base_url")

        surahs_list = rec.get("surahs", [])
        surah_nums = [s["surah"] for s in surahs_list]
        if surah_nums != sorted(surah_nums) or len(set(surah_nums)) != len(surah_nums):
            errors.append(f"{rid}: surahs must be strictly sorted and unique")

        rec_timed = 0
        rec_complete = 0
        rec_ayahs = 0
        rec_sources: set[str] = set()

        for s in surahs_list:
            snum = s["surah"]
            if not (1 <= snum <= 114):
                errors.append(f"{rid} surah {snum}: out of range 1..114")
                continue

            if not FILE_RE.match(s["file"]):
                errors.append(f"{rid} surah {snum}: invalid filename {s['file']!r}")
            expected_audio_url = base_url + s["file"]
            if s["audio_url"] != expected_audio_url:
                errors.append(
                    f"{rid} surah {snum}: audio_url {s['audio_url']!r} != {expected_audio_url!r}"
                )
            for uerr in validate_url(s["audio_url"]):
                errors.append(f"{rid} surah {snum}: {uerr}")

            status = s["timings_status"]
            if status not in VALID_STATUSES:
                errors.append(f"{rid} surah {snum}: invalid timings_status {status!r}")
                continue

            starts = s["ayah_start_ms"]
            if not isinstance(starts, list) or not all(
                isinstance(x, int) and not isinstance(x, bool) for x in starts
            ):
                errors.append(f"{rid} surah {snum}: ayah_start_ms must be a list of integers")
                continue

            if s["ayah_count"] != len(starts):
                errors.append(
                    f"{rid} surah {snum}: ayah_count={s['ayah_count']} != len(ayah_start_ms)={len(starts)}"
                )

            agg_surah_entries += 1
            if status == "unavailable":
                agg_unavailable += 1
                if starts:
                    errors.append(f"{rid} surah {snum}: unavailable surah must have empty ayah_start_ms")
                if s["first_ayah"] is not None or s["timings_source"] is not None:
                    errors.append(f"{rid} surah {snum}: unavailable surah must have null first_ayah/source")
                if s["matches_hafs_count"]:
                    errors.append(f"{rid} surah {snum}: unavailable surah cannot match Hafs count")
            else:
                if not starts:
                    errors.append(f"{rid} surah {snum}: timed surah has empty ayah_start_ms")
                    continue
                if starts[0] < 0:
                    errors.append(f"{rid} surah {snum}: negative initial timestamp {starts[0]}")
                for idx, (a, b) in enumerate(zip(starts, starts[1:]), start=1):
                    if a >= b:
                        errors.append(
                            f"{rid} surah {snum}: non-monotonic timestamps at index {idx}: {a} >= {b}"
                        )
                        break

                src = s["timings_source"]
                if src not in VALID_SOURCES:
                    errors.append(f"{rid} surah {snum}: invalid timings_source {src!r}")
                if not isinstance(s["first_ayah"], int) or s["first_ayah"] < 1:
                    errors.append(f"{rid} surah {snum}: invalid first_ayah {s['first_ayah']!r}")

                expected_matches_hafs = (
                    s["first_ayah"] == 1 and len(starts) == hafs_counts[snum]
                )
                if s["matches_hafs_count"] != expected_matches_hafs:
                    errors.append(
                        f"{rid} surah {snum}: matches_hafs_count={s['matches_hafs_count']} "
                        f"but expected {expected_matches_hafs}"
                    )

                rec_timed += 1
                rec_ayahs += len(starts)
                agg_timed += 1
                agg_ayahs += len(starts)
                if src:
                    rec_sources.add(src)
                    agg_by_source[src] += 1
                if status == "complete":
                    rec_complete += 1
                    agg_complete += 1
                else:
                    agg_partial += 1

        if rec["surah_count"] != len(surahs_list):
            errors.append(f"{rid}: surah_count mismatch")
        if rec["timed_surah_count"] != rec_timed:
            errors.append(f"{rid}: timed_surah_count mismatch")
        if rec["complete_timed_surah_count"] != rec_complete:
            errors.append(f"{rid}: complete_timed_surah_count mismatch")
        if rec["ayah_timestamp_count"] != rec_ayahs:
            errors.append(f"{rid}: ayah_timestamp_count mismatch")
        if rec["is_complete_quran"] != (len(surahs_list) == 114):
            errors.append(f"{rid}: is_complete_quran mismatch")
        if rec["timings_sources"] != sorted(rec_sources):
            errors.append(f"{rid}: timings_sources mismatch")
        if rec["is_complete_quran"]:
            agg_complete_quran += 1

    # 5. Verify aggregate stats in reciters.json
    stats = index_doc.get("stats", {})
    expected_stats = {
        "reciters": len(index_reciters),
        "complete_quran_reciters": agg_complete_quran,
        "surah_entries": agg_surah_entries,
        "timed_surahs": agg_timed,
        "complete_timed_surahs": agg_complete,
        "partial_timed_surahs": agg_partial,
        "unavailable_timed_surahs": agg_unavailable,
        "total_ayah_timestamps": agg_ayahs,
        "by_timings_source": dict(agg_by_source),
    }
    for key, expected_val in expected_stats.items():
        if stats.get(key) != expected_val:
            errors.append(
                f"reciters.json stats.{key}: got {stats.get(key)!r}, expected {expected_val!r}"
            )

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--strict-schema",
        action="store_true",
        help="Additionally validate all JSON files against JSON Schema Draft 2020-12",
    )
    args = parser.parse_args()

    errors = validate_dataset(REPO_ROOT, strict_schema=args.strict_schema)
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors[:50]:
            print(f"  - {err}", file=sys.stderr)
        if len(errors) > 50:
            print(f"  ... and {len(errors) - 50} more", file=sys.stderr)
        sys.exit(1)

    index_doc = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    s = index_doc["stats"]
    print(
        f"VALIDATION PASSED: {s['reciters']} reciters | "
        f"{s['timed_surahs']:,}/{s['surah_entries']:,} timed surahs | "
        f"{s['total_ayah_timestamps']:,} monotonic ayah timestamps."
    )


if __name__ == "__main__":
    main()
