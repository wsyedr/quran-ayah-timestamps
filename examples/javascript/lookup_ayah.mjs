#!/usr/bin/env node
/**
 * Minimal zero-dependency JavaScript (ESM) example for Quran Ayah Timestamps.
 *
 * Usage:
 *   node examples/javascript/lookup_ayah.mjs mishari-rashid-al-afasy 2 255
 */

import { readFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = resolve(__dirname, "..", "..");

export function getAyahStartMs(surahEntry, ayah) {
  const { first_ayah: first, ayah_start_ms: starts } = surahEntry;
  if (first == null || !starts.length) return null;
  const idx = ayah - first;
  return idx >= 0 && idx < starts.length ? starts[idx] : null;
}

export function ayahAtMs(surahEntry, positionMs) {
  const { first_ayah: first, ayah_start_ms: starts } = surahEntry;
  if (first == null || !starts.length || positionMs < starts[0]) return null;
  let lo = 0;
  let hi = starts.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (starts[mid] <= positionMs) lo = mid + 1;
    else hi = mid;
  }
  return first + lo - 1;
}

const [, , reciterId, surahArg, ayahArg] = process.argv;
if (!reciterId || !surahArg || !ayahArg) {
  console.error("Usage: node lookup_ayah.mjs <reciter_id> <surah> <ayah>");
  process.exit(2);
}

const surahNum = Number(surahArg);
const ayahNum = Number(ayahArg);
const filePath = resolve(REPO_ROOT, "data", "reciters", `${reciterId}.json`);
const reciter = JSON.parse(await readFile(filePath, "utf8"));
const surah = reciter.surahs.find((s) => s.surah === surahNum);

if (!surah) {
  console.error(`Surah ${surahNum} not found for ${reciter.name}`);
  process.exit(1);
}

const startMs = getAyahStartMs(surah, ayahNum);
if (startMs == null) {
  console.error(`Timestamp unavailable for ${reciter.name} ${surahNum}:${ayahNum}`);
  process.exit(1);
}

const nextMs = getAyahStartMs(surah, ayahNum + 1);
console.log(`Reciter:    ${reciter.name} (${reciter.riwayah_name})`);
console.log(`Surah:Ayah: ${surahNum}:${ayahNum}`);
console.log(`Audio URL:  ${surah.audio_url}`);
console.log(`Start:      ${startMs} ms (${(startMs / 1000).toFixed(2)}s)`);
if (nextMs != null) {
  console.log(`Next ayah:  ${nextMs} ms (${(nextMs / 1000).toFixed(2)}s)`);
}
console.log(`Source:     ${surah.timings_source} (${surah.timings_version})`);
console.log(`Lookup @ ${startMs + 500} ms -> Ayah ${ayahAtMs(surah, startMs + 500)}`);
