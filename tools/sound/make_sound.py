"""Helps with every step of a new sound for CodXe IW5 except the encoding itself: checks the WAV, writes the alias
list row with the full column header, the volume falloff curve and the zone lines, runs the Xbox 360 SDK encoder
with the right settings when you have it, and checks an .xma file before you link it.

Commands:
    python make_sound.py check <in.wav>
        channels, sample rate, bits and length, and whether they fit (known to work: PCM, 16-bit, 44.1 kHz, mono)

    python make_sound.py encode <in.wav> <out.xma> --xma2encode <xma2encode.exe> [--loop]
        runs `xma2encode <in> /TargetFile <out> /Quality 60 /BlockSize 2` (plus /UseLoopPoints with --loop),
        then checks the result as `xma` does

    python make_sound.py xma <file.xma>
        format, channels, rate, samples and bytes per block of an .xma file; the Linker takes 2048-byte blocks

    python make_sound.py alias --mod <mod folder> --alias <alias name> --file <sound path> [--list <list name>]
                         [--volume 0.8] [--dist-min 120] [--dist-max 600] [--flags 0x00002898]
                         [--curve "0,1;0.5,0.75;1,0" --curve-name <name>]
        writes <mod>/assets/soundaliases/<list>.csv (default list name: the alias name) with the full header,
        optionally <mod>/assets/soundaliases/<curve-name>.vfcurve, and prints the lines for zone.txt.
        --file is the path below sound/ without .xma (for example my_mod/beep). It may also name a sound the game
        already has loaded, to point an alias at another stock sound; that route is not yet confirmed on a console.

    python make_sound.py tone <out.wav> [--freq 880] [--seconds 0.3]
        a short test tone, 44.1 kHz mono 16-bit, to try the route with a file of your own

    python make_sound.py --self-test

Example (the menu cursor sound replaced by a new beep, as the Starter Pack's cx_examples does):
    python make_sound.py tone beep.wav --freq 1200
    python make_sound.py encode beep.wav my_mod/assets/sound/my_mod/beep.xma --xma2encode C:\\xdk\\bin\\win32\\xma2encode.exe
    python make_sound.py alias --mod my_mod --alias mouse_over --file my_mod/beep --curve "0,1;0.5,0.75;1,0"
                         --curve-name my_mod_curve
Then link my_mod with ../zone/link_mod.py (or OAT's Linker) and copy mod.ff to the console.

xma2encode is part of the Xbox 360 SDK. It is not included here and is not a public download; we know of no public
replacement. Without it you can still use the ready chime.xma of the Starter Pack's cx_examples. Reusing an .xma
dumped from a zone of your own game files is not yet confirmed on a console.

--flags: 0x00002898 is the value of the 2D menu sound of cx_examples. For other kinds of sound (3D, looping, music), copy the
flags of a dumped stock alias of the same kind. Only the Python standard library is used.
"""
import argparse
import math
import os
import struct
import subprocess
import sys
import tempfile
import wave

# the alias columns as OpenAssetTools reads them (same order as a dumped alias list)
ALIAS_HEADER = ('name,subtitle,secondary,chain,mixer_group,language_variant,file,sequence,vol_min,vol_max,vol_mod,'
                'pitch_min,pitch_max,dist_min,dist_max,velocity_min,flags,master_priority,master_percentage,'
                'slave_percentage,probability,lfe_percentage,center_percentage,start_delay,volume_falloff_curve,'
                'envelop_min,envelop_max,envelop_percentage,speaker_map,file_group,file_exists')
RATE_RANGE = (7988, 48617)  # sample rates of the stock loaded sounds
XMA2_TAG = 0x0166


def check_wav(path):
    """Returns (facts, problems)."""
    try:
        with wave.open(path, 'rb') as w:
            ch, width, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    except wave.Error as e:
        return {}, [f'not a PCM WAV the encoder takes ({e})']
    facts = {'channels': ch, 'bits': width * 8, 'rate': rate, 'seconds': round(n / rate, 3)}
    problems = []
    if width != 2:
        problems.append(f'{width * 8}-bit: save it as 16-bit PCM')
    if ch > 2:
        problems.append(f'{ch} channels: stock loaded sounds have one or two')
    if not RATE_RANGE[0] <= rate <= RATE_RANGE[1]:
        problems.append(f'{rate} Hz is outside {RATE_RANGE[0]}-{RATE_RANGE[1]} Hz (the Linker warns [sound.sampleRate])')
    notes = []
    if ch == 2:
        notes.append('stereo encodes, but mono is the input known to work')
    if rate != 44100 and not problems:
        notes.append('44.1 kHz is the rate known to work')
    facts['notes'] = notes
    return facts, problems


def xma_info(path):
    """Facts of a RIFF XMA2 file: (dict, problems)."""
    d = open(path, 'rb').read()
    if d[:4] != b'RIFF' or d[8:12] != b'WAVE':
        return {}, ['not a RIFF WAVE file']
    o, fmt, chunks = 12, None, []
    while o + 8 <= len(d):
        cid, n = struct.unpack_from('<4sI', d, o)
        chunks.append(cid.decode('latin1'))
        if cid == b'fmt ':
            fmt = d[o + 8:o + 8 + n]
        o += 8 + n + (n & 1)
    if fmt is None or len(fmt) < 32:
        return {'chunks': chunks}, ['no XMA2 format chunk']
    tag, ch, rate = struct.unpack_from('<HHI', fmt, 0)
    samples, per_block = struct.unpack_from('<II', fmt, 24)
    facts = {'format': hex(tag), 'channels': ch, 'rate': rate, 'samples': samples, 'bytes_per_block': per_block,
             'chunks': chunks}
    problems = []
    if tag != XMA2_TAG:
        problems.append(f'format {hex(tag)} is not XMA2 (0x166)')
    data = next((n for cid, n in iter_chunks(d) if cid == b'data'), 0)
    one_block = (data + 2047) // 2048 * 2048  # a file whose data is one block is fine too
    if per_block != 2048 and per_block != one_block and 'iw5r' not in chunks:
        problems.append(f'{per_block} bytes per block: encode with /BlockSize 2 (the Linker refuses it: '
                        '[sound.blockSize])')
    if 'iw5r' in chunks:
        facts['note'] = 'carries the stock record (dumped by the Unlinker); used as it is'
    return facts, problems


def iter_chunks(d):
    o = 12
    while o + 8 <= len(d):
        cid, n = struct.unpack_from('<4sI', d, o)
        yield cid, n
        o += 8 + n + (n & 1)


def alias_row(alias, file, volume=0.8, dist_min=120, dist_max=600, flags='0x00002898', curve='', language='english'):
    cols = ALIAS_HEADER.split(',')
    row = dict.fromkeys(cols, '')
    row.update({'name': alias, 'language_variant': language, 'file': file, 'sequence': '0', 'vol_min': volume,
                'vol_max': volume, 'vol_mod': '4', 'pitch_min': '1', 'pitch_max': '1', 'dist_min': dist_min,
                'dist_max': dist_max, 'velocity_min': '0', 'flags': flags, 'master_priority': '50',
                'master_percentage': '0', 'slave_percentage': '1', 'probability': '1', 'lfe_percentage': '0',
                'center_percentage': '0', 'start_delay': '0', 'volume_falloff_curve': curve, 'envelop_min': '0',
                'envelop_max': '0', 'envelop_percentage': '0'})
    return ','.join(str(row[c]) for c in cols)


def parse_curve(text):
    pts = []
    for pair in text.split(';'):
        x, y = (float(v) for v in pair.split(','))
        pts.append((x, y))
    if pts[0][0] != 0.0 or pts[-1][0] != 1.0 or any(b[0] <= a[0] for a, b in zip(pts, pts[1:])):
        raise SystemExit('curve points need distances rising from 0 to 1, for example "0,1;0.5,0.75;1,0"')
    return pts


def curve_text(pts):
    return 'SNDCURVE\n\n%d\n' % len(pts) + ''.join('%.12f %.12f\n' % p for p in pts)


def write_tone(path, freq=880.0, seconds=0.3, rate=44100):
    n = int(rate * seconds)
    frames = bytearray()
    for i in range(n):
        t = i / rate
        env = min(1.0, t / 0.005) * math.exp(-t * 10.0)
        frames += struct.pack('<h', int(30000 * env * math.sin(2 * math.pi * freq * t)))
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))


def write_alias(mod, alias, file, list_name=None, curve=None, curve_name=None, **kw):
    sa = os.path.join(mod, 'assets', 'soundaliases')
    os.makedirs(sa, exist_ok=True)
    list_name = list_name or alias
    zone = []
    if curve:
        if not curve_name:
            raise SystemExit('give --curve-name with --curve')
        with open(os.path.join(sa, curve_name + '.vfcurve'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(curve_text(parse_curve(curve)))
        zone.append(f'soundcurve,{curve_name}')
    with open(os.path.join(sa, list_name + '.csv'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(ALIAS_HEADER + '\n' + alias_row(alias, file, curve=curve_name or '', **kw) + '\n')
    if os.path.isfile(os.path.join(mod, 'assets', 'sound', file + '.xma')):
        zone.append(f'loadedsound,{file}')
    zone.append(f'sound,{list_name}')
    return zone


def self_test():
    with tempfile.TemporaryDirectory() as d:
        wav = os.path.join(d, 'tone.wav')
        write_tone(wav, 1000, 0.2)
        facts, problems = check_wav(wav)
        assert facts['channels'] == 1 and facts['rate'] == 44100 and facts['bits'] == 16 and not problems, facts
        bad = os.path.join(d, 'bad.wav')
        with wave.open(bad, 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(1)
            w.setframerate(96000)
            w.writeframes(b'\x80' * 100)
        assert len(check_wav(bad)[1]) == 2
        mod = os.path.join(d, 'my_mod')
        os.makedirs(os.path.join(mod, 'assets', 'sound', 'my_mod'))
        # a minimal RIFF XMA2 file: fmt chunk with 2048 bytes per block and a 2048-byte data chunk
        fmt = struct.pack('<HHIIHHH', XMA2_TAG, 1, 44100, 13000, 2, 16, 34) + struct.pack('<HIII', 1, 0, 4096, 2048)
        fmt += b'\0' * (52 - len(fmt))
        body = b'WAVE' + struct.pack('<4sI', b'fmt ', len(fmt)) + fmt + struct.pack('<4sI', b'data', 2048) + b'\0' * 2048
        xma = os.path.join(mod, 'assets', 'sound', 'my_mod', 'beep.xma')
        open(xma, 'wb').write(b'RIFF' + struct.pack('<I', len(body)) + body)
        facts, problems = xma_info(xma)
        assert facts['bytes_per_block'] == 2048 and not problems, (facts, problems)
        big = os.path.join(d, 'big.xma')
        body64 = body.replace(struct.pack('<HIII', 1, 0, 4096, 2048), struct.pack('<HIII', 1, 0, 4096, 65536))
        open(big, 'wb').write(b'RIFF' + struct.pack('<I', len(body64)) + body64)
        assert xma_info(big)[1], 'a 64 KB block layout must be reported'
        zone = write_alias(mod, 'mouse_over', 'my_mod/beep', curve='0,1;0.5,0.75;1,0', curve_name='my_mod_curve')
        assert zone == ['soundcurve,my_mod_curve', 'loadedsound,my_mod/beep', 'sound,mouse_over'], zone
        csv = open(os.path.join(mod, 'assets', 'soundaliases', 'mouse_over.csv'), encoding='utf-8').read().splitlines()
        assert csv[0] == ALIAS_HEADER and len(csv[1].split(',')) == len(ALIAS_HEADER.split(','))
        # the same row as the alias of the Starter Pack's cx_examples, with the names changed
        known = ('mouse_over,,,,,english,cx_examples/chime,0,0.8,0.8,4,1,1,120,600,0,0x00002898,50,0,1,1,0,0,0,'
                  'cx_examples_curve,0,0,0,,,')
        assert csv[1] == known.replace('cx_examples/chime', 'my_mod/beep').replace('cx_examples_curve', 'my_mod_curve')
        curve = open(os.path.join(mod, 'assets', 'soundaliases', 'my_mod_curve.vfcurve'), encoding='utf-8').read()
        assert curve == 'SNDCURVE\n\n3\n0.000000000000 1.000000000000\n0.500000000000 0.750000000000\n' \
                        '1.000000000000 0.000000000000\n'
    print('make_sound self-test passed: WAV check, XMA2 block check, alias row equal to the cx_examples one, curve file')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--self-test':
        return self_test()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    sub.add_parser('check').add_argument('wav')
    pe = sub.add_parser('encode')
    pe.add_argument('wav')
    pe.add_argument('out')
    pe.add_argument('--xma2encode', required=True)
    pe.add_argument('--loop', action='store_true')
    sub.add_parser('xma').add_argument('xma')
    pa = sub.add_parser('alias')
    pa.add_argument('--mod', required=True)
    pa.add_argument('--alias', required=True)
    pa.add_argument('--file', required=True)
    pa.add_argument('--list')
    pa.add_argument('--volume', default='0.8')
    pa.add_argument('--dist-min', default='120')
    pa.add_argument('--dist-max', default='600')
    pa.add_argument('--flags', default='0x00002898')
    pa.add_argument('--curve')
    pa.add_argument('--curve-name')
    pt = sub.add_parser('tone')
    pt.add_argument('out')
    pt.add_argument('--freq', type=float, default=880.0)
    pt.add_argument('--seconds', type=float, default=0.3)
    a = p.parse_args()
    if a.cmd == 'check':
        facts, problems = check_wav(a.wav)
        print(facts)
        for x in problems:
            print('problem: ' + x)
        return 1 if problems else 0
    if a.cmd == 'encode':
        facts, problems = check_wav(a.wav)
        if problems:
            raise SystemExit('fix the WAV first: ' + '; '.join(problems))
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        args = [a.xma2encode, a.wav, '/TargetFile', a.out, '/Quality', '60', '/BlockSize', '2']
        if a.loop:
            args.append('/UseLoopPoints')
        r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
        if r.returncode or not os.path.isfile(a.out):
            print(r.stdout)
            raise SystemExit('xma2encode failed')
        a.xma = a.out
    if a.cmd in ('encode', 'xma'):
        facts, problems = xma_info(a.xma)
        print(facts)
        for x in problems:
            print('problem: ' + x)
        return 1 if problems else 0
    if a.cmd == 'alias':
        zone = write_alias(a.mod, a.alias, a.file, a.list, a.curve, a.curve_name, volume=a.volume,
                           dist_min=a.dist_min, dist_max=a.dist_max, flags=a.flags)
        print('add to zone.txt:\n' + '\n'.join(zone))
        return 0
    if a.cmd == 'tone':
        write_tone(a.out, a.freq, a.seconds)
        print(f'{a.out}: {a.seconds} s, {a.freq} Hz, 44.1 kHz mono 16-bit')
    return 0


if __name__ == '__main__':
    sys.exit(main())
