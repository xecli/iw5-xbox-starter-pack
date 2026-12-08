# Sets the flag byte before each vector constant of a compiled IW5 Xbox 360 script (.gscbin) to 0x0F.
#
# Why: the TU24 game keeps a vector constant ( x, y, z ) in the bytecode: opcode 0x0F (OP_GetVector), zero pad
# bytes up to the next 4-byte boundary, then the three big-endian floats. Opcode 15 (0x822C1008) pushes a pointer
# to the floats. When a vector value is released (0x822B7A30, value type 4) or copied (0x822B79A0) the game looks
# at the byte just before the floats: non-zero means "lives in the bytecode, leave it alone"; zero means "a vector
# on the script heap", whose 16-bit count at pointer - 4 is lowered (or raised), and which is freed when that count
# is 0 (0x822B2A30). The game's own compiler writes 0x0F in that byte; gsc-tool 1.4.10 (-s xb2) writes 0x00. So a
# vector constant in a script we compile makes the game write into the bytecode in front of it, or free bytecode
# as heap memory, which can stop the console's server, often at the first bot join.
# When the opcode itself sits right before the
# floats (no pad) the byte is already 0x0F and nothing changes.
#
# How the constants are found: as in bot_warfare/source/check_vectors.py, gsc-tool disassembles the script and its
# OP_GetVector lines give the constants and their values in bytecode order. The bytecode is then scanned for
# "0x0F, zero pad to the 4-byte boundary, three floats" and the disassembled constants are matched to those places
# in order, by value. Only pad bytes are changed: the game and gsc-tool skip the pad when they read the floats.
#
# Checks, all required before a file is written: every disassembled constant is matched; only pad bytes that were
# 0x00 change; the patched script disassembles and decompiles to exactly the same text as the input.
#
# Usage: python -I fix_vectors.py [--check] <gsc-tool.exe> <compiled .gscbin> [...]
#   Patches each file in place (the input is kept as <file>.unpatched next to it unless --no-keep is given).
#   --check   reports only; exits 1 when a constant still has a zero flag byte.
#   Exit code 2 on any failed check (nothing is written for that file).
# The permanent fix belongs in the toolchain : gsc-tool's xb2 writer, or the OAT Linker when it
# adds a script, should write 0x0F there. This tool is the stopgap and the reference for that change.
import os, shutil, struct, subprocess, sys, tempfile

OP_GETVECTOR = 0x0F
FLAG = 0x0F


def split(data, path):
    if data[:4] != b'GSC\0' or len(data) < 16:
        raise ValueError('%s: not a gsc-tool .gscbin (no GSC header)' % path)
    clen, slen, blen = struct.unpack('<3I', data[4:16])
    if 16 + clen + blen != len(data):
        raise ValueError('%s: header sizes %d + %d + 16 do not match the file size %d' % (path, clen, blen, len(data)))
    return 16 + clen, blen


def run_tool(tool, data, name, mode):
    # mode 'disasm' or 'decomp'; returns the text gsc-tool wrote, or None
    work = tempfile.mkdtemp(prefix='fixvec-')
    try:
        os.makedirs(os.path.join(work, 'scripts'))
        open(os.path.join(work, 'scripts', name), 'wb').write(data)
        subprocess.run([tool, '-m', mode, '-g', 'iw5', '-s', 'xb2', 'scripts/' + name], cwd=work,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        base = name[:-len('.gscbin')]
        out = os.path.join(work, 'disassembled' if mode == 'disasm' else 'decompiled', 'iw5',
                           base + ('.gscasm' if mode == 'disasm' else '.gsc'))
        if not os.path.exists(out):
            return None
        return open(out, encoding='utf-8', errors='replace').read()
    finally:
        shutil.rmtree(work, ignore_errors=True)


def vectors_of(asm):
    out = []
    for line in asm.splitlines():
        t = line.split()
        if t and t[0] == 'OP_GetVector':
            out.append(tuple(float(x) for x in t[1:4]))
    return out


def candidates(bc):
    # (opcode offset, float offset, floats) for every "0x0F, pad, floats" place; the pad may already end in 0x0F
    out = []
    for p in range(len(bc)):
        if bc[p] != OP_GETVECTOR:
            continue
        q = (p + 4) & ~3
        if q + 12 > len(bc):
            continue
        pad = bc[p + 1:q]
        if pad and (any(pad[:-1]) or pad[-1] not in (0, FLAG)):
            continue
        out.append((p, q, struct.unpack('>3f', bc[q:q + 12])))
    return out


def close(a, b):
    # a: floats read from the bytecode, b: the disassembly's printed constant. A printed 0 must be exactly 0:
    # a loose match would let other bytes with tiny float values (e.g. 7.6e-06, 2.3e-39) pass as ( 0, 0, 0 ).
    return all((x == 0.0) if y == 0.0 else abs(x - y) <= 1e-3 * max(1.0, abs(x)) for x, y in zip(a, b))


def fix(tool, path, check, keep):
    data = open(path, 'rb').read()
    start, blen = split(data, path)
    bc = bytearray(data[start:start + blen])
    name = os.path.basename(path)
    asm = run_tool(tool, data, name, 'disasm')
    if asm is None:
        print('%s: not disassembled' % path)
        return 2
    want = vectors_of(asm)
    cands = candidates(bc)
    found, i = [], 0
    for v in want:
        while i < len(cands) and not close(cands[i][2], v):
            i += 1
        if i == len(cands):
            print('%s: FAILED: constant %s from the disassembly not found in the bytecode' % (path, v))
            return 2
        found.append(cands[i])
        i += 1
    changes, zero = [], 0
    for p, q, v in found:
        if q - 1 == p:
            state = 'no pad (flag is the opcode)'
        elif bc[q - 1] == FLAG:
            state = 'already 0x0F'
        else:
            state = 'flag 0x00 -> 0x0F'
            zero += 1
            changes.append(q - 1)
        print('  %s: bytecode +0x%04X, %d pad, ( %g, %g, %g ): %s' % (name, p, q - p - 1, v[0], v[1], v[2], state))
    print('%s: %d vector constant(s), %d with a zero flag byte' % (path, len(found), zero))
    if check:
        return 1 if zero else 0
    if not changes:
        return 0
    for o in changes:
        bc[o] = FLAG
    new = data[:start] + bytes(bc) + data[start + blen:]
    diff = [k for k in range(len(data)) if data[k] != new[k]]
    if diff != [start + o for o in changes]:
        print('%s: FAILED: unexpected byte changes' % path)
        return 2
    asm2 = run_tool(tool, new, name, 'disasm')
    if asm2 != asm:
        print('%s: FAILED: the patched script disassembles differently' % path)
        return 2
    dec1, dec2 = run_tool(tool, data, name, 'decomp'), run_tool(tool, new, name, 'decomp')
    if dec1 is None or dec1 != dec2:
        print('%s: FAILED: the patched script decompiles differently (or not at all)' % path)
        return 2
    if keep:
        shutil.copyfile(path, path + '.unpatched')
    open(path, 'wb').write(new)
    print('%s: patched %d byte(s); disassembly and decompilation unchanged' % (path, len(changes)))
    return 0


def main(argv):
    check = '--check' in argv
    keep = '--no-keep' not in argv
    args = [a for a in argv if a not in ('--check', '--no-keep')]
    if len(args) < 2:
        print(__doc__ if __doc__ else 'usage: fix_vectors.py [--check] [--no-keep] <gsc-tool.exe> <file.gscbin>...')
        return 2
    tool, files = args[0], args[1:]
    worst = 0
    for f in files:
        try:
            worst = max(worst, fix(tool, f, check, keep))
        except ValueError as e:
            print(e)
            worst = 2
    return worst


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
