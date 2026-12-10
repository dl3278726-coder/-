# buildozer.spec — ИСИПИ · Протокол Удержания (Android APK)
# Сборка:  cd kivy_app && buildozer android debug
# (или через GitHub Actions — см. .github/workflows/android.yml)
[app]
title = ИСИПИ Протокол Удержания
package.name = isipis
package.domain = org.isipi
source.dir = .
source.include_exts = py,png,jpg,jpeg
version = 1.0.0

# требования: чистый Python — C++ движок под Android не собираем,
# приложение само использует Python-fallback (isipi/engine_fallback.py)
requirements = python3,kivy

orientation = landscape
fullscreen = 0

icon.filename = %(source.dir)s/assets/icon.png
presplash.filename = %(source.dir)s/assets/presplash.png

# разрешения не нужны (игра офлайн, без сети)
android.permissions =

android.api = 34
android.minapi = 24
android.archs = arm64-v8a
android.allow_backup = True
android.wakelock = False
android.build_tools_version = 34.0.0

# лог сборки
log_level = 2
warn_on_root = 1

[buildozer]
log_level = 2
warn_on_root = 1
