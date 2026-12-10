# STARDUST: Последняя остановка — Android Java

Нативная Android-игра на Java по мотивам третьей части JoJo и боевой системы Undertale. В APK больше не используются HTML, JavaScript, WebView или Capacitor: интерфейс, игровой цикл, отрисовка, сенсорное управление, физика снарядов и сохранения реализованы в `GameView.java` через Android Canvas.

## Возможности

- выбор Джотаро, Джозефа, Авдола, Игги, Польнареффа или Какёина;
- 29 сюжетных боссов по 450 HP;
- уникальные атаки и усиленные фазы;
- большие локации, три зоны и мини-враги;
- сенсорное управление героем и душой;
- система улучшения здоровья, силы, скорости и защиты;
- нативное сохранение через `SharedPreferences`;
- альбомная ориентация для телефонов.

## Исходный код

Основная игра:

- `android/app/src/main/java/ai/arena/stardust/MainActivity.java`
- `android/app/src/main/java/ai/arena/stardust/GameView.java`

## Сборка APK

Требуются JDK 21 и Android SDK:

```bash
cd android
./gradlew assembleDebug
```

APK появится в `android/app/build/outputs/apk/debug/app-debug.apk`. GitHub Actions также автоматически собирает подписанный `release/STARDUST.apk`.
