# Audio alignment and visual runtime — Phase 1 technical plan

## Current repository observations
- Al-Kahf (18) audio is bundled at `assets/audio/surah-kahf-full.m4a`.
- The recording appears in `assets/audio/recordings.json`.
- Playback is managed by the shared `PlaybackController` in `lib/state/playback_controller.dart`; it exposes position and position streams.
- The project currently has no checked-in verified Ayah timing map for this Al-Kahf recording.
- No exact reciter/audio identity or recitation timing metadata was verified in repository metadata.

## Alignment strategy
1. Confirm the exact Arabic text edition used by Werenga for Al-Kahf 1–8 (and eventually all 110 ayahs). Do not assume an external Chichewa translation is identical to the app's edition.
2. Establish audio duration and inspect the recording for verse markers, pauses, and transitions. Listening/manual review is a required gate.
3. Investigate freely available verse/word timestamp datasets as possible references only. Example protocol-based recitation timing datasets may offer timestamp structures, but must not be treated as matching this recording unless reciter, file and timing alignment are independently verified.
4. For the bundled audio, generate or manually review alignments against its Arabic transcript using a suitable forced-alignment workflow. Automatic alignment is a draft, not trusted truth; manually check verse boundaries and low-confidence spans.
5. Store reviewed boundaries in a versioned local asset (JSON initially, with a schema supporting verse intervals, confidence/status, and source/review metadata). No guessed timestamps.
6. Keep alignment metadata separate from animation scene metadata, allowing re-alignment without editing scene logic.

## Proposed initial timing schema (illustrative only; contains no actual timings)
```json
{
  "surah": 18,
  "recordingId": "bundled-al-kahf",
  "audioAsset": "assets/audio/surah-kahf-full.m4a",
  "alignmentVersion": 1,
  "reviewStatus": "unverified",
  "verses": [
    {
      "ayah": 1,
      "startMs": null,
      "endMs": null,
      "reviewStatus": "unverified",
      "confidence": null
    }
  ]
}
```
Null timing values are intentional; they must be populated only after review.

## Visual runtime design requirements
- Subscribe to the existing playback position stream; do not create a separate audio engine.
- Use a lightweight scene host (e.g., Flutter custom painting or carefully benchmarked layered assets) with limited animation controllers and no per-frame expensive image decoding.
- Scene mapping must be data-driven: audio interval → Ayah → scene/transition parameters.
- Seeking, pause, resume, replay, and app lifecycle changes reconstruct the scene from the current time. Scene state must not depend on having watched earlier frames.
- Avoid creating/loading expensive assets during audio callbacks. Preload/cache assets and make transitions deterministic.
- Provide graceful fallback (static scene or no scene) for unaligned intervals.
- Test frame rate, memory, CPU, seek responsiveness, and battery impact on low-resource Android devices before expanding.

## Phase 1 gate
Prototype only Al-Kahf 1–8. Do not roll out across the full Surah until translation review, audio alignment review, scene quality and device performance are approved.
