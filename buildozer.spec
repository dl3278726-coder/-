[app]

# Название в лаунчере Android
title = Арена 10 зон

# org.zones.arena10
package.name = arena10
package.domain = org.zones

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
source.exclude_dirs = .git,.github,.venv,tests,tools,docs,release,__pycache__,build,bin

version = 1.0.0

requirements = python3,kivy,charset-normalizer==3.4.4

# develop: исправлена установка Android-колёс (PEP 738)
p4a.branch = develop

icon.filename = %(source.dir)s/assets/icon.png
presplash.filename = %(source.dir)s/assets/presplash.png

orientation = landscape
fullscreen = 0

android.api = 33
android.minapi = 21
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 0
