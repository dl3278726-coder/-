# ИСИПИ · ПРОТОКОЛ УДЕРЖАНИЯ

Карточная тактическая дуэль во вселенной **SCP («Исипи» — Эс-Си-Пи)**: **Фонд против Ядра Разлома**.
Вы — дежурный специалист Зоны-19. Ядро Разлома вскрыло камеры Кетер-класса. Удерживайте.

![hero](assets/art/hero.jpg)

## Состав репозитория

| Путь | Что внутри | Технологии |
|---|---|---|
| `cpp/` | Игровое ядро: правила, ИИ, JSON-снимки состояния, C API, терминальный клиент, автотесты | C++17, без зависимостей |
| `kivy_app/` | Десктопный клиент с полноценным UI (меню, стол, правила) | Python 3 + Kivy 2 |
| `cpp_opengl/` | «Зал Сдерживания» — 3D-витрина на OpenGL 3.3 (GLSL-330, частицы, орбита карт) | C++17, GLAD + GLFW |
| `preview/` | **Играбельная веб-версия** (тот же движок на JS, паритет с C++-версией) | Один HTML-файл |
| `assets/art/` | Сгенерированные арты: Зона-19 и рубашка карты Фонда | — |
| `docs/RULES.md` | Полные правила на русском | — |

## Быстрый старт

### 0 · Играть прямо сейчас (в браузере)

```bash
python3 -m http.server 8331
# откройте http://localhost:8331/preview/index.html
```

### 1 · Терминальная версия (C++, сразу после сборки)

```bash
cd cpp && make test          # соберётся всё + прогонит 99 проверок движка
./build/isipi_cli            # интерактивная партия в терминале
./build/isipi_cli --autoplay 100 --diff 2   # баланс-бот: Фонд vs Разлом
```

Управление: `play N` — сыграть карту, `atk U [T]` — юнит бьёт юнита (или `−1` по ядру), `end` — конец хода.

### 2 · Kivy-клиент (десктоп, настоящий интерфейс)

```bash
python3 -m pip install kivy          # нужен Python 3.9+
cd cpp && make                        # собрать libisipi.so
cd .. && python3 kivy_app/main.py    # поехали
```

Если `libisipi` лежит не рядом: `ISIPI_ENGINE=/путь/к/libisipi.so python3 kivy_app/main.py`.
Kivy-клиенту нужен экран и системный OpenGL (на типичной Linux-десктопе всё уже есть).

### 3 · OpenGL 3.3 — «Зал Сдерживания» (3D-атракт)

Требуется: `sudo apt install libglfw3-dev libgl1-mesa-dev cmake` (либо только g++ и glfw3).

```bash
cd cpp_opengl
./build.sh                 # или: cmake -B build && cmake --build build
./isipi_gl                 # запускать из корня репозитория (или cpp_opengl/)
```

Управление: `←/→` выбор карты · `SPACE` импульс содержания · `1/2/3` уровень угрозы · `F` fullscreen · `ESC` выход.

## Android APK

Готовый APK собирается в CI за ~2 минуты (Capacitor + Android SDK + Gradle):

1. GitHub → репозиторий → **Actions** → **Android APK** → **Run workflow**.
2. Триггерится и на пуш в `android_app/` (или в `preview/`, `assets/`).
3. После успеха:
   * артефакт **isipi-android-apk** на странице запуска;
   * постоянная ссылка — в **Releases** (создаётся prerelease с файлом `isipi-protocol-debug.apk`). Скачайте в браузере телефона и установите (Разрешить установку из неизвестных источников).

**Текущая сборка:** https://github.com/dl3278726-coder/-/releases/download/apk-debug-5/isipi-protocol-debug.apk (~6.1 МБ, Android 7+, arm64-v8a, офлайн, без разрешений)

Локально (нужен Node 22, JDK 21 и Android SDK):

```bash
cd android_app
npm ci
npm run build        # синкает preview/ + assets/ в www/
npx cap sync android
cd android && ./gradlew --no-daemon assembleDebug
# результат: android/app/build/outputs/apk/debug/app-debug.apk
```

Приложение — WebView с полной игрой (движок на JS, без интернета), собственная иконка и сплэш, офлайн, разрешений не требует.

Замечания:

* Сборка **debug** — для прямой установки. Для Google Play нужен release-AAB и подпись (отдельный воркфлоу).
* Kivy-клиент (`kivy_app/`) остаётся десктопной версией с C++ движком; `buildozer.spec` там — черновик для APK на Kivy (экспериментально, CI-сборка Kivy под Android нестабильна).

## Устройство движка

* **Вся логика — C++17** (`cpp/src/engine.cpp`, `cpp/include/isipi/engine.h`). Python и веб лишь "тупое" отображение состояния через JSON:
  `Engine::stateJson()` отдаёт полный снимок (HP, ОД, руки, поля, счётчики), `pollEventsJson()` — очередь событий для лога.
* **C API** (`cpp/src/c_api.cpp`) — стабильный ABI для ctypes из Kivy: `isipi_engine_new/play_card/attack/end_turn/state/poll_events/winner`.
* **Веб-версия** (`preview/index.html`) реализует те же правила и ту же эвристику ИИ на JS (паритет проверен автосимуляциями: 30+ партий, баланс сходится с C++-версией).
* **Тесты**: `cpp/tests/test_engine.cpp` — 99 проверок (колоды, розыгрыш, смерть, детерминизм по seed, завершение авто-партий). `cpp_opengl/math_tests.cpp` — матричная математика.

## Правила в двух словах

Цель: довести HP Ядра Разлома до 0 (ваше — Зона-19, 30 HP). Лимит 30 ходов, затем — по очкам.
В начале хода +1 карта, ОД восполняются до 3. Юниты выходят и бьют сразу (макс. 4 на поле).
Полная версия: [`docs/RULES.md`](docs/RULES.md).

## Что генерируется при сборке (в .gitignore)

`cpp/build/`, `cpp_opengl/src/*.o`, `cpp_opengl/third_party/glad/glad.o`, `cpp_opengl/isipi_gl`, `__pycache__/`.

## Замечание про название

«Исипи» — устоявшееся русское написание SCP (Эс-Си-Пи, «эс-си-пи» → «исипи»). Игра использует вселенную Фонда SCP как художественную основу; все карты и названия — оригинальные фанатские, без текста статей SCP Foundation и без чужой графики (весь арт сгенерирован).
