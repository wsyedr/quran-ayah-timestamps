import csv
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_dataset  # noqa: E402
import export_bundle  # noqa: E402
import validate  # noqa: E402


class DatasetIntegrityTests(unittest.TestCase):
    def test_full_dataset_passes_validation(self):
        errors = validate.validate_dataset(REPO_ROOT, strict_schema=False)
        self.assertEqual(errors, [])

    def test_maher_partial_surahs_start_at_ayah_two(self):
        maher = json.loads(
            (REPO_ROOT / "data/reciters/maher-al-muaqily.json").read_text(encoding="utf-8")
        )
        by_surah = {s["surah"]: s for s in maher["surahs"]}
        for surah_num in (55, 69, 100):
            with self.subTest(surah=surah_num):
                entry = by_surah[surah_num]
                self.assertEqual(entry["timings_status"], "partial")
                self.assertEqual(entry["first_ayah"], 2)
                self.assertFalse(entry["matches_hafs_count"])
                self.assertIn("note", entry)

    def test_coarse_manual_surahs_are_not_published_as_ayah_timings(self):
        for rec_id, expected_unavailable in (
            ("ahmad-deban", {2, 4, 5}),
            ("khalid-mohammadi", {2, 3, 4}),
        ):
            rec = json.loads(
                (REPO_ROOT / f"data/reciters/{rec_id}.json").read_text(encoding="utf-8")
            )
            by_surah = {s["surah"]: s for s in rec["surahs"]}
            for surah_num in expected_unavailable:
                with self.subTest(reciter=rec_id, surah=surah_num):
                    entry = by_surah[surah_num]
                    self.assertEqual(entry["timings_status"], "unavailable")
                    self.assertEqual(entry["ayah_start_ms"], [])
                    self.assertIsNone(entry["first_ayah"])
                    self.assertTrue(entry["audio_url"].startswith("https://"))

    def test_saad_al_ghamdi_recordings_are_disambiguated(self):
        index = json.loads((REPO_ROOT / "data/reciters.json").read_text(encoding="utf-8"))
        saad = [r for r in index["reciters"] if r["name"] == "Saad Al-Ghamdi"]
        self.assertEqual(
            [r["id"] for r in saad],
            ["saad-al-ghamdi-mp3quran", "saad-al-ghamdi-quranicaudio"],
        )

    def test_no_duplicate_slashes_in_any_audio_url(self):
        index = json.loads((REPO_ROOT / "data/reciters.json").read_text(encoding="utf-8"))
        for meta in index["reciters"]:
            self.assertNotIn("//", meta["audio_base_url"].split("://", 1)[1])
            rec = json.loads((REPO_ROOT / meta["file"]).read_text(encoding="utf-8"))
            for s in rec["surahs"]:
                self.assertNotIn("//", s["audio_url"].split("://", 1)[1])

    def test_url_normalization_helper(self):
        self.assertEqual(
            build_dataset.normalize_base_url("https://download.quranicaudio.com/quran/ali_jaber//"),
            "https://download.quranicaudio.com/quran/ali_jaber/",
        )
        with self.assertRaises(ValueError):
            build_dataset.normalize_base_url("http://insecure.example.com/audio/")

    def test_exporters_produce_valid_outputs(self):
        index_doc, reciters = export_bundle.load_all_reciters(
            sources_filter={"tarteel"}, only_complete_surahs=False
        )
        self.assertEqual(len(reciters), 2)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)

            json_gz = tmp / "bundle.json.gz"
            rec_count = export_bundle.export_json(json_gz, index_doc, reciters)
            self.assertEqual(rec_count, 2)
            with gzip.open(json_gz, "rt", encoding="utf-8") as fh:
                parsed = json.load(fh)
            self.assertEqual(len(parsed["reciters"]), 2)

            ndjson_path = tmp / "surahs.ndjson"
            surah_rows = export_bundle.export_ndjson(ndjson_path, reciters, "surah")
            self.assertEqual(surah_rows, 228)

            csv_path = tmp / "ayahs.csv"
            ayah_rows = export_bundle.export_csv(csv_path, reciters)
            self.assertEqual(ayah_rows, 6236 + 6233)
            with open(csv_path, "r", encoding="utf-8") as fh:
                reader = list(csv.DictReader(fh))
            # Confirm Maher surah 55 first row is ayah 2, not ayah 1.
            maher_55 = [
                r for r in reader
                if r["reciter_id"] == "maher-al-muaqily" and r["surah"] == "55"
            ]
            self.assertEqual(maher_55[0]["ayah"], "2")
            self.assertEqual(maher_55[-1]["ayah"], "78")


if __name__ == "__main__":
    unittest.main()
