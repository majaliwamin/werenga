# Bundled recordings

Put the audio files you want to ship inside the app in this folder, then rebuild.

Supported extensions: `mp3`, `m4a`, `aac`, `wav`, `ogg`, `opus`, `webm`, `flac`.
The bundled library ships as **Opus in a WebM container** (`.webm`), mono at
24 kbps: 36 recordings, 27.1 hours, 322 MB. The masters are the original
128 kbps MP3s; every file in this folder was re-encoded from those, not from a
previous lossy copy, so there is only one generation of loss.

Opus decoding has been part of Android since 5.0 and WebM is a standard Android
container, so the app still runs on every version it supports. Do not ship
`.ogg` Opus: the Ogg container needs Android 10, WebM does not.

The chain used for these 36 files (see `tool/encode_audio.md`):

```
highpass 60 Hz -> RNNoise 0.65 -> de-esser -> 2:1 compressor
  -> one measured gain to -18 LUFS plus a true-peak limiter
  -> Opus 24 kbps CBR, 20 ms frames, 24 kHz
```

`.m4a` (AAC) is still supported if you add your own files: it plays everywhere
and is roughly 60% smaller than a 128 kbps mono MP3.

```powershell
# shrink the bundled audio in place (verifies length, then removes the MP3)
python tool\convert_audio.py --in-place assets\audio --bitrate 48k --jobs 3
```

`tool\convert_audio.py` needs ffmpeg: install it, or point `FFMPEG` at the
binary. It refuses to keep an encode whose duration does not match the source.

Each file must already contain the Quran recitation followed by its Chichewa
translation. Do not split the two parts. Werenga plays the file unchanged.

Any supported audio file in this folder is added to the library automatically.
Metadata is optional. To set a display title or Surah details, add an entry to
`recordings.json`:

```json
[
  {
    "file": "al-fatihah.mp3",
    "title": "Al-Fatihah",
    "surahName": "Al-Fatihah",
    "surahNumber": 1,
    "verseRange": "1–7",
    "durationMs": 180000
  }
]
```

- `file`: file name in this folder, or the full `assets/audio/...` path.
- `durationMs`: optional; if omitted, the duration is learned on first playback.
- All metadata fields except `file` are optional.

After adding files, run:

```powershell
# number and title the files from their names -> recordings.json
python tool\audio_metadata.py

flutter run
# or
flutter build apk --release
```

`tool\audio_metadata.py` recognises the surah in each file name and records its
verified `surahNumber`, which puts the home screen and library in mushaf order.
Names it cannot identify unambiguously are left unnumbered (the title then comes
from the file name) rather than being guessed.

Bundled audio becomes part of the APK, so keep files compressed and intentional.
Only bundle recordings you have the right to distribute. See the project
`README.md` for the full recording and packaging guide.
