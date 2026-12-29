# YaSchool — Android-приложение

Русскоязычный школьный проект YaSchool. В репозитории размещаются Android-клиент, серверная часть и автоматическая сборка APK.

## Структура
- `android/` — Android-клиент.
- `server/` — Python-сервер и тесты.
- `.github/workflows/android-apk.yml` — проверка и сборка APK.

## Получение APK
Когда папки `android/` и `server/` будут добавлены в корень репозитория, откройте **Actions → YaSchool Android APK → Run workflow**. После успешного завершения скачайте **YaSchool-Android-APK** в разделе Artifacts.

Подробности: [APK_DOWNLOAD_RU.md](APK_DOWNLOAD_RU.md).

## Ограничения
Debug APK предназначен для тестирования. Для полноценной работы потребуется развёрнутый HTTPS-сервер YaSchool. Не размещайте реальные данные учеников, пароли и секреты в открытом репозитории.
