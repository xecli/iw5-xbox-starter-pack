"""Converts a Plutonium IW5 .iwd into a CodXe IW5 mod folder, in one step.

    python tools/convert_iwd.py <file.iwd> [more.iwd ...] --out <mods folder> [--name <mod name>]
                                [--gsc-tool <gsc-tool.exe>]

  <file.iwd>   one or more .iwd files (zip archives)
  --out        the folder the mod folder is made in (for example a local copy of _codxe\\games\\iw5\\mods)
  --name       the mod folder's name; without it every .iwd gets its own folder, named after the file. With it all
               the .iwd files go into that one folder, and a later file wins where two carry the same path
  --gsc-tool   gsc-tool 1.4.10 (https://github.com/xensik/gsc-tool); with it the .gsc files are built into .gscbin
               by tools/build_script.py. Without it they are copied to <mod name>_source next to the mod folder

What is converted:
  images/<name>.iwi   to images/<name>.dds: IWI version 8 (IW5), DXT1, DXT3, DXT5, DXN and the uncompressed forms,
                      2D and cube, written as a legacy .dds (no DX10 header) with the levels largest first. An image
                      stored without mip levels gets a full chain made here (box filter; DXT levels are decoded and
                      encoded again with a simple range fit, so the small levels are of basic quality)
  *.gsc               to <path>.gscbin with --gsc-tool (see above)
  rawfiles            vision/*.vision, *.cfg, *.csv, *.txt in a folder, *.arena: copied to the same path
What is not: sounds (the Xbox 360 game reads no loose sound; the files are copied to <mod name>_source for a mod.ff
build), and every other file. Each file gets a line in the report, which is printed and written to
CONVERT_REPORT.txt in the mod folder. The exit code is 0 unless an archive could not be read, an entry had an
unsafe path, or a script failed to build. Only the Python standard library is used.
"""
import argparse
import os
import re
import struct
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))

# Limits of the console side (CodXe IW5 docs, "Mods" and "Images folder").
MAX_NAME = 42                 # FATX: file and folder names
MAX_FILE_BYTES = 4 << 20      # one loose file
MAX_CUBE_FILE_BYTES = 8 << 20  # one loose cube .dds
MAX_LOADED_BYTES = 8 << 20    # all rawfiles and string tables of a launch together
MAX_IMAGES = 256              # loose .dds files per launch (CodXe IW5 1.0.0)
MAX_DIMENSION = 8192
MAX_LEVELS = 16
MAX_CSV_COLUMNS = 256
MAX_CSV_CELLS = 16384
MAX_ENTRY_BYTES = 64 << 20    # an archive entry larger than this is not unpacked

FATX_BAD = set('<>:"/\\|?*')
SAFE_NAME = re.compile(r'^[A-Za-z0-9_.-]+$')

# IWI version 8 (IW5): 'IWi', version, then flags u32, format i8, unused i8, width/height/depth u16, four u32 file
# sizes. The levels follow smallest first; a cube level holds its six faces one after the other.
IWI_HEADER = 32
IWI_NOMIPMAPS = 1 << 1
IWI_MAPTYPE_CUBE = 1 << 16
IWI_MAPTYPE_3D = 1 << 17
IWI_VERSIONS = {5: 'Call of Duty 2', 6: 'Call of Duty 4 / World at War', 8: 'IW4 / IW5', 13: 'Black Ops',
                27: 'Black Ops 2'}
# format byte: (name, kind, bytes per texel or per 4x4 block)
IWI_FORMATS = {
    0x1: ('ARGB32', 'raw', 4), 0x2: ('RGB24', 'raw', 3), 0x3: ('GA16', 'raw', 2), 0x4: ('G8', 'raw', 1),
    0x5: ('A8', 'raw', 1), 0xB: ('DXT1', 'dxt', 8), 0xC: ('DXT3', 'dxt', 16), 0xD: ('DXT5', 'dxt', 16),
    0xE: ('DXN', 'dxt', 16),
}
FOURCC = {'DXT1': b'DXT1', 'DXT3': b'DXT3', 'DXT5': b'DXT5', 'DXN': b'ATI2'}

RAW_EXTENSIONS = ('.vision', '.cfg', '.csv', '.arena')
SOUND_EXTENSIONS = ('.wav', '.mp3', '.flac', '.ogg', '.xma')


class Skip(Exception):
    """A file that cannot be converted; the text is the reason for the report."""


# ---- levels ----------------------------------------------------------------------------------------------------

def level_count(width, height):
    n = 1
    while (width >> n) or (height >> n):
        n += 1
    return n


def level_dims(width, height, level):
    return max(1, width >> level), max(1, height >> level)


def level_bytes(kind, unit, width, height):
    if kind == 'dxt':
        return max(1, (width + 3) // 4) * max(1, (height + 3) // 4) * unit
    return width * height * unit


def box_half(pixels, width, height, channels=4):
    """The next smaller level of a texel array: every texel the mean of the (up to) four it covers."""
    w2, h2 = max(1, width // 2), max(1, height // 2)
    out = bytearray(w2 * h2 * channels)
    o = 0
    for y in range(h2):
        r0 = min(2 * y, height - 1) * width
        r1 = min(2 * y + 1, height - 1) * width
        for x in range(w2):
            x0 = min(2 * x, width - 1)
            x1 = min(2 * x + 1, width - 1)
            a, b, c, d = (r0 + x0) * channels, (r0 + x1) * channels, (r1 + x0) * channels, (r1 + x1) * channels
            for k in range(channels):
                out[o] = (pixels[a + k] + pixels[b + k] + pixels[c + k] + pixels[d + k] + 2) >> 2
                o += 1
    return out, w2, h2


def to_bgra(name, data):
    """An uncompressed IWI level as B8G8R8A8 (the byte order of a .dds A8R8G8B8)."""
    if name == 'ARGB32':
        return bytes(data)
    n = len(data) // {'RGB24': 3, 'GA16': 2, 'G8': 1, 'A8': 1}[name]
    out = bytearray(b'\xff' * (n * 4))
    if name == 'RGB24':
        out[0::4], out[1::4], out[2::4] = data[0::3], data[1::3], data[2::3]
    elif name == 'GA16':
        out[0::4] = out[1::4] = out[2::4] = data[0::2]
        out[3::4] = data[1::2]
    elif name == 'G8':
        out[0::4] = out[1::4] = out[2::4] = data
    else:
        out[0::4] = out[1::4] = out[2::4] = bytes(n)
        out[3::4] = data
    return bytes(out)


# ---- DXT (only used to make the levels an image was stored without) --------------------------------------------

def _c565(c):
    r, g, b = c >> 11, (c >> 5) & 63, c & 31
    return ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))


def _to565(r, g, b):
    return ((r * 31 + 127) // 255 << 11) | ((g * 63 + 127) // 255 << 5) | ((b * 31 + 127) // 255)


def _colour_palette(c0, c1, four):
    p0, p1 = _c565(c0), _c565(c1)
    if four:
        return (p0 + (255,), p1 + (255,),
                tuple((2 * a + b + 1) // 3 for a, b in zip(p0, p1)) + (255,),
                tuple((a + 2 * b + 1) // 3 for a, b in zip(p0, p1)) + (255,))
    return p0 + (255,), p1 + (255,), tuple((a + b) // 2 for a, b in zip(p0, p1)) + (255,), (0, 0, 0, 0)


def _alpha_palette(a0, a1):
    if a0 > a1:
        return [a0, a1] + [((7 - i) * a0 + i * a1 + 3) // 7 for i in range(1, 7)]
    return [a0, a1] + [((5 - i) * a0 + i * a1 + 2) // 5 for i in range(1, 5)] + [0, 255]


def _decode_alpha_block(block):
    pal = _alpha_palette(block[0], block[1])
    bits = int.from_bytes(block[2:8], 'little')
    return [pal[(bits >> (3 * i)) & 7] for i in range(16)]


def _encode_alpha_block(values):
    hi, lo = max(values), min(values)
    if hi == lo:
        return bytes((hi, lo)) + bytes(6)
    pal = _alpha_palette(hi, lo)
    bits = 0
    for i, v in enumerate(values):
        best = min(range(8), key=lambda k: abs(pal[k] - v))
        bits |= best << (3 * i)
    return bytes((hi, lo)) + bits.to_bytes(6, 'little')


def _encode_colour_block(texels, dxt1):
    """Range fit: the two end colours are the corners of the block's colour box."""
    cut = dxt1 and any(t[3] < 128 for t in texels)
    solid = [t for t in texels if not (cut and t[3] < 128)]
    if not solid:
        return struct.pack('<HHI', 0, 0, 0xFFFFFFFF)
    hi = _to565(max(t[0] for t in solid), max(t[1] for t in solid), max(t[2] for t in solid))
    lo = _to565(min(t[0] for t in solid), min(t[1] for t in solid), min(t[2] for t in solid))
    if hi < lo:
        hi, lo = lo, hi
    if cut:
        c0, c1 = lo, hi          # c0 <= c1: three colours and a transparent one
        pal = _colour_palette(c0, c1, False)[:3]
    elif hi == lo:
        return struct.pack('<HHI', hi, lo, 0)
    else:
        c0, c1 = hi, lo          # c0 > c1: four colours
        pal = _colour_palette(c0, c1, True)
    bits = 0
    for i, t in enumerate(texels):
        if cut and t[3] < 128:
            best = 3
        else:
            best = min(range(len(pal)), key=lambda k: (pal[k][0] - t[0]) ** 2 + (pal[k][1] - t[1]) ** 2 +
                       (pal[k][2] - t[2]) ** 2)
        bits |= best << (2 * i)
    return struct.pack('<HHI', c0, c1, bits)


def dxt_decode(name, width, height, data):
    """A DXT level as R, G, B, A bytes (DXN: its two channels in R and G)."""
    out = bytearray(width * height * 4)
    unit = 8 if name == 'DXT1' else 16
    pos = 0
    for by in range(0, height, 4):
        for bx in range(0, width, 4):
            block = data[pos:pos + unit]
            pos += unit
            if name == 'DXN':
                first, second = _decode_alpha_block(block[0:8]), _decode_alpha_block(block[8:16])
                texels = [(first[i], second[i], 0, 255) for i in range(16)]
            else:
                c0, c1, bits = struct.unpack('<HHI', block[unit - 8:unit])
                pal = _colour_palette(c0, c1, name != 'DXT1' or c0 > c1)
                texels = [pal[(bits >> (2 * i)) & 3] for i in range(16)]
                if name == 'DXT3':
                    a = int.from_bytes(block[0:8], 'little')
                    texels = [t[:3] + (((a >> (4 * i)) & 15) * 17,) for i, t in enumerate(texels)]
                elif name == 'DXT5':
                    a = _decode_alpha_block(block[0:8])
                    texels = [t[:3] + (a[i],) for i, t in enumerate(texels)]
            for i, t in enumerate(texels):
                x, y = bx + (i & 3), by + (i >> 2)
                if x < width and y < height:
                    o = (y * width + x) * 4
                    out[o:o + 4] = bytes(t)
    return out


def dxt_encode(name, width, height, pixels):
    out = bytearray()
    for by in range(0, max(height, 1), 4):
        for bx in range(0, max(width, 1), 4):
            texels = []
            for i in range(16):
                o = (min(by + (i >> 2), height - 1) * width + min(bx + (i & 3), width - 1)) * 4
                texels.append(tuple(pixels[o:o + 4]))
            if name == 'DXN':
                out += _encode_alpha_block([t[0] for t in texels]) + _encode_alpha_block([t[1] for t in texels])
                continue
            if name == 'DXT3':
                a = 0
                for i, t in enumerate(texels):
                    a |= ((t[3] + 8) // 17) << (4 * i)
                out += a.to_bytes(8, 'little')
            elif name == 'DXT5':
                out += _encode_alpha_block([t[3] for t in texels])
            out += _encode_colour_block(texels, name == 'DXT1')
    return bytes(out)


# ---- IWI to DDS ------------------------------------------------------------------------------------------------

def dds_header(name, width, height, levels, cube, top_bytes):
    """The legacy 124-byte header behind 'DDS ' that CodXe IW5's image replacement reads."""
    flags = 0x1 | 0x2 | 0x4 | 0x1000 | (0x20000 if levels > 1 else 0)
    caps, caps2 = 0x1000, 0
    if levels > 1:
        caps |= 0x8 | 0x400000
    if cube:
        caps |= 0x8
        caps2 = 0x200 | 0xFC00
    if name in FOURCC:
        flags |= 0x80000
        pitch = top_bytes
        pixel_format = struct.pack('<II4s5I', 32, 0x4, FOURCC[name], 0, 0, 0, 0, 0)
    else:
        flags |= 0x8
        pitch = width * 4
        pixel_format = struct.pack('<II4s5I', 32, 0x41, b'\0\0\0\0', 32, 0x00FF0000, 0x0000FF00, 0x000000FF,
                                   0xFF000000)
    return (b'DDS ' + struct.pack('<7I', 124, flags, height, width, pitch, 0, levels) + bytes(44) + pixel_format +
            struct.pack('<5I', caps, caps2, 0, 0, 0))


def iwi_to_dds(data):
    """Returns (dds bytes, description, notes). Raises Skip with the reason when the file cannot be converted."""
    if len(data) < 4 or data[:3] != b'IWi':
        raise Skip('not an IWI file')
    version = data[3]
    if version != 8:
        game = IWI_VERSIONS.get(version)
        raise Skip(f'IWI version {version}' + (f' ({game})' if game else '') +
                   ': only version 8 (IW5) is converted')
    if len(data) < IWI_HEADER:
        raise Skip('IWI header cut short')
    flags, fmt, _, width, height, depth = struct.unpack_from('<IbbHHH', data, 4)
    if flags & IWI_MAPTYPE_3D:
        raise Skip('a 3D (volume) or 1D image: the loose image path takes 2D and cube images only')
    cube = bool(flags & IWI_MAPTYPE_CUBE)
    faces = 6 if cube else 1
    if fmt not in IWI_FORMATS:
        raise Skip(f'IWI format {fmt:#x} is not converted (wavelet and the DXT-as-luminance/alpha forms have no '
                   f'.dds form the console reads)')
    name, kind, unit = IWI_FORMATS[fmt]
    if not width or not height or width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise Skip(f'{width}x{height}: outside 1..{MAX_DIMENSION}')
    if cube and width != height:
        raise Skip(f'a cube image with faces of {width}x{height}: faces must be square')
    full = level_count(width, height)
    if full > MAX_LEVELS:
        raise Skip(f'{full} levels: more than {MAX_LEVELS}')
    stored = 1 if flags & IWI_NOMIPMAPS else full
    notes = []

    # levels[face][level], read from the smallest stored level up
    levels = [[None] * stored for _ in range(faces)]
    pos = IWI_HEADER
    for level in range(stored - 1, -1, -1):
        w, h = level_dims(width, height, level)
        size = level_bytes(kind, unit, w, h)
        for face in range(faces):
            if pos + size > len(data):
                raise Skip(f'cut short: level {level} needs {size} bytes at offset {pos}, the file has {len(data)}')
            levels[face][level] = data[pos:pos + size]
            pos += size
    if pos != len(data):
        raise Skip(f'{len(data) - pos} bytes more than its header describes ({name} {width}x{height}, {stored} '
                   f'level(s)): not read as it may be a different layout')

    if kind == 'raw':
        levels = [[to_bgra(name, lv) for lv in face] for face in levels]
        if name != 'ARGB32':
            notes.append(f'{name} written as A8R8G8B8: it is used only where the console holds the image as '
                         f'A8R8G8B8')
        out_name = 'A8R8G8B8'
    else:
        out_name = name

    # A cube of 16 texels or less on a side with more than one level is refused by the console; larger cubes keep
    # the levels the IWI has (the stock skies have one, and more are not used).
    if cube:
        if width <= 16 and stored > 1:
            levels = [face[:1] for face in levels]
            notes.append('a cube of 16 texels or less: only the top level is written')
    elif stored < full:
        for face in levels:
            w, h = width, height
            if kind == 'raw':
                pixels = face[0]
                while len(face) < full:
                    pixels, w, h = box_half(pixels, w, h)
                    face.append(bytes(pixels))
            else:
                pixels = dxt_decode(name, w, h, face[0])
                while len(face) < full:
                    pixels, w, h = box_half(pixels, w, h)
                    face.append(dxt_encode(name, w, h, pixels))
        notes.append(f'stored without mip levels: {full - stored} smaller level(s) made here' +
                     (' (decoded and encoded again, basic quality)' if kind == 'dxt' else ' (box filter)'))

    count = len(levels[0])
    body = b''.join(b''.join(face) for face in levels)
    dds = dds_header(out_name, width, height, count, cube, len(levels[0][0])) + body
    limit = MAX_CUBE_FILE_BYTES if cube else MAX_FILE_BYTES
    if len(dds) > limit and cube and count > 1:
        levels = [face[:1] for face in levels]
        count = 1
        dds = dds_header(out_name, width, height, 1, True, len(levels[0][0])) + b''.join(f[0] for f in levels)
        notes.append('only the top level is written: with its levels the file is over 8 MB')
    if len(dds) > limit:
        raise Skip(f'{out_name} {width}x{height} is {len(dds)} bytes as a .dds: over the {limit >> 20} MB limit of '
                   f'a loose {"cube " if cube else ""}image; put it in a mod.ff')
    what = f'{"cube " if cube else ""}{out_name} {width}x{height}, {count} level(s), {len(dds)} bytes'
    return dds, what, notes


# ---- the archive -----------------------------------------------------------------------------------------------

def unsafe_entry(name):
    """The reason an archive entry's path is not taken, or None."""
    n = name.replace('\\', '/')
    if n.startswith('/'):
        return 'an absolute path'
    if re.match(r'^[A-Za-z]:', n):
        return 'a drive letter'
    parts = n.split('/')
    if '..' in parts:
        return 'a ".." in the path'
    if any(ord(c) < 32 for c in n):
        return 'a control character in the path'
    return None


def name_problem(rel):
    """Why a path cannot be on the console's disk (FATX), or None."""
    for part in rel.split('/'):
        if not part or part in ('.', '..'):
            return 'an empty path part'
        if len(part) > MAX_NAME:
            return f'"{part}" is {len(part)} characters: names on the console are at most {MAX_NAME}'
        if FATX_BAD & set(part):
            return f'"{part}" has a character the console disk does not allow'
    return None


def csv_problem(data):
    try:
        text = data.decode('utf-8', 'replace')
    except Exception:
        return 'unreadable'
    rows = [r for r in text.replace('\r', '').split('\n') if r]
    if not rows:
        return 'no rows'
    columns = max(r.count(',') + 1 for r in rows)
    if columns > MAX_CSV_COLUMNS:
        return f'{columns} columns: more than {MAX_CSV_COLUMNS}'
    if columns * len(rows) > MAX_CSV_CELLS:
        return f'{columns * len(rows)} cells: more than {MAX_CSV_CELLS}'
    return None


def sanitize(stem):
    name = re.sub(r'[^A-Za-z0-9_.-]+', '_', stem).strip('._') or 'mod'
    return name[:MAX_NAME].rstrip('._') or 'mod'


class Mod:
    def __init__(self, out, name, gsc_tool):
        self.name = name
        self.folder = os.path.join(out, name)
        self.source_name = name[:MAX_NAME - 7] + '_source'
        self.source = os.path.join(out, self.source_name)
        self.gsc_tool = gsc_tool
        self.lines = []
        self.written = {}        # lower-case path in the mod folder -> archive it came from
        self.images = 0
        self.raw_bytes = 0
        self.hard = False
        self.counts = {}

    def report(self, status, source, text):
        self.counts[status] = self.counts.get(status, 0) + 1
        self.lines.append(f'{status:<14}{source}: {text}')

    def write(self, base, rel, data):
        path = os.path.join(base, *rel.split('/'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
        return path

    def taken(self, rel, archive):
        """Notes the output path; returns a text when an earlier archive already wrote it."""
        before = self.written.get(rel.lower())
        self.written[rel.lower()] = archive
        return f' (replaces the one from {before})' if before and before != archive else ''

    def image(self, archive, entry, data):
        stem = os.path.basename(entry)[:-4]
        rel = f'images/{stem.lower()}.dds'
        problem = name_problem(rel)
        if problem:
            return self.report('skipped', entry, problem + ' (an image name of more than 38 characters cannot be a '
                               'loose file; put it in a mod.ff)')
        dds, what, notes = iwi_to_dds(data)
        if not SAFE_NAME.match(stem):
            notes.append('the name has characters other than letters, digits and _ - . : it may not copy to the '
                         'console')
        again = self.taken(rel, archive)
        if not again:
            self.images += 1
        self.write(self.folder, rel, dds)
        self.report('warn' if notes else 'converted', entry, f'-> {rel}: {what}{again}' +
                    ''.join(f'; {n}' for n in notes))

    def raw(self, archive, entry, rel, data):
        problem = name_problem(rel)
        if problem:
            return self.report('skipped', entry, problem)
        if len(data) > MAX_FILE_BYTES:
            return self.report('skipped', entry, f'{len(data)} bytes: a loose file is at most 4 MB')
        notes = []
        if rel.lower().endswith('.csv'):
            problem = csv_problem(data)
            if problem:
                return self.report('skipped', entry, f'string table refused by the console: {problem}')
            notes.append('a string table is read comma-separated, without quoting')
        if rel.lower().endswith('.arena'):
            notes.append('an arena file replaces the whole map list and hides the DLC maps of other installs')
        again = self.taken(rel, archive)
        self.raw_bytes += len(data)
        self.write(self.folder, rel, data)
        self.report('warn' if rel.lower().endswith('.arena') else 'copied', entry,
                    f'-> {rel}: replaces the rawfile or string table of that path, {len(data)} bytes{again}' +
                    ''.join(f'; {n}' for n in notes))

    def script(self, archive, entry, rel, data):
        problem = name_problem(rel[:-4] + '.gscbin')
        if problem:
            return self.report('skipped', entry, problem)
        kept = self.write(self.source, rel, data)
        build = os.path.join(HERE, 'build_script.py')
        if self.gsc_tool:
            r = subprocess.run([sys.executable, build, '--gsc-tool', self.gsc_tool, kept, '--as', rel[:-4],
                                '--out', self.folder], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                               errors='replace')
            if r.returncode == 0:
                self.taken(rel[:-4] + '.gscbin', archive)
                return self.report('built', entry, f'-> {rel[:-4]}.gscbin (source kept in {self.source_name})')
            self.hard = True
            last = (r.stdout.strip().splitlines() or ['no output'])[-1]
            return self.report('failed', entry, f'build_script.py failed: {last}; the source is in '
                               f'{self.source_name}/{rel}')
        self.report('not converted', entry, f'a script needs gsc-tool; source copied to {self.source_name}/{rel}. '
                    f'Build it with: python tools/build_script.py --gsc-tool <gsc-tool.exe> '
                    f'"{self.source_name}/{rel}" --as {rel[:-4]} --out "{self.name}"')

    def entry(self, archive, zf, info):
        entry = info.filename
        problem = unsafe_entry(entry)
        if problem:
            self.hard = True
            return self.report('refused', entry, f'{problem}: the entry is not unpacked')
        rel = '/'.join(p for p in entry.replace('\\', '/').split('/') if p not in ('', '.'))
        low = rel.lower()
        ext = os.path.splitext(low)[1]
        if info.file_size > MAX_ENTRY_BYTES:
            return self.report('skipped', entry, f'{info.file_size} bytes: larger than this tool unpacks')
        top = low.split('/')[0]
        if ext == '.iwi':
            if top != 'images' or low.count('/') != 1:
                return self.report('not handled', entry, 'an .iwi outside images/ is not an image the game loads')
            return self.image(archive, entry, zf.read(info))
        if ext == '.gsc':
            if top not in ('maps', 'scripts'):
                return self.report('not handled', entry, 'a script outside maps/ and scripts/ has no game path')
            return self.script(archive, entry, low, zf.read(info))
        if top == 'sound' or ext in SOUND_EXTENSIONS:
            self.write(self.source, rel, zf.read(info))
            return self.report('not converted', entry, 'the Xbox 360 game reads no loose sound: a sound is an asset '
                               f'in a mod.ff, built from an .xma with OpenAssetTools; copied to '
                               f'{self.source_name}/{rel}')
        if ext in RAW_EXTENSIONS or (ext == '.txt' and '/' in low and top != 'scriptdata'):
            return self.raw(archive, entry, rel, zf.read(info))
        if top == 'scriptdata':
            problem = name_problem(rel)
            if problem:
                return self.report('skipped', entry, problem)
            self.taken(rel, archive)
            self.write(self.folder, rel, zf.read(info))
            return self.report('copied', entry, f'-> {rel}: script data, opened by the mod\'s scripts')
        if ext == '.dds' and top == 'images':
            return self.report('not handled', entry, 'already a .dds: check it against the image rules and copy '
                               'it by hand')
        self.report('not handled', entry, f'{ext or "this"} files are not read loose on the console')

    def archive(self, path):
        label = os.path.basename(path)
        self.lines.append(f'== {label}')
        try:
            with zipfile.ZipFile(path) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    try:
                        self.entry(label, zf, info)
                    except Skip as e:
                        self.report('skipped', info.filename, str(e))
                    except (zipfile.BadZipFile, RuntimeError, OSError, EOFError, zipfile.LargeZipFile) as e:
                        self.hard = True
                        self.report('failed', info.filename, f'could not be read: {e}')
        except (zipfile.BadZipFile, OSError) as e:
            self.hard = True
            self.report('failed', label, f'not a readable .iwd (zip): {e}')

    def finish(self):
        tail = ['', 'Summary: ' + ', '.join(f'{n} {s}' for s, n in sorted(self.counts.items()))]
        if self.images:
            tail.append(f'Images: {self.images} loose .dds. A file replaces only the pixels of a loaded image of '
                        f'the same name, and only when the console\'s image has the same width, height and format; '
                        f'the Xbox 360 image can differ from the PC one. "imagedump <name>" on the console writes '
                        f'the image it holds, and codxe.log says "replaced" or "refused" for every file.')
        if self.images > MAX_IMAGES:
            tail.append(f'WARNING: {self.images} loose images, and the console uses the first {MAX_IMAGES} per '
                        f'launch (all mods and folders together). Remove some, or build them into a mod.ff.')
        if self.raw_bytes > MAX_LOADED_BYTES:
            tail.append(f'WARNING: {self.raw_bytes} bytes of rawfiles and string tables; the console holds 8 MB of '
                        f'them per launch.')
        if os.path.isdir(self.source):
            tail.append(f'Sources that need a build step are in {self.source_name}, next to the mod folder; do not '
                        f'copy that folder to the console.')
        tail.append(f'Copy the folder {self.name} to _codxe\\games\\iw5\\mods\\ and name it in codxe.json '
                    f'("active_mod" or "base_mods").')
        text = '\n'.join([f'convert_iwd report for the mod folder {self.name}'] + self.lines + tail) + '\n'
        os.makedirs(self.folder, exist_ok=True)
        with open(os.path.join(self.folder, 'CONVERT_REPORT.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        return text


def convert(archives, out, name=None, gsc_tool=None, echo=print):
    """Converts the archives; returns (exit code, the mod folders written)."""
    groups = [(sanitize(name), archives)] if name else \
        [(sanitize(os.path.splitext(os.path.basename(a))[0]), [a]) for a in archives]
    if name and sanitize(name) != name:
        echo(f'--name {name}: not a name the console can hold, {sanitize(name)} is used')
    seen, code, folders = set(), 0, []
    for mod_name, files in groups:
        if mod_name.lower() in seen:
            echo(f'{files[0]}: the mod folder {mod_name} was already written in this run; give --name')
            code = 1
            continue
        seen.add(mod_name.lower())
        mod = Mod(out, mod_name, gsc_tool)
        for folder in (mod.folder, mod.source):
            if os.path.isdir(folder) and os.listdir(folder):
                echo(f'{folder} exists and is not empty: nothing is overwritten; move it or give another --name')
                code = 1
                break
        else:
            for path in files:
                mod.archive(path)
            echo(mod.finish())
            folders.append(mod.folder)
            if mod.hard:
                code = 1
    return code, folders


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('iwd', nargs='+')
    p.add_argument('--out', required=True)
    p.add_argument('--name')
    p.add_argument('--gsc-tool')
    a = p.parse_args()
    for path in a.iwd:
        if not os.path.isfile(path):
            sys.exit(f'not found: {path}')
    if a.gsc_tool and not os.path.isfile(a.gsc_tool):
        sys.exit(f'not found: {a.gsc_tool}')
    code, _ = convert(a.iwd, os.path.abspath(a.out), a.name, os.path.abspath(a.gsc_tool) if a.gsc_tool else None)
    sys.exit(code)


if __name__ == '__main__':
    main()
