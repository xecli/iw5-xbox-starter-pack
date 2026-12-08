"""Builds every example mod of the Starter Pack.

    python tools/build_all.py --oat <OpenAssetTools folder> --gsc-tool <gsc-tool.exe> [--zones <zone folder>]
                              [--xma2encode <exe>]

Runs mods/<mod>/build.py for each mod; the output goes to mods/<mod>/build/. Stops at the first mod that fails.
--zones is a folder with code_post_gfx_mp.ff and common_mp.ff copied from your own console: the examples that link
against the game's assets (menus, animations, weapons, effects, sounds, attachment, tracer, vehicle, phys preset,
surface effects, rain, snow) need it and are skipped without it.
cx_heron and cx_heronpack are not built here (they also need texconv and an unpacked common_mp, see
mods/cx_heron/README.md and mods/cx_heronpack/README.md); the loose
file examples (cx_icons, cx_waypoints, cx_skybox, cx_gloves, cx_loadscreen, cx_camos, cx_config) have nothing to
build (the pictures come from their drawing scripts; cx_config is one config file).
Only the Python standard library is used.
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# examples built by tools/zone/link_mod.py with the stock zones loaded; True = it has a script (needs --gsc-tool)
ZONE_MODS = {'cx_hudmenu': False, 'cx_anim_viewmodel': False, 'cx_anim_sprint': False, 'cx_anim_newname': False,
             'cx_popup': True, 'cx_fx': True, 'cx_wpnicon': True, 'cx_weaponsounds': False, 'cx_menumusic': False,
             'cx_attachment': False, 'cx_tracer': False, 'cx_vehicle': False, 'cx_physpreset': False,
             'cx_surfacefx': False, 'cx_rain': True, 'cx_snow': True}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--oat', required=True)
    p.add_argument('--gsc-tool', required=True)
    p.add_argument('--zones')
    p.add_argument('--xma2encode')
    a = p.parse_args()

    jobs = {
        'cx_hello': ['--gsc-tool', a.gsc_tool, '--oat', a.oat],
        'cx_examples': ['--oat', a.oat] + (['--xma2encode', a.xma2encode] if a.xma2encode else []),
        'cx_menusound': ['--oat', a.oat] + (['--xma2encode', a.xma2encode] if a.xma2encode else []),
        'cx_killstreaks': ['--oat', a.oat],
        'cx_stockscript': ['--gsc-tool', a.gsc_tool, '--oat', a.oat],
    }
    for mod, script in ZONE_MODS.items():
        if a.zones:
            jobs[mod] = ['--oat', a.oat, '--zones', a.zones] + (['--gsc-tool', a.gsc_tool] if script else [])
        else:
            print(f'== {mod}: skipped (needs --zones)')
    for mod, args in jobs.items():
        here = os.path.join(ROOT, 'mods', mod)
        print(f'== {mod}', flush=True)
        r = subprocess.run([sys.executable, os.path.join(here, 'build.py')] + args +
                           ['--out', os.path.join(here, 'build')])
        if r.returncode:
            sys.exit(f'{mod}: build failed')
    print('all built')


if __name__ == '__main__':
    main()
