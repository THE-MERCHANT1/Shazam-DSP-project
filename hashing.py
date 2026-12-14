"""Step 3: hash generation + a mini self-test (fingerprint a song, then match a short clip of it)."""
import sys
import math
import random
from shazam_core import load_wav_mono, stft
from Peak import pick_peaks, thin_peaks

N_FFT, HOP = 2048, 512


def generate_hashes(peaks, fan_out=5, min_dt=1, max_dt=63):

    peaks = sorted(peaks)
    out = []
    for i, (t1, f1) in enumerate(peaks):
        count = 0
        for j in range(i + 1, len(peaks)):
            t2, f2 = peaks[j]
            dt = t2 - t1
            if dt > max_dt:
                break
            if dt < min_dt:
                continue
            out.append(((f1 << 16) | (f2 << 6) | dt, t1))
            count += 1
            if count >= fan_out:
                break
    return out


def fingerprint(sig):

    mag = stft(sig, N_FFT, HOP)
    peaks = thin_peaks(mag, pick_peaks(mag), time_win=6)
    return generate_hashes(peaks), len(peaks)


def match_offsets(db_hashes, query_hashes):

    table = {}
    for h, t in db_hashes:
        table.setdefault(h, []).append(t)
    votes = {}
    hits = 0
    for h, tq in query_hashes:
        for td in table.get(h, ()):
            off = td - tq
            votes[off] = votes.get(off, 0) + 1
            hits += 1
    if not votes:
        return None, 0, 0
    off = max(votes, key=votes.get)
    return off, votes[off], hits


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sr, full = load_wav_mono(sys.argv[1], start_seconds=30, max_seconds=30)
    else:

        sr = 11025
        random.seed(1)
        full = []
        for _ in range(120):
            f = random.uniform(200, 2500)
            for n in range(int(0.25 * sr)):
                full.append(sum(math.sin(2 * math.pi * f * h * n / sr) / h for h in (1, 2, 3)) * 0.3)

    clip_start, clip_len = 10, 8
    clip = full[int(clip_start * sr): int((clip_start + clip_len) * sr)]

    db_h, n_peaks = fingerprint(full)
    q_h, q_peaks = fingerprint(clip)
    print("full: %d peaks, %d hashes | clip: %d peaks, %d hashes" %
          (n_peaks, len(db_h), q_peaks, len(q_h)))

    off, votes, hits = match_offsets(db_h, q_h)
    print("total hash hits:", hits)
    print("best offset: %s frames (%.2f s), votes: %d" %
          (off, off * HOP / sr if off is not None else 0, votes))
    print("expected offset: %.2f s" % clip_start)

    random.seed(5)
    noise = [random.uniform(-0.5, 0.5) for _ in range(int(clip_len * sr))]
    n_h, _ = fingerprint(noise)
    off2, votes2, hits2 = match_offsets(db_h, n_h)
    print("noise control -> hits: %d, best votes: %d" % (hits2, votes2))
