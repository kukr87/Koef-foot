# Деплой на VERF (verfdeploy.ru) — по шагам

Платформа сама подтягивает код с GitHub. VPS не нужен.

## Шаг 1. GitHub

1. Зайди на https://github.com и войди в аккаунт
2. Нажми **+** → **New repository**
3. Имя: `favourite-fc`
4. Public → **Create repository**
5. На странице репозитория: **uploading an existing file**
6. Перетащи **все файлы** из папки `favourite_manager` (не саму папку, а содержимое)
7. Внизу: **Commit changes**

Должны быть видны: `main.py`, `requirements.txt`, `webapp/`, `backend/`, `Dockerfile`

## Шаг 2. VERF

1. Открой https://cabinet.verfdeploy.ru
2. **Регистрация** (если ещё нет аккаунта)
3. **Новый проект**
4. Выбери вкладку **GitHub**
5. Подключи GitHub (разрешить доступ)
6. Выбери репозиторий `favourite-fc`
7. **Создать проект** / Deploy

Подожди ~40 секунд. Появится адрес вида:
`https://что-то.verfdeploy.ru`

## Шаг 3. Переменные (важно)

В настройках проекта VERF добавь Environment / Переменные:

```
SECRET_KEY=поставь_длинную_случайную_строку_минимум_32_символа
ADMIN_EMAIL=твой@email.ru
ADMIN_PASSWORD=придумай_сложный_пароль
WEBAPP_URL=https://твой-поддомен.verfdeploy.ru
ALLOWED_ORIGINS=https://твой-поддомен.verfdeploy.ru
```

Подставь свой реальный URL с VERF в `WEBAPP_URL` и `ALLOWED_ORIGINS`.
Сохрани и **перезапусти** проект, если платформа просит.

## Шаг 4. Проверка

- Открой `https://твой-поддомен.verfdeploy.ru/login`
- Зарегистрируйся по email ИЛИ войди как админ (`ADMIN_EMAIL` / `ADMIN_PASSWORD`)
- Админка: `/admin`

## Свой домен (Рег.ру)

На тарифе **Free** — только поддомен `*.verfdeploy.ru`.  
Свой домен — на **Pro (490₽/мес)** в настройках проекта VERF (они дадут CNAME).

## Если не запустилось

1. В логах VERF посмотри ошибку
2. Напиши в поддержку VERF: https://t.me/houetoon
3. Или сюда — пришли текст ошибки из логов

## Бесплатный тариф

- 256 МБ RAM — для старта хватит
- 1 проект
- Если будет тормозить — Pro 490₽
