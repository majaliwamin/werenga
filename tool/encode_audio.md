# How the bundled audio was encoded

The 36 recordings in `assets/audio/` are Opus in a WebM container: 27.1 hours,
322 MB, mono, 24 kHz. This is the chain and the reasoning behind it, so the
library can be rebuilt or extended without guessing.

## Source

The masters are the original 128 kbps mono MP3 downloads, kept outside the
repository. Every bundled file was encoded **from the masters, not from a
previous lossy copy**, so the library carries a single generation of loss. The
128 kbps MP3s are not shipped: at 27.1 hours they are 1.55 GB.

Each recording contains the recitation followed by its Chichewa translation,
and the two parts are never split. File names are preserved exactly as the
original recordings had them; titles and Surah numbers come from
`recordings.json`.

## The chain

```text
highpass 60 Hz
  -> resample 48 kHz            (the denoiser needs 48 kHz)
  -> RNNoise, mix 0.65          (bd.rnnn model)
  -> de-esser
  -> compressor 2:1, -20 dB, 20 ms attack, 300 ms release, no makeup gain
  -> one measured gain to -18 LUFS, then a true-peak limiter at -1.6 dBFS
  -> Opus 24 kbps CBR, 20 ms frames, application=audio, compression_level=10
```

```powershell
ffmpeg -i master.mp3 -vn -af "<chain>" -ac 1 -ar 24000 `
  -c:a libopus -b:a 24k -vbr off -frame_duration 20 `
  -application audio -compression_level 10 out.webm
```

Why each step, in the order that mattered:

- **Denoise at 0.65, not 0.92.** At 0.92 the model removes almost all of the
  room, but adds a warble on sustained vowels that is worse than the noise it
  removed. At 0.65 it takes ~6 dB out of the gaps and leaves the voice alone.
- **No treble cut.** The first attempt low-passed at 7 kHz to save bits. That
  is what made the recitation sound dull and hollow. A de-esser handles the
  sibilance without deleting the top octave.
- **2:1 with no makeup gain.** Ratio 2.5 plus 6 dB of makeup turned the
  dynamics of the recitation into a flat wall. The loudness pass supplies the
  level; the compressor only catches peaks.
- **One measured gain, not `loudnorm`.** `loudnorm`'s true-peak estimator
  returns nonsense on some of these masters: +6044 dBTP on a file whose real
  peak is +5.3 dBFS, which makes ffmpeg refuse the filter and abort the file.
  Loudness is measured with `ebur128` on the cleaned signal instead, then a
  single `volume` gain is applied and a lookahead limiter catches the peaks.
  The gain is capped so the limiter never removes more than 2.5 dB, which is
  why the target is -18 LUFS: asking for -16 would mean shaving 4 dB off every
  peak of a recording that already peaks at -1.8 dBFS.
- **20 ms frames.** 60 ms frames save about 10 % but smear consonants into a
  small echo. 20 ms is the standard for speech.
- **24 kHz.** Opus resamples internally; 24 kHz keeps the whole useful band of
  this material and drops bits that would only encode hiss.

## Verification

For each file the encoder checks four things, and encodes it again with a
corrected gain if any of them fails:

- the length matches the recording's previous AAC copy, within 1.5 s;
- the file decodes with no errors (a truncated WebM reports 0 s, so this also
  catches a run that was interrupted mid-file);
- integrated loudness sits between -18.9 and -17.1 LUFS;
- true peak is at or below -1.0 dBTP.

Do not use `ffprobe -show_entries format=duration` on a VBR MP3 and trust it to
the millisecond: for three of these masters it under-reports by 6–9 seconds.
Compare against the decoded length, or against the previously shipped AAC file
of the same recording.

Matching an asset back to its master by duration alone is also unsafe when two
recordings are close in length. The reliable test is the loudness envelope:
decode both to 2 kHz, take 0.5 s RMS frames, and cross-correlate. The correct
master correlates at 0.98–1.00 with zero lag; a wrong one stays near 0.05.

## Size options

| Setting | 3 min | 27.1 h | APK |
| --- | --- | --- | --- |
| Opus 16 kbps CBR | 416 KB | 225 MB | ≈245 MB |
| Opus 20 kbps CBR | 506 KB | 274 MB | ≈295 MB |
| **Opus 24 kbps CBR (shipped)** | **596 KB** | **322 MB** | **≈340 MB** |
| Opus 32 kbps CBR | 776 KB | 420 MB | ≈440 MB |
| AAC 64 kbps (previous) | 1.5 MB | 793 MB | ≈810 MB |

Opus at 24 kbps is smaller than AAC at 64 kbps by a factor of 2.5 at the same
perceived quality for speech, because Opus is designed for exactly this
material.

## Player support

Opus decoding has been part of Android since 5.0. The **WebM** container is what
makes the file play on the app's minimum Android version; an `.ogg` Opus file
requires Android 10. Keep `.webm`.
