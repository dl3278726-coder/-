# buildozer.spec — ИСИПИ · Протокол Удержания (Android APK)
# Сборка:  cd kivy_app && buildozer android debug
# (экспериментально; надёжный путь к APK — каталог android_app/ + Capacitor, см. README)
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

android.api = 33
android.minapi = 21
android.archs = arm64-v8a
android.allow_backup = True
android.wakelock = False

# лог сборки
log_level = 2
warn_on_root = 0

[buildozer]
log_level = 2
warn_on_root = 0
