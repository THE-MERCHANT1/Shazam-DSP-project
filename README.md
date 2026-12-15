SONG RECOGNIZER (Audio Fingerprinting) - DSP Milestone 1
=========================================================
Faculty of Computer and Information Sciences (FCIS), Ain Shams University
Computer Systems (CSys) department, Level 3
 
A small Shazam-style program: give it a short WAV clip and it tells you
which song from the database it comes from.
 
 
HOW TO RUN
----------
Double-click SongRecognizer.exe, then choose a clip from the "samples" folder.
(No Python needed. The first start can take a few seconds.)
 
Or from a terminal:   SongRecognizer.exe samples\clip.wav
 
It prints the top matches and the identified song, then shows the
spectrogram with the detected peaks (the constellation map).
Close the plot window to finish.
 
Keep fingerprints.pkl in the same folder as the exe (it is the song database).
If Windows SmartScreen warns about the exe: More info -> Run anyway.
 
 
HOW IT WORKS
------------
1. STFT: Hamming window + FFT on overlapping frames -> spectrogram
2. Peak picking: strongest frequency peaks per frame -> constellation map
3. Hashing: pairs of peaks (f1, f2, time gap) -> one number each
4. Matching: look up the clip's hashes in the database and vote on the
   time offset; the song with the biggest vote spike wins.
 
 
RUNNING FROM SOURCE (terminal, needs Python + matplotlib)
---------------------------------------------------------
Run everything from the project folder. WAV files must be 16-bit PCM.
 
  python shazam_core.py [song.wav]
      Checks our FFT and Hamming window against numpy (prints True/True).
      With a WAV: also shows its spectrogram.
 
  python Peak.py [song.wav]
      Picks peaks and shows the constellation map (and peaks per second).
      Without a WAV it runs a two-tone test.
 
  python Hashing.py [song.wav]
      Self-test: fingerprints a song, cuts a short clip from it and matches
      it back (prints the best offset and vote count).
 
  python recognizer.py build songs/
      Fingerprints every WAV in songs/ and saves fingerprints.pkl.
 
  python recognizer.py cut songs/song.wav 40 10 clips/song_40.wav
      Cuts a clip (start second, length in seconds, output file).
 
  python recognizer.py identify clips/song_40.wav
      Prints the top 5 matches and the identified song (or "no confident match").
 
  python main.py [clip.wav]
      The full demo: identify + spectrogram/constellation plot.
      Without a path it opens a file picker. This is what the exe runs.
 
 
FILES AND FUNCTIONS
-------------------
shazam_core.py
  prepare(N)           bit-reversal table + twiddle factors for the FFT (cached)
  fft(X)               iterative radix-2 Cooley-Tukey FFT
  hamming(N)           Hamming window
  stft(signal, n_fft, hop)   frames -> window -> FFT -> magnitude spectrogram
  load_wav_mono(path, start_seconds, max_seconds)   read 16-bit WAV as mono
  plot_spectrogram(mag, sr, hop)   spectrogram plot (dB)
 
Peak.py
  pick_peaks(mag)      strongest bin per frequency band in every frame
  thin_peaks(mag, peaks)   keeps only local maxima (removes near-duplicates)
  plot_constellation(...)  spectrogram with the peaks drawn on top
 
Hashing.py
  generate_hashes(peaks)   pairs each peak with later ones -> (hash, time)
  fingerprint(sig)         samples -> hashes (STFT + peaks + hashing)
  match_offsets(...)       small matcher used by the self-test
 
recognizer.py
  build_db(folder)         fingerprint all songs, save fingerprints.pkl
  load_db()                load the database
  identify(sig, sr, db) / identify_hashes(hashes, sr, db)
                           vote on (song, time offset), return the winner
  cut_clip(src, start, length, dst)   save a slice of a WAV
  check_wav(path), fail(msg)          input checks and error messages
 
main.py
  run()                    the demo: load clip, fingerprint, match, plot
  find_db(), pick_file(), app_dir()   locate the database / choose a file
 
samples\               demo clips (WAV)
 
 
WHO WROTE WHAT
--------------

Karim Diaa
  - FFT , Hamming window, STFT                         (shazam_core.py)
    
Amr Ehab, Marwan Waleed
  - Peak picking                                       (Peak.py)

Yehia Ahmed 
  - Hash generation                                    (Hashing.py)

Yehia Ahmed , Karim Diaa
  - Database builder and matcher                       (recognizer.py)

Mohamed Thawry , Hassan Ali
  - Demo program / executable entry                    (main.py)
 

 
