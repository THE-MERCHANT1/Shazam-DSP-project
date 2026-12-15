
import sys
import os
import glob
import pickle
import wave
from shazam_core import load_wav_mono
from hashing import fingerprint, HOP

DB_FILE = "songReco/fingerprints.pkl"
MIN_VOTES = 10          # a winner needs at least this many votes at one offset
MIN_RATIO = 2.0         # ...and at least this many times the runner-up


def build_db(folder, db_path=DB_FILE, max_seconds=None):
    files = sorted(glob.glob(os.path.join(folder, "*.wav")))
    if not files:
        raise SystemExit("No .wav files found in " + folder)
    table, names, sr_ref = {}, [], None
    for sid, path in enumerate(files):
        sr, sig = load_wav_mono(path, max_seconds=max_seconds)
        if sr_ref is None:
            sr_ref = sr
        elif sr != sr_ref:
            print("WARNING: %s is %d Hz, others are %d Hz" % (path, sr, sr_ref))
        hashes, n_peaks = fingerprint(sig)
        names.append(os.path.basename(path))
        for h, t in hashes:
            table.setdefault(h, []).append((sid, t))
        print("[%d/%d] %s: %d peaks, %d hashes" %
              (sid + 1, len(files), names[-1], n_peaks, len(hashes)))
    with open(db_path, "wb") as f:
        pickle.dump({"table": table, "names": names, "sr": sr_ref}, f)
    print("Saved %s (%d songs, %d unique hashes)" % (db_path, len(names), len(table)))


def load_db(db_path=DB_FILE):
    with open(db_path, "rb") as f:
        return pickle.load(f)


def identify(sig, sr, db):

    hashes, _ = fingerprint(sig)
    return identify_hashes(hashes, sr, db)


def identify_hashes(hashes, sr, db):

    if sr != db["sr"]:
        print("WARNING: clip is %d Hz but database was built at %d Hz" % (sr, db["sr"]))
    votes = {}                                   # (song_id, offset) -> count
    for h, tq in hashes:
        for sid, td in db["table"].get(h, ()):
            key = (sid, td - tq)
            votes[key] = votes.get(key, 0) + 1
    best = {}                                    # song_id -> (votes, offset)
    for (sid, off), v in votes.items():
        if sid not in best or v > best[sid][0]:
            best[sid] = (v, off)
    ranking = sorted(((db["names"][sid], v, off * HOP / db["sr"])
                      for sid, (v, off) in best.items()),
                     key=lambda r: -r[1])
    if not ranking:
        return None, ranking
    top = ranking[0][1]
    second = ranking[1][1] if len(ranking) > 1 else 0
    if top >= MIN_VOTES and top >= MIN_RATIO * second:
        return ranking[0][0], ranking
    return None, ranking


def cut_clip(src, start, length, dst):

    with wave.open(src, "rb") as w:
        sr = w.getframerate()
        w.setpos(int(start * sr))
        frames = w.readframes(int(length * sr))
        params = w.getparams()
    d = os.path.dirname(dst)
    if d:
        os.makedirs(d, exist_ok=True)
    with wave.open(dst, "wb") as out:
        out.setparams(params)
        out.writeframes(frames)



def fail(msg):
    print("Error: " + msg)
    sys.exit(1)


def check_wav(path):

    if not os.path.exists(path):
        fail("file not found: " + path)
    if os.path.isdir(path):
        fail("%s is a folder, expected a .wav file" % path)
    if not path.lower().endswith(".wav"):
        fail("%s is not a .wav file" % path)
    try:
        with wave.open(path, "rb") as w:
            if w.getsampwidth() != 2:
                fail("%s is not 16-bit PCM (convert it to 16-bit WAV first)" % path)
            if w.getnframes() == 0:
                fail("%s contains no audio" % path)
    except (wave.Error, EOFError):
        fail("%s is not a valid PCM WAV file (compressed or corrupted?)" % path)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        if cmd == "build":
            if len(sys.argv) != 3:
                fail("usage: python Recognize.py build <songs_folder>")
            if not os.path.isdir(sys.argv[2]):
                fail("folder not found: " + sys.argv[2])
            build_db(sys.argv[2])
        elif cmd == "cut":
            if len(sys.argv) != 6:
                fail("usage: python Recognize.py cut <in.wav> <start_s> <length_s> <out.wav>")
            check_wav(sys.argv[2])
            try:
                start, length = float(sys.argv[3]), float(sys.argv[4])
            except ValueError:
                fail("start and length must be numbers (seconds)")
            with wave.open(sys.argv[2], "rb") as w:
                dur = w.getnframes() / w.getframerate()
            if start < 0 or length <= 0 or start >= dur:
                fail("start must be inside the song (0 to %.1f s) and length > 0" % dur)
            cut_clip(sys.argv[2], start, length, sys.argv[5])
            print("Wrote", sys.argv[5])
        elif cmd == "identify":
            if len(sys.argv) != 3:
                fail("usage: python Recognize.py identify <clip.wav>")
            check_wav(sys.argv[2])
            if not os.path.exists(DB_FILE):
                fail("no database found. Build one first: python Recognize.py build songs/")
            db = load_db()
            sr, sig = load_wav_mono(sys.argv[2])
            winner, ranking = identify(sig, sr, db)
            for name, v, off in ranking[:5]:
                print("  %-30s %4d votes  (offset %.1f s)" % (name, v, off))
            print("Identified:", winner if winner else "no confident match")
        else:
            print(__doc__)
    except KeyboardInterrupt:
        fail("cancelled")
    except (OSError, wave.Error, ValueError, EOFError) as e:
        fail(str(e))
