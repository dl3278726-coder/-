"""Compile the shared C++17 code for Kivy, WASM, or the standalone tests."""
from pathlib import Path
import argparse
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / 'build' / ('beastcore.dll' if sys.platform == 'win32' else
                       'libbeastcore.dylib' if sys.platform == 'darwin' else 'libbeastcore.so')
WASM = ROOT / 'web' / 'beastcore.wasm'
CXX = os.environ.get('CXX', 'g++')


def build(target='native', force=False):
    sources = sorted((ROOT / 'src').glob('*.cpp'))
    flags = ['-std=c++17', '-O3', '-Wall', '-Wextra', '-fno-exceptions', '-fno-rtti']
    if target == 'web':
        # Zig bundles Clang and the WASI C math library. No JS framework or SDK server.
        zig = ['zig'] if shutil.which('zig') else [sys.executable, '-m', 'ziglang']
        command = [*zig, 'cc', '-target', 'wasm32-wasi', '-mexec-model=reactor', '-Wl,--strip-all']
        dest = WASM
    elif target == 'native':
        dest = LIB
        command = [CXX, '-shared']
        if sys.platform != 'win32':
            command.append('-fPIC')
        else:
            command.extend(['-static-libgcc', '-static-libstdc++'])
    else:
        dest = ROOT / 'build' / ('test.exe' if sys.platform == 'win32' else 'test')
        command = [CXX, '-Isrc']
        sources.append(ROOT / 'tests' / 'game_test.cpp')
    deps = [*sources, *ROOT.glob('src/*.hpp'), Path(__file__)]
    if (force or not dest.exists() or any(f.stat().st_mtime > dest.stat().st_mtime for f in deps)):
        dest.parent.mkdir(exist_ok=True)
        print('Building', dest.name, flush=True)
        subprocess.run([*command, *flags, *sources, '-o', dest], check=True, cwd=ROOT)
        if target == 'web':
            dest.chmod(0o644)
    if target == 'test':
        subprocess.run([dest], check=True, cwd=ROOT)
    return dest


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('target', choices=['web', 'native', 'test'], default='native', nargs='?')
    cli.add_argument('--force', action='store_true')
    opts = cli.parse_args()
    build(opts.target, opts.force)
