import math
import sys
import wave
import array


cache={}

def prepare(N):
    if N not in cache:
        bits=N.bit_length()-1
        rev=[int(format(i, "0%db" % bits)[::-1], 2) if bits else 0
               for i in range(N)]
        tf=[complex(math.cos(2 * math.pi * k / N),
                      -math.sin(2 * math.pi * k / N)) for k in range(N // 2)]
        cache[N]=(rev,tf)
    return cache[N]

def fft(X):
    N = len(X)
    if N==0 or N & (N-1):
        raise ValueError('N must be a power of 2')
    rev,tf=prepare(N)
    a=[complex(X[rev[i]])for i in range(N)]
    size=2
    while size<=N:
        half=size//2
        step=N//size
        for start in range(0,N,size):
            k=0
            for j in range(start,start+half):
                t=tf[k]*a[j+half]
                u=a[j]
                a[j]=u+t
                a[j+half]=u-t
                k+=step
        size=size*2
    return a

def hamming(N):
    return [0.54 - 0.46 * math.cos(2 * math.pi * n / (N - 1)) for n in range(N)]

def stft(signal, n_fft=2048, hop=512):
    if len(signal) < n_fft:
        signal = list(signal) + [0.0] * (n_fft - len(signal))
    win = hamming(n_fft)
    num_frames = 1 + (len(signal) - n_fft) // hop
    out = []
    for f in range(num_frames):
        s = f * hop
        frame = [signal[s + i] * win[i] for i in range(n_fft)]
        X = fft(frame)
        out.append([math.hypot(c.real, c.imag) for c in X[: n_fft // 2 + 1]])
    return out

def load_wav_mono(path, start_seconds=0, max_seconds=None):
    with wave.open(path, "rb") as w:
        sr, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        if width != 2:
            raise ValueError("Only 16-bit PCM WAV supported")
        w.setpos(int(start_seconds * sr))
        n = w.getnframes() - w.tell() if max_seconds is None else int(max_seconds * sr)
        raw = array.array("h")
        raw.frombytes(w.readframes(n))
    data = [s / 32768.0 for s in raw]
    if ch > 1:
        data = [sum(data[i:i + ch]) / ch for i in range(0, len(data), ch)]
    return sr, data

def plot_spectrogram(mag, sr, hop, title="Spectrogram"):
    import matplotlib.pyplot as plt
    db = [[20 * math.log10(v + 1e-10) for v in frame] for frame in mag]
    img = list(zip(*db))                      # freq x time
    top = max(max(r) for r in img)
    t_max = len(mag) * hop / sr
    plt.figure(figsize=(10, 4))
    plt.imshow(img, origin="lower", aspect="auto",
               extent=[0, t_max, 0, sr / 2], cmap="magma",
               vmin=top - 80, vmax=top)
    plt.colorbar(label="dB")
    plt.xlabel("Time (s)")
    plt.ylabel("Frequency (Hz)")
    plt.title(title)
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    import random
    import numpy as np

    x = [random.random() for _ in range(1024)]
    print("FFT matches np.fft:", np.allclose(fft(x), np.fft.fft(x)))
    print("Hamming matches np.hamming:", np.allclose(hamming(512), np.hamming(512)))

    if len(sys.argv) > 1:
        n_fft, hop = 2048, 512
        sr, sig = load_wav_mono(sys.argv[1])
        mag = stft(sig, n_fft, hop)
        print("frames:", len(mag), "bins:", len(mag[0]), "sr:", sr)
        plot_spectrogram(mag, sr, hop)

