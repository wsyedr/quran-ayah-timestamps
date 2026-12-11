# Usage Examples

Minimal, dependency-free examples showing how to load a reciter's JSON file, look up an ayah's start timestamp, get its reference MP3 audio URL, and determine which ayah is playing at a given playback position.

- **Python:** [`python/lookup_ayah.py`](python/lookup_ayah.py)
- **JavaScript (Node 18+ / Browser ESM):** [`javascript/lookup_ayah.mjs`](javascript/lookup_ayah.mjs)
- **Swift (iOS / macOS):** [`swift/AyahTimeline.swift`](swift/AyahTimeline.swift)

## Quick Run

```bash
# Python (uses local repo files by default)
python3 examples/python/lookup_ayah.py mishari-rashid-al-afasy 2 255

# JavaScript (Node 18+)
node examples/javascript/lookup_ayah.mjs mishari-rashid-al-afasy 2 255
```
