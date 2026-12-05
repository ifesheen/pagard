"""Pagard promo music v6 (20 s, 120 BPM, bar = 2 s): bright, plucky, 116 BPM, Esfahan-flavoured melody on a santur-like plucked string.
Pure Python (no numpy). python3 synth5.py out.wav   (then ffmpeg -> m4a)
Structure (31.6 s): intro pluck 0-4.1 | groove A 4.1-12.4 | groove B 12.4-20.7 | lift 20.7-26.9 | ending chord + final pluck 26.9-31.6
"""
import array, math, random, sys, wave

SR = 44100; DUR = 20.0; N = int(SR * DUR); BPM = 120; B = 60 / BPM
L = array.array('f', [0.0]) * N; R = array.array('f', [0.0]) * N
random.seed(23)
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)


def add(t0, sig, gl, gr):
    i0 = int(t0 * SR)
    for k, v in enumerate(sig):
        i = i0 + k
        if i >= N: break
        L[i] += v * gl; R[i] += v * gr


def pluck(f, dur=1.4, vel=1.0, bright=0.5):
    """Karplus-Strong string; a short noise burst shaped by the string length, like a santur hammer."""
    p = max(2, int(SR / f)); buf = [random.uniform(-1, 1) * vel for _ in range(p)]
    n = int(SR * dur); out = [0.0] * n; i = 0; last = 0.0
    for k in range(n):
        v = buf[i]; nv = 0.996 * (bright * v + (1 - bright) * 0.5 * (v + buf[(i + 1) % p]))
        buf[i] = nv; i = (i + 1) % p
        out[k] = v * 0.42 * min(1, k / 40)
    return out


def pad(notes, dur, vel=0.12):
    n = int(SR * dur); out = [0.0] * n; fs = [mtof(m) for m in notes]
    for k in range(n):
        t = k / SR; env = min(1, t / 0.6) * min(1, (dur - t) / 0.8)
        s = 0.0
        for j, f in enumerate(fs):
            s += math.sin(2 * math.pi * f * t + j) + 0.3 * math.sin(2 * math.pi * f * 1.003 * t)
        out[k] = s / len(fs) * env * vel
    return out


def bass(f, dur):
    n = int(SR * dur); out = [0.0] * n
    for k in range(n):
        t = k / SR; env = min(1, t / 0.008) * math.exp(-t * 2.6)
        out[k] = (math.sin(2 * math.pi * f * t) + 0.25 * math.sin(4 * math.pi * f * t)) * env * 0.5
    return out


def kick():
    n = int(SR * 0.3); out = [0.0] * n; ph = 0
    for k in range(n):
        t = k / SR; ph += 2 * math.pi * (50 + 95 * math.exp(-t * 30)) / SR
        out[k] = math.sin(ph) * math.exp(-t * 10) * 0.85
    return out


def clap():
    n = int(SR * 0.18); out = [0.0] * n
    for k in range(n):
        t = k / SR; e = sum(math.exp(-(t - d) * 60) for d in (0, .011, .022) if t >= d) * math.exp(-t * 14)
        out[k] = random.uniform(-1, 1) * e * 0.18
    return out


def tick(vel=1.0):
    n = int(SR * 0.04); out = [0.0] * n; last = 0
    for k in range(n):
        x = random.uniform(-1, 1); hp = x - last; last = x
        out[k] = hp * math.exp(-k / SR * 90) * 0.12 * vel
    return out


K, C = kick(), clap()
# D Esfahan-ish: D E F G A Bb C# D (harmonic minor colour, no quarter tones)
chords = [[50, 57, 62, 65], [46, 53, 58, 62], [48, 55, 60, 64], [45, 52, 57, 61]]  # Dm  Bb  C  A
bassn = [38, 34, 36, 33]
mel_a = [74, 72, 70, 69, None, 70, 72, 74, 77, 76, 74, 73, None, 74, 69, None]
mel_b = [81, 79, 77, 76, 77, 76, 74, 73, 74, None, 77, 76, 74, 72, 70, 69]
bar = 4 * B

# intro: lone plucks over a pad
add(0.0, pad(chords[0], 2.1, 0.09), .7, .7)
for i, m in enumerate([69, 74, 77, 81]):
    add(0.25 + i * B / 2 + (i // 4) * 0.05, pluck(mtof(m), 1.6, 0.9 if i % 4 == 0 else 0.6), .55 + .1 * (i % 2), .45)

t0 = 2.0
for bi in range(int((16.0 - t0) / bar) + 1):
    t = t0 + bi * bar
    if t >= 16.0: break
    ci = bi % 4; ch = chords[ci]
    add(t, pad(ch, bar + .2, 0.07 if bi < 4 else 0.09), .6, .6)
    for q in range(4):                                     # kick 1 & 3 (four on the floor in the lift)
        if q in (0, 2) or bi >= 4: add(t + q * B, K, .8, .8)
        if q in (1, 3) and bi >= 1: add(t + q * B, C, .55, .65)
    for e in range(8):
        add(t + e * B / 2, tick(1.0 if e % 2 else .5), .3, .7)
        add(t + e * B / 2, bass(mtof(bassn[ci] + (12 if e in (3, 6) else 0)), B / 2), .75, .75)
    mel = mel_a if bi < 4 else mel_b
    for s in range(4):                                     # melody: 16ths of the bar, 4 notes per bar
        m = mel[(bi % 4) * 4 + s]
        if m: add(t + s * B, pluck(mtof(m), 1.3, .8, .55), .45, .6)
    for s in range(8):                                     # santur-style broken chord in 8ths, soft
        add(t + s * B / 2 + .01, pluck(mtof(ch[(s * 2) % 4] + 12), .6, .28, .4), .7, .35)

# ending: final chord, then a last high pluck on D at the splash
add(16.0, pad([50, 57, 62, 65, 69], 4.0, 0.11), .7, .7)
add(16.0, K, .8, .8)
for i, m in enumerate([62, 65, 69, 74, 77, 81]):
    add(16.0 + i * 0.09, pluck(mtof(m), 2.4, .7), .4 + .1 * (i % 3), .6 - .1 * (i % 3))
add(18.0, pluck(mtof(86), 2.2, .6), .5, .5)

# simple stereo delay + soft limiter
d = int(SR * B * .75)
for i in range(d, N):
    L[i] += R[i - d] * .18; R[i] += L[i - d] * .18
peak = max(max(abs(x) for x in L), max(abs(x) for x in R)) or 1
g = 0.89 / peak
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
fade = int(SR * 1.2)
frames = bytearray()
for i in range(N):
    f = min(1, (N - i) / fade)
    l = math.tanh(L[i] * g * 1.1) * f; r = math.tanh(R[i] * g * 1.1) * f
    frames += int(l * 32000).to_bytes(2, 'little', signed=True) + int(r * 32000).to_bytes(2, 'little', signed=True)
w.writeframes(bytes(frames)); w.close()
print('ok', DUR)
