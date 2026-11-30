"""Encode the bundled library to Opus-in-WebM exactly as tool/encode_audio.md says.

Usage:
    python tool/encode_webm.py --list          # pairing report only, no work
    python tool/encode_webm.py                 # verify existing, encode the rest
    python tool/encode_webm.py --verify-only   # check assets, change nothing
    python tool/encode_webm.py --only muminoon # one recording (stem substring)

Sources are the 128 kbps MP3 masters in --masters (default: the QuranChichewa
folder next to the repository). Pairing reuses audio_metadata.match(), the same
matcher recordings.json uses, so "6__Surat THAARIAT.mp3" pairs with
"6-surat-thaariat.m4a" the same way tool/progress.py counts progress.

Every output is verified exactly as tool/encode_audio.md documents — length
within 1.5 s of the shipped AAC copy, a clean decode, integrated loudness in
-18.9..-17.1 LUFS, true peak at or below -1.0 dBTP — and re-encoded once with a
corrected gain when a check fails. An existing .webm that already passes is
skipped, which is what makes interrupted runs resumable.
"""

import argparse
import os
import re
import sys
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audio_metadata import match  # noqa: E402
from convert_audio import find_ffmpeg  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO = os.path.join(ROOT, "assets", "audio")
DEFAULT_MASTERS = os.path.normpath(os.path.join(ROOT, "..", "QuranChichewa"))
DEFAULT_MODEL = os.path.normpath(
    os.path.join(ROOT, "..", "quran_audio_masters_models", "bd.rnnn")
)

TARGET_LUFS = -18.0
LUFS_LOW, LUFS_HIGH = -18.9, -17.1
LIMIT_DB = -1.6  # alimiter ceiling
MAX_SHAVE = 2.5  # the limiter may never remove more than this
PEAK_MAX = -1.0  # verified true peak ceiling
DURATION_TOL = 1.5  # seconds against the shipped AAC copy


def key_for(title):
    """Pairing key: identical to the one in tool/progress.py."""
    found = match(title)
    if found:
        number, _name, part = found
        return f"surah:{number}|{part or ''}"
    stem = os.path.splitext(title)[0].lower()
    stem = re.sub(r"[^a-z0-9]+", " ", stem).strip()
    return "name:" + re.sub(r"\s+", " ", stem)


def run(args, timeout=1800):
    return subprocess.run(
        args,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def decoded_duration(path, ffmpeg):
    """Length of the *decoded* stream (encode_audio.md: never trust a VBR
    container header) plus the stderr for error inspection."""
    proc = run([ffmpeg, "-hide_banner", "-i", path, "-f", "null", "-"])
    times = re.findall(r"time=(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    seconds = (
        int(times[-1][0]) * 3600 + int(times[-1][1]) * 60 + float(times[-1][2])
        if times
        else 0.0
    )
    return seconds, proc.stderr or ""


def decode_errors(stderr):
    markers = (
        "Invalid data found",
        "error while decoding",
        "Header missing",
        "Could not find codec parameters",
        "moov atom not found",
    )
    return [m for m in markers if m in stderr]


def build_chain(model):
    """The documented chain, in order. Model paths get filter-escaped because
    a Windows drive letter contains the option separator."""
    escaped = model.replace("\\", "/").replace(":", "\\:")
    return (
        "highpass=f=60,"
        "aresample=48000,"
        f"arnndn=m={escaped}:mix=0.65,"
        "deesser,"
        "acompressor=threshold=-20dB:ratio=2:attack=20:release=300"
    )


def measure(src, chain, ffmpeg):
    """Integrated LUFS and true peak of the cleaned signal (ebur128 pass)."""
    proc = run(
        [
            ffmpeg,
            "-hide_banner",
            "-nostats",
            "-i",
            src,
            "-vn",
            "-af",
            (chain + "," if chain else "") + "ebur128=peak=true:framelog=quiet",
            "-f",
            "null",
            "-",
        ]
    )
    err = proc.stderr or ""
    loud = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", err)
    # ffmpeg 9 labels the true-peak line "dBTP" or "dBFS" depending on build.
    peak = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dB(?:TP|FS)", err)
    if not loud or not peak:
        return None, None
    return float(loud[-1]), float(peak[-1])


def pick_gain(lufs, tp):
    """-18 LUFS, but never ask the limiter to shave more than MAX_SHAVE."""
    return min(TARGET_LUFS - lufs, (LIMIT_DB + MAX_SHAVE) - tp)


def encode(src, dst, chain, gain, ffmpeg):
    proc = run(
        [
            ffmpeg,
            "-hide_banner",
            "-nostats",
            "-y",
            "-i",
            src,
            "-vn",
            "-af",
            f"{chain},volume={gain:.3f}dB,"
            f"alimiter=limit={LIMIT_DB}dB:level=false:latency=true",
            "-ac",
            "1",
            "-ar",
            "24000",
            "-c:a",
            "libopus",
            "-b:a",
            "24k",
            "-vbr",
            "off",
            "-frame_duration",
            "20",
            "-application",
            "audio",
            "-compression_level",
            "10",
            dst,
        ]
    )
    return proc.returncode == 0 and os.path.exists(dst) and os.path.getsize(dst) > 0


def verify(dst, ref_duration, ffmpeg):
    """The four checks from encode_audio.md. Returns a list of failures."""
    failures = []
    dur, stderr = decoded_duration(dst, ffmpeg)
    bad = decode_errors(stderr)
    if bad:
        failures.append(f"decode: {bad[0]}")
    if dur <= 1.0:
        failures.append(f"decoded {dur:.1f}s (truncated?)")
    elif ref_duration and abs(dur - ref_duration) > DURATION_TOL:
        failures.append(
            f"length {dur:.1f}s vs AAC {ref_duration:.1f}s " f"(+/-{DURATION_TOL}s)"
        )
    if dur > 1.0:
        lufs, tp = measure(dst, "", ffmpeg)
        if lufs is None:
            failures.append("no loudness summary (truncated or undecodable)")
        else:
            if not (LUFS_LOW <= lufs <= LUFS_HIGH):
                failures.append(f"loudness {lufs:.1f} LUFS outside band")
            if tp > PEAK_MAX:
                failures.append(f"true peak {tp:+.1f} dBTP above {PEAK_MAX}")
    return failures


def do_one(job, ffmpeg, model):
    master, m4a, dst = job["master"], job["m4a"], job["dst"]
    stem = job["stem"]
    ref_dur = None
    if m4a:
        ref_dur, _ = decoded_duration(m4a, ffmpeg)

    if os.path.exists(dst) and not job.get("force"):
        failures = verify(dst, ref_dur, ffmpeg)
        if not failures:
            return stem, "ok", "already verified"
        print(f"{stem}: existing file failed ({failures[0]}), re-encoding", flush=True)

    if not master:
        return stem, "missing", "no master in the staging folder"

    chain = build_chain(model)
    started = time.time()
    lufs, tp = measure(master, chain, ffmpeg)
    if lufs is None:
        return stem, "failed", "master cannot be measured (undecodable?)"
    gain = pick_gain(lufs, tp)

    for attempt in (1, 2):
        tmp = dst + ".tmp"
        if os.path.exists(tmp):
            os.remove(tmp)
        if not encode(master, tmp, chain, gain, ffmpeg):
            if os.path.exists(tmp):
                os.remove(tmp)
            return stem, "failed", f"ffmpeg encode failed (attempt {attempt})"
        failures = verify(tmp, ref_dur, ffmpeg)
        if not failures:
            os.replace(tmp, dst)
            elapsed = time.time() - started
            return stem, "encoded", f"gain {gain:+.1f} dB, {elapsed:.0f}s"
        # corrected gain, re-encode from the master (the documented retry)
        out_lufs, out_tp = measure(tmp, "", ffmpeg)
        if out_lufs is None:
            os.remove(tmp)
            return stem, "failed", "re-encoded output cannot be measured"
        correction = pick_gain(out_lufs, out_tp)
        if abs(correction) < 0.05:
            correction = 0.0
        gain += correction
        print(
            f"{stem}: attempt {attempt} failed ({failures[0]}); "
            f"re-encoding with gain {gain:+.1f} dB",
            flush=True,
        )
        os.remove(tmp)

    return stem, "failed", "verification still failing after re-encode"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--masters", default=DEFAULT_MASTERS)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--ffmpeg", default=None)
    ap.add_argument("--only", default=None, help="substring of the m4a stem")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--list", action="store_true", help="pairing report only")
    args = ap.parse_args()

    ffmpeg, _ffprobe = find_ffmpeg(args.ffmpeg)
    if not ffmpeg:
        sys.exit("ffmpeg not found (PATH, FFMPEG env, or the usual tools folder)")
    if not os.path.isdir(args.masters):
        sys.exit(f"masters folder not found: {args.masters}")
    if not os.path.isfile(args.model):
        sys.exit(
            f"model not found: {args.model}\n"
            "fetch it once: curl -L -o bd.rnnn "
            "https://github.com/richardpl/arnndn-models/raw/master/bd.rnnn"
        )

    # Pair every shipped AAC copy with its master using the shared key rule.
    masters = {}
    dupes = []
    for name in sorted(os.listdir(args.masters)):
        if not name.lower().endswith(".mp3"):
            continue
        key = key_for(name)
        if key in masters:
            dupes.append(name)
        else:
            masters[key] = os.path.join(args.masters, name)

    jobs, unpaired = [], []
    for name in sorted(os.listdir(AUDIO)):
        if not name.lower().endswith(".m4a"):
            continue
        stem = os.path.splitext(name)[0]
        if args.only and args.only.lower() not in stem.lower():
            continue
        key = key_for(stem)
        master = masters.pop(key, None)
        if master is None:
            unpaired.append(stem)
        jobs.append(
            {
                "stem": stem,
                "master": master,
                "m4a": os.path.join(AUDIO, name),
                "dst": os.path.join(AUDIO, stem + ".webm"),
            }
        )

    if dupes:
        print(f"note: {len(dupes)} duplicate master name(s) ignored: {dupes}")
    if args.list:
        for job in jobs:
            state = "master ok" if job["master"] else "MASTER MISSING"
            print(f"{job['stem']:<42} {state}")
        if unpaired:
            print(
                f"\n{len(unpaired)} without a staged master "
                f"(finish the Drive download): {unpaired}"
            )
        print(f"\nunmatched masters left: {sorted(masters)}")
        return 0

    def check_one(job):
        dst = job["dst"]
        if not os.path.exists(dst):
            return job["stem"], "absent", "not encoded yet"
        ref, _ = decoded_duration(job["m4a"], ffmpeg)
        failures = verify(dst, ref, ffmpeg)
        if failures:
            return job["stem"], "bad", "; ".join(failures)
        return job["stem"], "ok", "verified"

    runner = (
        check_one if args.verify_only else (lambda j: do_one(j, ffmpeg, args.model))
    )
    results = []
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = [pool.submit(runner, job) for job in jobs]
        for future in as_completed(futures):
            res = future.result()
            results.append(res)
            if res[1] != "ok":
                print(f"  [{res[1]:<8}] {res[0]}: {res[2]}", flush=True)

    counts = {}
    for _stem, state, _detail in results:
        counts[state] = counts.get(state, 0) + 1
    print("\nsummary: " + ", ".join(f"{n} {s}" for s, n in sorted(counts.items())))
    failed = sum(n for s, n in counts.items() if s in ("failed", "bad"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
