"""Build a signed, offline Android APK with JDK 17 and the Android SDK/NDK."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ANDROID = ROOT / 'android'
MANIFEST = ANDROID / 'AndroidManifest.xml'
TARGETS = {
    'arm64-v8a': 'aarch64-linux-android',
    'armeabi-v7a': 'armv7a-linux-androideabi',
    'x86_64': 'x86_64-linux-android',
    'x86': 'i686-linux-android',
}


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def compile_core(cxx, work, api):
    sources = sorted((ROOT / 'src').glob('*.cpp')) + [ANDROID / 'bridge.cpp']
    for abi, target in TARGETS.items():
        print('Building', abi, flush=True)
        lib = work / 'lib' / abi / 'libbeastcore.so'
        lib.parent.mkdir(parents=True)
        # No STL dependency. Align PT_LOAD segments for 16 KiB Android devices;
        # zipalign below handles the separate alignment of the .so in the APK.
        run(cxx, '--target=' + target + api, '-std=c++17', '-O3', '-Wall', '-Wextra',
            '-fno-rtti', '-fno-exceptions', '-nostdlib++', '-fPIC', '-fvisibility=hidden',
            '-ffunction-sections', '-fdata-sections', '-fstack-protector-strong',
            '-Wl,-z,max-page-size=16384,-z,common-page-size=16384',
            '-Wl,--no-undefined,--gc-sections,--build-id=sha1,-soname,libbeastcore.so',
            '-shared', '-s', '-Isrc', *sources, '-lGLESv3', '-lm', '-o', lib)


def build(work, keystore, output):
    sdk = Path(os.environ['ANDROID_HOME'])
    ndk = Path(os.environ['ANDROID_NDK_HOME'])
    host = {'linux': 'linux-x86_64', 'darwin': 'darwin-x86_64', 'win32': 'windows-x86_64'}[sys.platform]
    cxx = ndk / 'toolchains' / 'llvm' / 'prebuilt' / host / 'bin' / ('clang++.exe' if os.name == 'nt' else 'clang++')
    tools = sdk / 'build-tools' / '35.0.0'
    suffix = '.bat' if os.name == 'nt' else ''
    d8, signer = tools / ('d8' + suffix), tools / ('apksigner' + suffix)
    aapt, align = tools / 'aapt2', tools / 'zipalign'
    sdk_levels = ET.parse(MANIFEST).find('uses-sdk')
    attr = '{http://schemas.android.com/apk/res/android}'
    api = sdk_levels.attrib[attr + 'minSdkVersion']
    platform = sdk_levels.attrib[attr + 'targetSdkVersion']
    jar = sdk / 'platforms' / ('android-' + platform) / 'android.jar'
    for path in [keystore, cxx, tools, jar]:
        if not path.exists():
            raise SystemExit(f'Not found: {path}')

    compile_core(cxx, work, api)
    classes = work / 'classes'
    classes.mkdir()
    run('javac', '-encoding', 'UTF-8', '-proc:none', '-source', '8', '-target', '8',
        '-classpath', jar, '-d', classes, *sorted(ANDROID.rglob('*.java')))
    run(d8, '--release', '--min-api', api, '--lib', jar, '--output', work, *sorted(classes.rglob('*.class')))

    resources = work / 'res.zip'
    raw, aligned, signed = (work / name for name in ('raw.apk', 'aligned.apk', 'signed.apk'))
    run(aapt, 'compile', '--dir', ANDROID / 'res', '-o', resources)
    run(aapt, 'link', '-I', jar, '--manifest', MANIFEST, '-o', raw, resources)
    with ZipFile(raw, 'a') as apk:
        # ZIP_STORED also lets SoundPool open the WAVs directly by descriptor.
        apk.write(work / 'classes.dex', 'classes.dex')
        for abi in TARGETS:
            name = f'lib/{abi}/libbeastcore.so'
            apk.write(work / name, name)
        for folder in ('art', 'shaders', 'sfx'):
            for asset in sorted((ROOT / 'web' / folder).iterdir()):
                if asset.suffix in ('.jpg', '.png', '.txt', '.frag', '.vert', '.wav'):
                    apk.write(asset, f'assets/{folder}/{asset.name}')
    run(align, '-P', '16', '4', raw, aligned)
    # With no password variable, apksigner prompts at the terminal.
    password = ['--ks-pass', 'env:BEASTCORE_KS_PASS'] if 'BEASTCORE_KS_PASS' in os.environ else []
    run(signer, 'sign', '--ks', keystore, *password, '--v4-signing-enabled', 'false', '--out', signed, aligned)
    run(signer, 'verify', '--verbose', signed)
    run(align, '-c', '-P', '16', '4', signed)
    output.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(signed, output)
    print(f'APK: {output} ({output.stat().st_size:,} bytes)')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keystore', required=True, type=Path, help='Private signing keystore (one alias)')
    parser.add_argument('--out', type=Path, default=ROOT / 'build' / 'BEASTCORE.apk')
    args = parser.parse_args()
    for env in ('ANDROID_HOME', 'ANDROID_NDK_HOME'):
        if not os.getenv(env):
            parser.error(f'Set {env} to the corresponding installation directory')
    with TemporaryDirectory(prefix='beastcore-') as directory:
        build(Path(directory), args.keystore.expanduser().resolve(), args.out.expanduser().resolve())
