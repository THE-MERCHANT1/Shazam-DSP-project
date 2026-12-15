import os
import sys
import time


def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def find_db():
    names = [os.path.join(app_dir(), "songReco/fingerprints.pkl")]
    if hasattr(sys, "_MEIPASS"):                      # bundled with --add-data
        names.append(os.path.join(sys._MEIPASS, "songReco/fingerprints.pkl"))
    for n in names:
        if os.path.exists(n):
            return n
    return None


def pick_file():
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        path = filedialog.askopenfilename(
            title="Choose a WAV clip to identify",
            initialdir=os.path.join(app_dir(), "samples")
            if os.path.isdir(os.path.join(app_dir(), "samples")) else app_dir(),
            filetypes=[("WAV audio", "*.wav")])
        root.destroy()
        return path
    except Exception:
        return input("Path to WAV clip: ").strip().strip('"')


def run():
    from shazam_core import load_wav_mono, stft
    from Peak import pick_peaks, thin_peaks, plot_constellation
    from hashing import generate_hashes, N_FFT, HOP
    from recognizer import check_wav, load_db, identify_hashes, fail

    path = sys.argv[1] if len(sys.argv) > 1 else pick_file()
    if not path:
        fail("no file chosen")
    check_wav(path)

    db_path = find_db()
    if db_path is None:
        fail("fingerprints.pkl not found next to the program")
    db = load_db(db_path)
    print("Database: %d songs" % len(db["names"]))

    sr, sig = load_wav_mono(path)
    print("Clip: %s (%.1f s, %d Hz)" % (os.path.basename(path), len(sig) / sr, sr))
    if len(sig) / sr > 60:
        print("Long clip - this may take a while...")

    t0 = time.time()
    mag = stft(sig, N_FFT, HOP)
    peaks = thin_peaks(mag, pick_peaks(mag), time_win=6)
    hashes = generate_hashes(peaks)
    winner, ranking = identify_hashes(hashes, sr, db)
    print("Fingerprinted %d peaks / %d hashes in %.1f s" %
          (len(peaks), len(hashes), time.time() - t0))

    print("\nResults:")
    for name, votes, off in ranking[:5]:
        print("  %-30s %4d votes  (offset %.1f s)" % (name, votes, off))
    print("\nIDENTIFIED: " + (winner if winner else "no confident match") + "\n")

    if os.environ.get("NO_PLOT") != "1":
        print("Showing spectrogram + constellation (close the window to finish)...")
        plot_constellation(mag, peaks, sr, HOP, N_FFT)


if __name__ == "__main__":
    try:
        run()
    except SystemExit:
        pass
    except Exception as e:
        print("Unexpected error: %s" % e)
    if getattr(sys, "frozen", False):
        input("\nPress Enter to exit...")