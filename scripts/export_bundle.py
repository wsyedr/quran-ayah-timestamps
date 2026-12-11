#!/usr/bin/env python3
"""
Export the per-reciter dataset into combined release formats:
  - json      Single combined JSON file (optionally gzipped)
  - ndjson    One JSON object per surah (or per ayah with --granularity ayah)
  - csv       Flat CSV with one row per ayah (ideal for Pandas, SQL, or R)

Examples:
    python3 scripts/export_bundle.py --format json --output dist/quran-ayah-timestamps.json.gz
    python3 scripts/export_bundle.py --format ndjson --granularity surah --output dist/surahs.ndjson
    python3 scripts/export_bundle.py --format csv --output dist/ayah-timestamps.csv
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, TextIO

REPO_ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = REPO_ROOT / "data" / "reciters.json"


@contextmanager
def open_output(path: Path) -> Iterator[TextIO]:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".gz":
        with gzip.open(path, "wt", encoding="utf-8", newline="") as handle:
            yield handle
    else:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            yield handle


def load_all_reciters(
    sources_filter: set[str] | None = None,
    only_complete_surahs: bool = False,
) -> tuple[dict, list[dict]]:
    index_doc = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    reciters = []
    for meta in index_doc["reciters"]:
        rec_doc = json.loads((REPO_ROOT / meta["file"]).read_text(encoding="utf-8"))
        surahs = []
        for s in rec_doc["surahs"]:
            if only_complete_surahs and s["timings_status"] != "complete":
                continue
            if sources_filter and s["timings_source"] not in sources_filter:
                continue
            surahs.append(s)
        if not surahs:
            continue
        rec_copy = dict(rec_doc)
        rec_copy.pop("$schema", None)
        rec_copy["surahs"] = surahs
        reciters.append(rec_copy)
    return index_doc, reciters


def export_json(
    output_path: Path,
    index_doc: dict,
    reciters: list[dict],
) -> int:
    bundle = {
        "schema_version": index_doc["schema_version"],
        "dataset_version": index_doc["dataset_version"],
        "generated_at": index_doc["generated_at"],
        "project": index_doc["project"],
        "reciters": reciters,
    }
    with open_output(output_path) as out:
        json.dump(bundle, out, ensure_ascii=False, separators=(",", ":"))
        out.write("\n")
    return len(reciters)


def export_ndjson(
    output_path: Path,
    reciters: list[dict],
    granularity: str,
) -> int:
    rows = 0
    with open_output(output_path) as out:
        for rec in reciters:
            for s in rec["surahs"]:
                if granularity == "surah":
                    row = {
                        "reciter_id": rec["id"],
                        "reciter_name": rec["name"],
                        "style": rec["style"],
                        "riwayah": rec["riwayah"],
                        "verse_numbering": rec["verse_numbering"],
                        **s,
                    }
                    out.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                    rows += 1
                else:
                    first_ayah = s["first_ayah"]
                    if first_ayah is None:
                        continue
                    for offset, start_ms in enumerate(s["ayah_start_ms"]):
                        row = {
                            "reciter_id": rec["id"],
                            "reciter_name": rec["name"],
                            "riwayah": rec["riwayah"],
                            "verse_numbering": rec["verse_numbering"],
                            "surah": s["surah"],
                            "ayah": first_ayah + offset,
                            "start_ms": start_ms,
                            "audio_url": s["audio_url"],
                            "timings_source": s["timings_source"],
                            "timings_version": s["timings_version"],
                        }
                        out.write(
                            json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
                        )
                        rows += 1
    return rows


def export_csv(output_path: Path, reciters: list[dict]) -> int:
    fieldnames = [
        "reciter_id",
        "reciter_name",
        "style",
        "riwayah",
        "verse_numbering",
        "surah",
        "ayah",
        "start_ms",
        "audio_url",
        "timings_source",
        "timings_version",
        "timings_status",
    ]
    rows = 0
    with open_output(output_path) as out:
        writer = csv.DictWriter(out, fieldnames=fieldnames)
        writer.writeheader()
        for rec in reciters:
            for s in rec["surahs"]:
                first_ayah = s["first_ayah"]
                if first_ayah is None:
                    continue
                for offset, start_ms in enumerate(s["ayah_start_ms"]):
                    writer.writerow(
                        {
                            "reciter_id": rec["id"],
                            "reciter_name": rec["name"],
                            "style": rec["style"] or "",
                            "riwayah": rec["riwayah"],
                            "verse_numbering": rec["verse_numbering"],
                            "surah": s["surah"],
                            "ayah": first_ayah + offset,
                            "start_ms": start_ms,
                            "audio_url": s["audio_url"],
                            "timings_source": s["timings_source"] or "",
                            "timings_version": s["timings_version"] or "",
                            "timings_status": s["timings_status"],
                        }
                    )
                    rows += 1
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--format",
        choices=("json", "ndjson", "csv"),
        required=True,
        help="Output bundle format",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Output path (append .gz for gzip compression)",
    )
    parser.add_argument(
        "--granularity",
        choices=("surah", "ayah"),
        default="surah",
        help="Row granularity for ndjson exports (default: surah)",
    )
    parser.add_argument(
        "--source",
        action="append",
        dest="sources",
        choices=("quranically-mms-ctc", "mp3quran", "qul-quranicaudio", "tarteel"),
        help="Optional timings_source filter (repeatable)",
    )
    parser.add_argument(
        "--only-complete",
        action="store_true",
        help="Only export surahs with timings_status == 'complete'",
    )
    args = parser.parse_args()

    sources_filter = set(args.sources) if args.sources else None
    index_doc, reciters = load_all_reciters(
        sources_filter=sources_filter,
        only_complete_surahs=args.only_complete,
    )

    if args.format == "json":
        count = export_json(args.output, index_doc, reciters)
        print(f"Exported {count} reciters to {args.output}")
    elif args.format == "ndjson":
        count = export_ndjson(args.output, reciters, args.granularity)
        print(f"Exported {count:,} {args.granularity} rows to {args.output}")
    else:
        count = export_csv(args.output, reciters)
        print(f"Exported {count:,} ayah rows to {args.output}")


if __name__ == "__main__":
    main()
