"""Genera los efectos de sonido del tutorial (WAV 16 bit mono, 44.1 kHz) sin dependencias.

Todos son sintéticos y originales, así que no requieren créditos de terceros.
Uso: python -I gen_sounds.py <carpeta_salida>
"""
import math
import os
import random
import struct
import sys
import wave

SR = 44100


def env_adsr(i, n, a=0.01, r=0.1):
    t = i / SR
    dur = n / SR
    if t < a:
        return t / a
    if t > dur - r:
        return max(0.0, (dur - t) / r)
    return 1.0


def write(path, samples):
    with wave.open(path, 'w') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        peak = max(1e-6, max(abs(s) for s in samples))
        k = 0.85 / peak
        w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, s * k)) * 32767)) for s in samples))


def tone(freqs, dur, kind='sine', a=0.005, r=0.08, vib=0.0):
    n = int(SR * dur)
    out = []
    ph = 0.0
    for i in range(n):
        t = i / SR
        f = freqs(t) if callable(freqs) else freqs
        f *= 1 + vib * math.sin(2 * math.pi * 6 * t)
        ph += 2 * math.pi * f / SR
        if kind == 'sine':
            s = math.sin(ph)
        elif kind == 'tri':
            s = 2 / math.pi * math.asin(math.sin(ph))
        else:
            s = 1.0 if math.sin(ph) > 0 else -1.0
            s *= 0.5
        out.append(s * env_adsr(i, n, a, r))
    return out


def mix(*tracks):
    n = max(len(t) for t in tracks)
    return [sum(t[i] if i < len(t) else 0 for t in tracks) for i in range(n)]


def concat(*tracks):
    out = []
    for t in tracks:
        out += t
    return out


def silence(d):
    return [0.0] * int(SR * d)


def rewind():
    """Barrido descendente con trémolo rápido (cinta rebobinando) + chispa final."""
    dur = 1.4
    n = int(SR * dur)
    out = []
    ph1 = ph2 = 0.0
    rnd = random.Random(3)
    for i in range(n):
        t = i / SR
        f = 1400 * (1 - t / dur) ** 1.5 + 180
        ph1 += 2 * math.pi * f / SR
        ph2 += 2 * math.pi * f * 1.5 / SR
        trem = 0.55 + 0.45 * math.sin(2 * math.pi * (28 - 16 * t / dur) * t)
        noise = (rnd.random() * 2 - 1) * 0.25 * (1 - t / dur)
        s = (math.sin(ph1) * 0.6 + math.sin(ph2) * 0.3 + noise) * trem
        out.append(s * env_adsr(i, n, 0.03, 0.25))
    spark = tone(lambda t: 1800 + 2400 * t / 0.25, 0.25, 'tri', 0.002, 0.15)
    return concat(out, [x * 0.6 for x in spark])


def score():
    notes = [523.25, 659.25, 783.99, 1046.5]
    return concat(*[tone(f, 0.11 if k < 3 else 0.35, 'tri', 0.004, 0.06 if k < 3 else 0.25) for k, f in enumerate(notes)])


def score3():
    return concat(score(), [x * 0.8 for x in tone(1318.5, 0.4, 'tri', 0.004, 0.3, vib=0.01)])


def tick():
    a = tone(lambda t: 2200 - 4000 * t, 0.03, 'sine', 0.001, 0.025)
    b = tone(lambda t: 1600 - 3000 * t, 0.03, 'sine', 0.001, 0.025)
    return concat(a, silence(0.47), b, silence(0.47))


def miss():
    return tone(lambda t: 330 - 160 * t / 0.45, 0.45, 'tri', 0.01, 0.15)


def empty():
    return concat(tone(196, 0.18, 'square', 0.005, 0.05), silence(0.05), tone(147, 0.32, 'square', 0.005, 0.15))


def grab():
    return tone(lambda t: 600 + 900 * t / 0.08, 0.08, 'sine', 0.002, 0.04)


def throw():
    rnd = random.Random(7)
    n = int(SR * 0.3)
    out = []
    lp = 0.0
    for i in range(n):
        t = i / SR
        a = 0.08 + 0.5 * (t / 0.3)
        lp += a * ((rnd.random() * 2 - 1) - lp)
        out.append(lp * math.sin(math.pi * t / 0.3))
    return out


def bounce():
    return tone(lambda t: 140 * math.exp(-t * 6) + 60, 0.18, 'sine', 0.001, 0.12)


def press():
    click = tone(lambda t: 3000 - 8000 * t, 0.025, 'square', 0.0005, 0.02)
    return concat(click, tone(880, 0.06, 'sine', 0.002, 0.05))


def hint():
    return concat(tone(880, 0.09, 'sine', 0.004, 0.06), silence(0.04), tone(1174.7, 0.16, 'sine', 0.004, 0.12))


def unlock():
    a = tone(392, 0.16, 'tri', 0.005, 0.05)
    b = tone(523.25, 0.16, 'tri', 0.005, 0.05)
    c = mix(tone(659.25, 0.6, 'tri', 0.005, 0.4), tone(783.99, 0.6, 'tri', 0.005, 0.4))
    return concat(a, b, c)


def win():
    seq = [(523.25, 0.14), (659.25, 0.14), (783.99, 0.14), (1046.5, 0.5)]
    mel = concat(*[tone(f, d, 'tri', 0.005, 0.08) for f, d in seq])
    pad = tone(261.63, len(mel) / SR, 'sine', 0.05, 0.3)
    return mix(mel, [x * 0.4 for x in pad])


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, fn in [('S_Rebobinar', rewind), ('S_Canasta', score), ('S_Triple', score3), ('S_TicTac', tick),
                     ('S_Fallo', miss), ('S_SinTiros', empty), ('S_Agarrar', grab), ('S_Lanzar', throw),
                     ('S_Bote', bounce), ('S_Boton', press), ('S_Pista', hint), ('S_Desbloqueo', unlock),
                     ('S_Victoria', win)]:
        write(os.path.join(out, name + '.wav'), fn())
        print('ok', name)


main()
