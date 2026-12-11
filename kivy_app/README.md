# Kivy-клиент «ИСИПИ · Протокол Удержания»

```bash
pip install kivy            # 2.x
cd cpp && make              # собрать libisipi.so (нужно только один раз)
python3 kivy_app/main.py    # или: python3 -m kivy_app.isipi.main
```

Если движок лежит в нестандартном месте: `ISIPI_ENGINE=/path/to/libisipi.so python3 kivy_app/main.py`

Если libisipi не собрана/не найдена — автоматически используется чистый Python-движок
(`isipi/engine_fallback.py`), точный порт правил C++-ядра (те же события и JSON-снимок).
Правила — «Бакуган»-формат: без типов карт и классов SCP, победа — первым забрать 3 врата.
