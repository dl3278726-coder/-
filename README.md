# STARDUST: Последняя остановка

Небольшой браузерный фан-прототип по мотивам третьей части JoJo и боевой системы Undertale. В мини-кампании пять противников: Хол Хорс, Н’Дул, Д’Арби, Ванилла Айс и ДИО.

## Запуск

```bash
npm install
npm run dev
```

Управление в бою: стрелки/WASD на компьютере или движение пальцем по боевому полю на телефоне. Подтверждение диалогов — Enter/пробел или касание панели.

## Android

Проект Capacitor находится в каталоге `android`. Для локальной сборки после установки Android SDK:

```bash
npm ci
npm run build
npx cap sync android
cd android && ./gradlew assembleDebug
```

Готовый APK появится в `android/app/build/outputs/apk/debug/app-debug.apk`.
