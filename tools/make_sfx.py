# Synthesizes SUBSTRATA's placeholder sound effects and ambient loops (22.05 kHz mono 16-bit WAVs,
# a little bit-crushed for a late-90s feel). Real recorded/designed audio replaces these in the Polish milestone.
# Usage: python make_sfx.py <substrata root>
import os, sys, wave
import numpy as np

SR = 22050
root = sys.argv[1]
rng = np.random.default_rng(1977)


def t(sec):
    return np.arange(int(SR * sec)) / SR


def env(n, attack=0.01, release=0.3):
    e = np.ones(n)
    a = max(1, int(SR * attack))
    r = max(1, int(SR * release))
    e[:a] = np.linspace(0, 1, a)
    if r < n:
        e[-r:] *= np.linspace(1, 0, r) ** 2
    return e


def noise(sec):
    return rng.uniform(-1, 1, int(SR * sec))


def lowpass(x, cutoff):
    # One-pole low-pass; cutoff in Hz (can be an array for sweeps).
    y = np.zeros_like(x)
    c = np.broadcast_to(np.asarray(cutoff, dtype=float), x.shape)
    a = 1 - np.exp(-2 * np.pi * c / SR)
    acc = 0.0
    for i in range(len(x)):
        acc += a[i] * (x[i] - acc)
        y[i] = acc
    return y


def highpass(x, cutoff):
    return x - lowpass(x, cutoff)


def tone(freq, sec, shape="sine"):
    f = np.broadcast_to(np.asarray(freq, dtype=float), (int(SR * sec),))
    ph = 2 * np.pi * np.cumsum(f) / SR
    if shape == "square":
        return np.sign(np.sin(ph))
    if shape == "saw":
        return 2 * ((ph / (2 * np.pi)) % 1) - 1
    return np.sin(ph)


def mix(*parts):
    n = max(len(p) for p in parts)
    out = np.zeros(n)
    for p in parts:
        out[:len(p)] += p
    return out


def pad(x, sec):
    return np.concatenate([x, np.zeros(int(SR * sec))])


def crush(x, bits=10):
    q = 2 ** (bits - 1)
    return np.round(x * q) / q


def save(name, x, peak=0.85, bits=11):
    x = np.asarray(x, dtype=float)
    m = np.max(np.abs(x)) or 1.0
    x = crush(x / m * peak, bits)
    path = os.path.join(root, "audio", name + ".wav")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


# --- monsters: idle, attack, hit, death per family ---------------------------------
def groan(sec, base, wobble):
    tt = t(sec)
    f = base * (1 + 0.15 * np.sin(2 * np.pi * wobble * tt)) * np.linspace(1.05, 0.85, len(tt))
    voice = tone(f, sec, "saw") * 0.6 + tone(f * 2.01, sec, "saw") * 0.25
    breath = lowpass(noise(sec), 900) * 0.5
    return lowpass(voice + breath, 1200) * env(len(tt), 0.15, sec * 0.5)


def chitter(sec, rate, pitch):
    tt = t(sec)
    clicks = (np.sin(2 * np.pi * rate * tt) > 0.85).astype(float)
    body = highpass(noise(sec), pitch) * clicks
    return body * env(len(tt), 0.005, 0.1)


def swish(sec, lo, hi):
    n = int(SR * sec)
    return lowpass(noise(sec), np.linspace(lo, hi, n)) * env(n, 0.02, sec * 0.6)


def thud(sec, freq):
    tt = t(sec)
    return (tone(freq * np.exp(-tt * 8), sec) + lowpass(noise(sec), 400) * 0.6) * np.exp(-tt * 14)


def clank(sec, freqs):
    tt = t(sec)
    ring = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * (6 + i * 3)) for i, f in enumerate(freqs))
    return ring + highpass(noise(sec), 2000) * np.exp(-tt * 60) * 0.8


save("sfx/monster_husks_idle", groan(1.4, 70, 3))
save("sfx/monster_husks_attack", mix(groan(0.5, 95, 9) * 0.6, swish(0.35, 300, 1800)))
save("sfx/monster_husks_hit", mix(thud(0.25, 90), lowpass(noise(0.2), 700) * env(int(SR * 0.2), 0.001, 0.15)))
save("sfx/monster_husks_death", mix(groan(1.6, 60, 2) * np.linspace(1, 0.3, int(SR * 1.6)), thud(0.4, 60)))
save("sfx/monster_scuttlers_idle", chitter(0.7, 38, 2500))
save("sfx/monster_scuttlers_attack", mix(chitter(0.3, 70, 3000), swish(0.25, 800, 4000) * 0.6))
save("sfx/monster_scuttlers_hit", mix(tone(np.linspace(1800, 900, int(SR * 0.18)), 0.18, "square") * env(int(SR * 0.18), 0.001, 0.1) * 0.5, thud(0.15, 200)))
save("sfx/monster_scuttlers_death", mix(tone(np.linspace(2200, 500, int(SR * 0.6)), 0.6, "saw") * env(int(SR * 0.6), 0.005, 0.4) * 0.5, chitter(0.6, 25, 2000)))
save("sfx/monster_drill_thralls_idle", mix(tone(140 + 20 * np.sin(2 * np.pi * 7 * t(1.0)), 1.0, "square") * 0.25 * env(int(SR * 1.0), 0.2, 0.4), chitter(1.0, 11, 1500) * 0.5))
save("sfx/monster_drill_thralls_attack", mix(swish(0.3, 400, 2500), clank(0.3, [520, 780]) * 0.5))
save("sfx/monster_drill_thralls_hit", clank(0.35, [430, 1150, 1720]))
save("sfx/monster_drill_thralls_death", mix(clank(0.8, [310, 620, 930]), thud(0.5, 70)))
save("sfx/monster_bosses_idle", groan(2.0, 48, 1.5))
save("sfx/monster_bosses_attack", mix(groan(0.6, 65, 6), swish(0.4, 200, 1500), thud(0.4, 55)))
save("sfx/monster_bosses_hit", mix(thud(0.3, 70), groan(0.3, 80, 12) * 0.5))
save("sfx/monster_bosses_death", mix(groan(2.6, 40, 1) * np.linspace(1, 0.1, int(SR * 2.6)), thud(0.8, 45)))
# The Foreman over a broken PA: a crackle and a distorted drone.
pa = mix(highpass(noise(1.2), 3000) * (rng.random(int(SR * 1.2)) > 0.97) * 1.0, np.clip(groan(1.2, 110, 5) * 3, -0.6, 0.6))
save("sfx/boss_pa", pa)

# --- player -----------------------------------------------------------------------
save("sfx/player_swing", swish(0.28, 500, 3000))
save("sfx/player_hurt", mix(lowpass(noise(0.25), 600) * env(int(SR * 0.25), 0.005, 0.2), tone(np.linspace(180, 120, int(SR * 0.25)), 0.25, "saw") * 0.4 * env(int(SR * 0.25), 0.005, 0.2)))
save("sfx/player_block", clank(0.4, [610, 1440, 2380]))
save("sfx/player_shot", mix(highpass(noise(0.12), 1200) * np.exp(-t(0.12) * 40), thud(0.3, 110) * 0.8))
save("sfx/player_death", mix(lowpass(noise(1.5), np.linspace(1500, 200, int(SR * 1.5))) * env(int(SR * 1.5), 0.01, 1.2), tone(np.linspace(150, 50, int(SR * 1.5)), 1.5, "saw") * 0.3 * env(int(SR * 1.5), 0.01, 1.2)))
save("sfx/level_up", mix(tone(220, 1.2) * env(int(SR * 1.2), 0.3, 0.8), tone(330, 1.2) * 0.6 * env(int(SR * 1.2), 0.5, 0.7), tone(440 * 1.003, 1.2) * 0.3 * env(int(SR * 1.2), 0.6, 0.6)))
# Patterns by element.
save("sfx/cast_thermal", mix(lowpass(noise(0.6), np.linspace(300, 2500, int(SR * 0.6))) * env(int(SR * 0.6), 0.05, 0.35), tone(np.linspace(90, 160, int(SR * 0.6)), 0.6) * 0.3 * env(int(SR * 0.6), 0.05, 0.3)))
save("sfx/cast_arc", mix(highpass(noise(0.4), 2500) * (rng.random(int(SR * 0.4)) > 0.6) * env(int(SR * 0.4), 0.002, 0.3), tone(np.linspace(1200, 300, int(SR * 0.4)), 0.4, "square") * 0.25 * env(int(SR * 0.4), 0.002, 0.3)))
save("sfx/cast_plain", mix(tone(np.linspace(300, 600, int(SR * 0.7)), 0.7) * env(int(SR * 0.7), 0.1, 0.4), tone(np.linspace(450, 900, int(SR * 0.7)), 0.7) * 0.4 * env(int(SR * 0.7), 0.15, 0.4)))
save("sfx/impact_thermal", mix(lowpass(noise(0.5), 1400) * np.exp(-t(0.5) * 7), thud(0.4, 80)))
save("sfx/impact_arc", mix(highpass(noise(0.25), 3000) * np.exp(-t(0.25) * 20), clank(0.25, [1800, 2600]) * 0.3))
save("sfx/wall_roar", lowpass(noise(1.6), 700 + 300 * np.sin(2 * np.pi * 3 * t(1.6))) * env(int(SR * 1.6), 0.2, 0.6))

# --- items: drop sounds by type, plus an overlay by quality -------------------------
save("sfx/drop_weapon", clank(0.45, [700, 1650, 2900]) * 0.8)
save("sfx/drop_armor", mix(thud(0.35, 95), clank(0.3, [380, 900]) * 0.4))
save("sfx/drop_ring", clank(0.35, [2900, 4100]) * 0.6)
save("sfx/drop_gold", mix(*[np.concatenate([np.zeros(int(SR * k * 0.045)), clank(0.18, [3200 + 200 * k, 4500]) * 0.5]) for k in range(5)]))
save("sfx/drop_glass", mix(clank(0.3, [3600, 5200]) * 0.5, thud(0.1, 300) * 0.3))
save("sfx/drop_paper", lowpass(highpass(noise(0.3), 1200), 5000) * env(int(SR * 0.3), 0.01, 0.2) * 0.5)
save("sfx/drop_core", mix(thud(0.25, 160), clank(0.2, [1300]) * 0.3))
save("sfx/drop_magic", mix(tone(880, 0.9) * env(int(SR * 0.9), 0.05, 0.7) * 0.4, tone(1318, 0.9) * env(int(SR * 0.9), 0.2, 0.6) * 0.25))
# A Relic drop: low, wrong, unmistakable (GDD: players learn to hear a Relic drop).
save("sfx/drop_relic", mix(tone(55, 2.2) * env(int(SR * 2.2), 0.05, 1.6), tone(55 * 1.414, 2.2) * 0.5 * env(int(SR * 2.2), 0.3, 1.4), tone(440 * 1.06, 2.2) * 0.15 * env(int(SR * 2.2), 0.6, 1.0)))

# --- world ---------------------------------------------------------------------------
save("sfx/door_open", mix(lowpass(noise(0.7), 500) * env(int(SR * 0.7), 0.05, 0.4), tone(np.linspace(80, 60, int(SR * 0.7)), 0.7, "saw") * 0.3 * env(int(SR * 0.7), 0.05, 0.4), np.concatenate([np.zeros(int(SR * 0.55)), clank(0.2, [260, 510]) * 0.6])))
save("sfx/door_close", mix(clank(0.4, [210, 430, 650]), thud(0.4, 60)))
save("sfx/container_open", mix(clank(0.25, [900, 1700]) * 0.5, lowpass(noise(0.4), 1200) * env(int(SR * 0.4), 0.02, 0.3) * 0.6))
save("sfx/crate_break", mix(*[np.concatenate([np.zeros(int(SR * k * 0.03)), thud(0.2, 140 + 40 * k) * 0.7]) for k in range(4)], highpass(noise(0.3), 1500) * np.exp(-t(0.3) * 15) * 0.5))
save("sfx/explosion", mix(lowpass(noise(1.4), np.linspace(3000, 150, int(SR * 1.4))) * np.exp(-t(1.4) * 2.5), thud(1.0, 45) * 1.2))
save("sfx/stairs", mix(*[np.concatenate([np.zeros(int(SR * k * 0.22)), thud(0.18, 120) * 0.6]) for k in range(4)]))
save("sfx/portal", mix(tone(np.linspace(110, 330, int(SR * 1.5)), 1.5) * env(int(SR * 1.5), 0.3, 0.8), lowpass(noise(1.5), 900) * env(int(SR * 1.5), 0.4, 0.8) * 0.4))
save("sfx/monolith", mix(tone(41, 2.5) * env(int(SR * 2.5), 0.4, 1.8), tone(82.5, 2.5) * 0.4 * env(int(SR * 2.5), 0.6, 1.6), lowpass(noise(2.5), 300) * 0.3 * env(int(SR * 2.5), 0.2, 2.0)))
save("sfx/pool", mix(lowpass(noise(0.5), np.linspace(1800, 400, int(SR * 0.5))) * env(int(SR * 0.5), 0.01, 0.4), tone(np.linspace(600, 300, int(SR * 0.25)), 0.25) * 0.2))
save("sfx/ui_pickup", clank(0.12, [1500, 2300]) * 0.4)
save("sfx/ui_place", thud(0.12, 220) * 0.5)
save("sfx/ui_coins", mix(*[np.concatenate([np.zeros(int(SR * k * 0.05)), clank(0.15, [3500 + 150 * k]) * 0.4]) for k in range(3)]))

# --- ambient loops -------------------------------------------------------------------
# The Workings: a low drone that never resolves, a far-off rumble, machinery that isn't running.
L = 24.0
tt = t(L)
drone = (np.sin(2 * np.pi * 38 * tt) + 0.6 * np.sin(2 * np.pi * 38.7 * tt) + 0.3 * np.sin(2 * np.pi * 57.1 * tt)) * (0.7 + 0.3 * np.sin(2 * np.pi * tt / L * 2))
rumble = lowpass(noise(L), 120) * 2.5
hiss = lowpass(highpass(noise(L), 3000), 6000) * 0.04
groans = np.zeros(len(tt))
for start in [5.3, 13.8, 19.1]:
    g = groan(2.2, 34, 0.7) * 0.5
    i = int(start * SR)
    groans[i:i + len(g)] += g[:len(groans) - i]
amb = drone * 0.5 + rumble + hiss + groans
fade = int(SR * 1.0)  # crossfade the ends so it loops cleanly
amb[:fade] = amb[:fade] * np.linspace(0, 1, fade) + amb[-fade:] * np.linspace(1, 0, fade)
save("ambient/workings", amb[:-fade], peak=0.5, bits=12)
# Kessler's Reach: wind across the domes, a distant generator.
wind = lowpass(noise(L), 350 + 250 * np.sin(2 * np.pi * tt / 7.0)) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / 11.0))
gen = (np.sin(2 * np.pi * 60 * tt) * 0.15 + np.sin(2 * np.pi * 120 * tt) * 0.05)
town = wind * 2.0 + gen
town[:fade] = town[:fade] * np.linspace(0, 1, fade) + town[-fade:] * np.linspace(1, 0, fade)
save("ambient/town", town[:-fade], peak=0.45, bits=12)
# D1 IS_TRAP: a catch let go, then the spring's twang and the shot leaving the wall.
tw = t(0.6)
twang = tone(np.full(len(tw), 190.0) * (1 + 0.03 * np.sin(2 * np.pi * 14 * tw)), 0.6, "saw") * np.exp(-tw * 7) * 0.5
save("sfx/trap_trigger", mix(clank(0.1, [1400, 2300]) * 0.8, np.concatenate([np.zeros(int(SR * 0.04)), lowpass(twang, 1800)]), np.concatenate([np.zeros(int(SR * 0.06)), swish(0.3, 2500, 600) * 0.7])))
print("done")
