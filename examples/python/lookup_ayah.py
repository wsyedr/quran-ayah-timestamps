#!/usr/bin/env python3
"""
Minimal zero-dependency Python example for Quran Ayah Timestamps.

Usage:
    python3 examples/python/lookup_ayah.py <reciter_id> <surah> <ayah>
    python3 examples/python/lookup_ayah.py mishari-rashid-al-afasy 2 255
"""

from __future__ import annotations

import bisect
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def load_reciter(reciter_id: str) -> dict:
    path = REPO_ROOT / "data" / "reciters" / f"{reciter_id}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def get_ayah_start_ms(surah_entry: dict, ayah: int) -> int | None:
    """Return the start timestamp (ms) for a 1-based ayah, or None if unavailable."""
    first = surah_entry["first_ayah"]
    starts = surah_entry["ayah_start_ms"]
    if first is None or not starts:
        return None
    idx = ayah - first
    if 0 <= idx < len(starts):
        return starts[idx]
    return None


def ayah_at_ms(surah_entry: dict, position_ms: int) -> int | None:
    """Return the 1-based ayah currently playing at position_ms, or None before first ayah."""
    first = surah_entry["first_ayah"]
    starts = surah_entry["ayah_start_ms"]
    if first is None or not starts or position_ms < starts[0]:
        return None
    idx = bisect.bisect_right(starts, position_ms) - 1
    return first + idx


def main() -> None:
    if len(sys.argv) != 4:
        print("Usage: python3 lookup_ayah.py <reciter_id> <surah> <ayah>", file=sys.stderr)
        sys.exit(2)

    reciter_id = sys.argv[1]
    surah_num = int(sys.argv[2])
    ayah_num = int(sys.argv[3])

    reciter = load_reciter(reciter_id)
    surah = next((s for s in reciter["surahs"] if s["surah"] == surah_num), None)
    if surah is None:
        print(f"Surah {surah_num} not found for {reciter['name']}", file=sys.stderr)
        sys.exit(1)

    start_ms = get_ayah_start_ms(surah, ayah_num)
    if start_ms is None:
        print(f"Timestamp unavailable for {reciter['name']} {surah_num}:{ayah_num}", file=sys.stderr)
        sys.exit(1)

    next_ms = get_ayah_start_ms(surah, ayah_num + 1)
    print(f"Reciter:    {reciter['name']} ({reciter['riwayah_name']})")
    print(f"Surah:Ayah: {surah_num}:{ayah_num}")
    print(f"Audio URL:  {surah['audio_url']}")
    print(f"Start:      {start_ms} ms ({start_ms / 1000:.2f}s)")
    if next_ms is not None:
        print(f"Next ayah:  {next_ms} ms ({next_ms / 1000:.2f}s)")
    print(f"Source:     {surah['timings_source']} ({surah['timings_version']})")
    print(f"Lookup @ {start_ms + 500} ms -> Ayah {ayah_at_ms(surah, start_ms + 500)}")


if __name__ == "__main__":
    main()
