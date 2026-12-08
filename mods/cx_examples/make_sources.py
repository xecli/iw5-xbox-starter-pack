"""Writes the source files of the cx_examples mod for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python make_sources.py

Every value below was chosen for this example; nothing is taken from the game's files. Asset names of the game
(the smoke grenade effect, the Dome vision file, the menu sound alias, two menu string keys, the loading-screen
tips table) are only used as names, so that the mod's own asset replaces the game's asset of that name.

Written (next to this file):
  assets/english/localizedstrings/mod.str   E1 strings: "CREATE A CLASS (CX EXAMPLES)" and four loading-screen tips
  assets/vision/mp_dome.vision              E2 vision: Dome in warm amber
  assets/sound/cx_examples/chime.wav        E3 sound: a two-note chime, 44.1 kHz mono (encoded to .xma by build.py)
  assets/soundaliases/mouse_over.csv        E3 alias: the menu cursor sound plays the chime
  assets/soundaliases/cx_examples_curve.vfcurve   the chime's volume falloff curve (a new asset)
  assets/fx/smoke/smoke_grenade_11sec_mp.json     E4 effect: smoke grenades make a green cloud
  loose/mp/didyouknow.csv                   E5 string table: every loading-screen tip is one of the four tips
Only the Python standard library is used.
"""
import json
import math
import os
import struct
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.path.join(HERE, 'assets')

# E1: two keys the main Multiplayer menu draws for "Create a Class", and four new keys for E5
STRINGS = {
    'MENU_CREATE_A_CLASS_CAPS': 'CREATE A CLASS (CX EXAMPLES)',
    'MPUI_CREATE_A_CLASS_CAP': 'CREATE A CLASS (CX EXAMPLES)',
    'CX_EXAMPLES_TIP_1': 'CX EXAMPLES: a new string in mod.str, picked by a loose mp/didyouknow.csv.',
    'CX_EXAMPLES_TIP_2': 'CX EXAMPLES: Dome is amber - vision/mp_dome.vision in mod.ff.',
    'CX_EXAMPLES_TIP_3': 'CX EXAMPLES: smoke grenades make a green cloud - an own effect in mod.ff.',
    'CX_EXAMPLES_TIP_4': 'CX EXAMPLES: the menu cursor plays a chime - an own sound in mod.ff.',
}
TIP_ROWS = 55  # rows of the tips table the loading screen picks from; each row names one of the four tips

# E2: vision file values (the game's vision keys; values chosen for a strong, warm amber grade)
VISION = [
    ('r_glow', '0'), ('r_glowRadius0', '0'), ('r_glowBloomCutoff', '0.9'), ('r_glowBloomDesaturation', '0'),
    ('r_glowBloomIntensity0', '0'), ('r_filmEnable', '1'), ('r_filmContrast', '1.15'), ('r_filmBrightness', '0.02'),
    ('r_filmDesaturation', '0.35'), ('r_filmDesaturationDark', '0.2'), ('r_filmInvert', '0'),
    ('r_filmLightTint', '1.7 1.15 0.45'), ('r_filmMediumTint', '1.5 1.0 0.45'), ('r_filmDarkTint', '1.1 0.7 0.35'),
    ('r_primaryLightUseTweaks', '0'), ('r_primaryLightTweakDiffuseStrength', '1'),
    ('r_primaryLightTweakSpecularStrength', '1'),
]

# E3: the alias columns as OpenAssetTools reads them; the row: a 2D menu sound at 0.8 volume
ALIAS_HEADER = ('name,subtitle,secondary,chain,mixer_group,language_variant,file,sequence,vol_min,vol_max,vol_mod,'
                'pitch_min,pitch_max,dist_min,dist_max,velocity_min,flags,master_priority,master_percentage,'
                'slave_percentage,probability,lfe_percentage,center_percentage,start_delay,volume_falloff_curve,'
                'envelop_min,envelop_max,envelop_percentage,speaker_map,file_group,file_exists')
ALIAS_ROW = ('mouse_over,,,,,english,cx_examples/chime,0,0.8,0.8,4,1,1,120,600,0,0x00002898,50,0,1,1,0,0,0,'
             'cx_examples_curve,0,0,0,,,')
CURVE = [(0.0, 1.0), (0.5, 0.75), (1.0, 0.0)]


def chime(path, rate=44100):
    """Two notes (B5, then E6), each with a fast attack and an exponential decay, a little of the octave mixed in."""
    notes = [(987.77, 0.0, 0.16), (1318.51, 0.07, 0.22)]  # frequency, start (s), length (s)
    n = int(rate * 0.30)
    out = [0.0] * n
    for f, start, length in notes:
        s0 = int(start * rate)
        for i in range(int(length * rate)):
            t = i / rate
            env = min(1.0, t / 0.004) * math.exp(-t * 18.0)
            v = env * (math.sin(2 * math.pi * f * t) + 0.25 * math.sin(4 * math.pi * f * t))
            if s0 + i < n:
                out[s0 + i] += 0.42 * v
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1.0, min(1.0, v)) * 32000)) for v in out))


def f32(v):
    """The value as the game stores it (32-bit float), so the zone reads back exactly as written."""
    return struct.unpack('<f', struct.pack('<f', v))[0]


def rng(base, amplitude):
    return {'base': base, 'amplitude': amplitude}


def vis(alpha, size):
    """One visual state sample: colour as [alpha, red, green, blue] (bytes in the Xbox order), size in units."""
    color = [alpha, 40, 235, 70]
    return {'base': {'color': color, 'rotationDelta': 0.0, 'rotationTotal': 0.0, 'size': [size, size], 'scale': 0.0},
            'amplitude': {'color': color, 'rotationDelta': 0.0, 'rotationTotal': 0.0, 'size': [size * 0.25, size * 0.25],
                          'scale': 0.0}}


def effect():
    """One looping element: 110 green puffs, one every 100 ms, spread over a 140 x 140 x 70 unit box; each grows from
    30 to 100 units, fades in and out over 2.6 to 3.8 seconds. Drawn with the game's white smoke sprite sheet (a
    material it always has loaded: used by name, not copied)."""
    zero3 = [rng(0.0, 0.0) for _ in range(3)]
    still = {'velocity': {'base': [0.0, 0.0, 0.0], 'amplitude': [0.0, 0.0, 0.0]},
             'totalDelta': {'base': [0.0, 0.0, 0.0], 'amplitude': [0.0, 0.0, 0.0]}}
    interval, count = 100, 110
    elem = {
        'type': 'sprite_billboard',
        'flags': 0x42,  # spawn relative to the effect, run relative to the spawn point; no velocity, no gravity
        'spawnLooping': {'intervalMsec': interval, 'count': count},
        'spawnRange': rng(0.0, 0.0), 'fadeInRange': rng(0.0, 0.0), 'fadeOutRange': rng(0.0, 0.0),
        'spawnFrustumCullRadius': 0.0, 'spawnDelayMsec': rng(0, 0), 'lifeSpanMsec': rng(2600, 1200),
        'spawnOrigin': [rng(-70.0, 140.0), rng(-70.0, 140.0), rng(0.0, 70.0)],
        'spawnOffsetRadius': rng(0.0, 0.0), 'spawnOffsetHeight': rng(0.0, 0.0),
        'spawnAngles': zero3, 'angularVelocity': zero3,
        'initialRotation': rng(f32(-math.pi), f32(2 * math.pi)),  # any start angle
        'gravity': rng(0.0, 0.0), 'reflectionFactor': rng(1.0, 0.0),
        # the sprite sheet has 8 x 4 pictures: a random one per puff, not animated
        'atlas': {'behavior': 1, 'index': 0, 'fps': 0, 'loopCount': 0, 'colIndexBits': 3, 'rowIndexBits': 2,
                  'entryCount': 32},
        'velSamples': [{'local': still, 'world': still}, {'local': still, 'world': still}],
        'visSamples': [vis(0, 30.0), vis(190, 70.0), vis(0, 100.0)],
        'visuals': ['gfx_smk_white_atlas'],
        'collBounds': {'midPoint': [0.0, 0.0, 0.0], 'halfSize': [0.0, 0.0, 0.0]},
        'emitDist': rng(1.0, 0.0), 'emitDistVariance': rng(0.0, 0.0),
        'sortOrder': 0, 'lightingFrac': 0, 'useItemClip': 0, 'fadeInfo': 0, 'randomSeed': 0,
    }
    return {'_type': 'fx', '_version': 1, '_game': 'iw5xenon', 'flags': 1,
            'msecLoopingLife': interval * (count - 1),
            'occlusionQueryDepthBias': 0.0, 'occlusionQueryFadeIn': 0, 'occlusionQueryFadeOut': 0,
            'occlusionQueryScaleRange': rng(1.0, 0.0), 'looping': [elem], 'oneShot': [], 'emission': []}


def write(rel, text, root=A):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='\n', encoding='utf-8') as f:
        f.write(text)


def main():
    s = ['VERSION             "1"', 'FILENOTES           "cx_examples: strings of the CodXe IW5 Starter Pack example"', '']
    for k, v in STRINGS.items():
        s += [f'REFERENCE           {k}', f'LANG_ENGLISH        "{v}"', '']
    write('english/localizedstrings/mod.str', '\n'.join(s + ['ENDMARKER']) + '\n')
    write('vision/mp_dome.vision', ''.join(f'{k:<38}"{v}"\n' for k, v in VISION))
    chime(os.path.join(A, 'sound', 'cx_examples', 'chime.wav'))
    write('soundaliases/mouse_over.csv', ALIAS_HEADER + '\n' + ALIAS_ROW + '\n')
    write('soundaliases/cx_examples_curve.vfcurve',
          'SNDCURVE\n\n%d\n' % len(CURVE) + ''.join('%.12f %.12f\n' % p for p in CURVE))
    write('fx/smoke/smoke_grenade_11sec_mp.json', json.dumps(effect(), indent=4) + '\n')
    tips = [f'@CX_EXAMPLES_TIP_{i % 4 + 1}' for i in range(TIP_ROWS)]
    write('mp/didyouknow.csv', '\n'.join(tips) + '\n', root=os.path.join(HERE, 'loose'))
    print('sources written under ' + HERE)


if __name__ == '__main__':
    main()
