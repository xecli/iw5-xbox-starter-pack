"""Builds the cx_hudmenu mod for CodXe IW5 (Modern Warfare 3, Xbox 360, title update 24).

    python build.py --oat <OpenAssetTools folder> --zones <zone folder> [--out <folder>]

  --oat       the folder of OpenAssetTools for IW5 Xbox (the one with Linker.exe and Unlinker.exe)
  --zones     a folder with code_post_gfx_mp.ff and common_mp.ff copied from your own console (the Linker loads them,
              so the stock assets the mod uses become references instead of copies)
  --out       where the build goes (default: a folder "build" next to this file)

The in-game HUD menu list ui_mp/hud_720.txt and its 27 menus, copied from the game and changed in one
place: the weapon panel at the lower right (ammo count, magazine picture, divider, weapon name) is magenta.

Steps:
  1. zone.txt and assets/ are copied to <out>/mod;
  2. tools/zone/link_mod.py links them into mod.ff (three links: your files from disk, stock assets as references);
  3. the Unlinker lists the new mod.ff, and the build stops unless its own assets are exactly zone.txt's
     lines plus EXTRA below;
  4. <out>/console/mods/cx_hudmenu/mod.ff is written.
Copy that folder to Hdd:\\Games\\Modern Warfare 3\\_codxe\\games\\iw5\\mods\\cx_hudmenu\\.
Only the Python standard library is used.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(HERE, '..', '..', 'tools')  # mods/<mod> in the repository, source/<mod> in the release zip
MOD = 'cx_hudmenu'
SCRIPTS = []  # .gsc files to build first, relative to this folder
MENU_PERMISSIVE = True  # the Linker's lenient menu parser, for menu files copied from the game
# assets the Linker puts in mod.ff without a zone.txt line of their own (the sounds an alias plays, the
# menus of a menu list, the image of a material); stock assets the mod uses are references, not listed
EXTRA = [
    'menu, hud_fullscreen',
    'menu, change_zoom_hint',
    'menu, hold_breath_hint',
    'menu, targetmap_fullscreen',
    'menu, playercard_spectator_hd',
    'menu, killstreaks_hd',
    'menu, scorebar_hd',
    'menu, weaponbar_hd',
    'menu, dpad_hd',
    'menu, xpbar_hd',
    'menu, minimap_fullscreen',
    'menu, killcam_fullscreen',
    'menu, perks_info_hd',
    'menu, javelin_overlay_hd',
    'menu, missilecam_hud_hd',
    'menu, ac130_hud_hd',
    'menu, remote_chopper_overlay_hd',
    'menu, remote_turret_overlay_hd',
    'menu, remote_tank_overlay_hd',
    'menu, remote_mortar_overlay_hd',
    'menu, remote_uav_overlay_hd',
    'menu, airburst_overlay_hd',
    'menu, playercard_youkilled_hd',
    'menu, playercard_killedby_hd',
    'menu, safearea_hd',
    'menu, democontrols_hd',
    'menu, demo_playercard_hd',
]


def run(args):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
    return r.returncode, r.stdout


def own_assets(listing):
    """the lines of an Unlinker listing that are assets of the zone itself (references read 'type, ,name')"""
    out = []
    for line in listing.splitlines():
        line = line.strip()
        if ', ' in line and ', ,' not in line and not line.startswith(('Loaded', 'Unloaded', 'Zone', 'Finished')):
            out.append(line)
    return out


def expected():
    """zone.txt's own lines (not the `type,,name` references) and EXTRA, written as the Unlinker lists them"""
    out = []
    for line in open(os.path.join(HERE, 'zone.txt'), encoding='utf8'):
        line = line.strip()
        if line and not line.startswith('//') and ',,' not in line:
            out.append(line.replace(',', ', ', 1))
    return out + EXTRA


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
    p.add_argument('--zones', required=True)
    if SCRIPTS:
        p.add_argument('--gsc-tool', required=True)
    p.add_argument('--out', default=os.path.join(HERE, 'build'))
    a = p.parse_args()
    out = os.path.abspath(a.out)
    unlinker = os.path.join(a.oat, 'Unlinker.exe')
    zones = [os.path.join(a.zones, z) for z in ('code_post_gfx_mp.ff', 'common_mp.ff')]
    for f in [os.path.join(a.oat, 'Linker.exe'), unlinker] + zones:
        if not os.path.isfile(f):
            sys.exit(f'not found: {f}')
    mod, link, console = (os.path.join(out, d) for d in ('mod', 'link', os.path.join('console', 'mods', MOD)))
    for d in (mod, link, console):
        if os.path.isdir(d):
            shutil.rmtree(d)
    shutil.copytree(os.path.join(HERE, 'assets'), os.path.join(mod, 'assets'))
    shutil.copyfile(os.path.join(HERE, 'zone.txt'), os.path.join(mod, 'zone.txt'))
    for gsc in SCRIPTS:
        rc, text = run([sys.executable, os.path.join(TOOLS, 'build_script.py'), '--gsc-tool', a.gsc_tool,
                        os.path.join(HERE, gsc), '--out', os.path.join(mod, 'assets')])
        print(text.strip())
        if rc:
            sys.exit(f'{gsc}: the script build failed')

    args = [sys.executable, os.path.join(TOOLS, 'zone', 'link_mod.py'), '--oat', a.oat, '--mod', mod,
            '--out', console, '--build', link] + (['--menu-permissive'] if MENU_PERMISSIVE else [])
    for z in zones:
        args += ['--load', z]
    rc, text = run(args)
    print(text.strip())
    ff = os.path.join(console, 'mod.ff')
    if rc or not os.path.isfile(ff):
        sys.exit('the link failed (see the lines above and ' + link + ')')
    rc, listing = run([unlinker, '--list', ff])
    with open(os.path.join(out, 'list.log'), 'w', newline='\n') as f:
        f.write(listing)
    got = own_assets(listing)
    own = expected()
    missing = [x for x in own if x not in got]
    extra = [x for x in got if x not in own]
    lines = [f'own assets in mod.ff: {len(got)} (expected {len(own)})']
    lines += [f'  missing: {x}' for x in missing] + [f'  not expected: {x}' for x in extra]
    lines.append('VERIFY ' + ('OK' if not (missing or extra or rc) else 'FAILED'))
    with open(os.path.join(out, 'verify.txt'), 'w', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    if missing or extra or rc:
        sys.exit(1)
    data = open(ff, 'rb').read()
    print(f'console/mods/{MOD}/mod.ff: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
