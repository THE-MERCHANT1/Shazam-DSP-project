import math
import sys
from shazam_core import load_wav_mono, stft, plot_spectrogram
BANDS = (1, 10, 20, 40, 80, 160, 320, 640, 1024)

def pick_peaks(mag, bands=BANDS, coeff=1.0, min_mag=1e-3):
    peaks = []
    for t, frame in enumerate(mag):
        cands = []
        for lo, hi in zip(bands[:-1], bands[1:]):
            hi = min(hi, len(frame))
            if lo >= hi:
                continue
            best_b = lo
            best_v = frame[lo]
            for b in range(lo + 1, hi):
                if frame[b] > best_v:
                    best_v, best_b = frame[b], b
            cands.append((best_v, best_b))
        if not cands:
            continue
        thresh = coeff * sum(v for v, _ in cands) / len(cands)
        for v, b in cands:
            if v > thresh and v > min_mag:
                peaks.append((t, b))
    return peaks


def plot_constellation(mag, peaks, sr, hop, n_fft):
    import matplotlib.pyplot as plt
    db = [[20 * math.log10(v + 1e-10) for v in fr] for fr in mag]
    img = list(zip(*db))
    top = max(max(r) for r in img)
    t_max = len(mag) * hop / sr
    plt.figure(figsize=(10, 4))
    plt.imshow(img, origin="lower", aspect="auto", extent=[0, t_max, 0, sr / 2],
               cmap="gray_r", vmin=top - 80, vmax=top)
    plt.scatter([t * hop / sr for t, _ in peaks],
                [b * sr / n_fft for _, b in peaks], s=6, c="red")
    plt.xlabel("Time (s)")
    plt.ylabel("Frequency (Hz)")
    plt.title("Constellation map (%d peaks)" % len(peaks))
    plt.tight_layout()
    plt.show()

def thin_peaks(mag, peaks, time_win=10, freq_win=5):
    keep = []
    for t, b in peaks:
        v = mag[t][b]
        ok = True
        for tt in range(max(0, t - time_win), min(len(mag), t + time_win + 1)):
            row = mag[tt]
            for bb in range(max(0, b - freq_win), min(len(row), b + freq_win + 1)):
                if row[bb] > v:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            keep.append((t, b))
    return keep




if __name__ == "__main__":
    if len(sys.argv) > 1:
        n_fft, hop = 2048, 512
        sr, sig = load_wav_mono(sys.argv[1], start_seconds=30, max_seconds=30)
        print("loaded seconds:", len(sig) / sr)
        mag = stft(sig, n_fft, hop)
        peaks = pick_peaks(mag)
        peaks = thin_peaks(mag, peaks)
        print("frames:", len(mag), "peaks:", len(peaks),
              "peaks/sec: %.1f" % (len(peaks) / (len(sig) / sr)))
        plot_constellation(mag, peaks, sr, hop, n_fft)
    else:
        sr, n_fft, hop = 8192, 2048, 512
        sig = [math.sin(2 * math.pi * 1000 * n / sr) +
               math.sin(2 * math.pi * 2500 * n / sr) for n in range(sr)]
        mag = stft(sig, n_fft, hop)
        peaks = pick_peaks(mag)
        print("frames:", len(mag), "peaks:", len(peaks))
        print("distinct bins:", sorted(set(b for _, b in peaks)))