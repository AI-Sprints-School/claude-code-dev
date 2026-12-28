# «Кошелёк» — рабочий репозиторий курса

Сделайте форк репозитория в своём аккаунте GitHub. Все ветки и pull request
курса останутся в вашем форке. Тексты заявок приведены в финальном задании
на платформе.

В «Кошельке» есть баланс, пополнение, списание с комиссией, история
операций и кэшбэк. В заданиях вы читаете веб-клиент в `app/web/` и
меняете бэкенд в `app/backend/`. Для обязательных проверок достаточно
кода и локальных тестов без базы.

## Что где лежит

```
app/backend/     FastAPI + Postgres 16: API, SQL-консоль, Swagger, миграции, сид
app/web/         статика без сборщиков и npm: HTML, CSS, обычный JavaScript
CONTRIBUTING.md  как в этом проекте принято вести ветки, коммиты и PR
```

Подробности по каждой части — в `app/backend/README.md` и `app/web/README.md`.

## Что нужно на машине

- Python 3.10–3.13 для заданий курса. Рекомендуем 3.12. Для
  сборки веб-клиента достаточно стандартной библиотеки Python.
- Python 3.12 и Postgres 16 — если вы решите поднимать продукт целиком
  локально, без Docker.

Docker для заданий курса не нужен. Он пригодится только чтобы поднять
продукт целиком — см. раздел ниже.

## Тесты

Перед запуском в каждом терминале выполните `export WALLET_ALLOW_DESTRUCTIVE_TESTS=0`
(в PowerShell — `$env:WALLET_ALLOW_DESTRUCTIVE_TESTS="0"`). Импорт настроек
может загрузить значение из `.env`. Не копируйте этот файл в учебные папки.

Быстрый путь, без базы и без Docker. Тесты кэшбэка считают по списку
операций в памяти, поэтому им нужны только два пакета:

```bash
cd app/backend
pip install pytest python-dotenv
python3 -m pytest tests/cashback_test.py -q
```

Ожидаемый результат — `8 passed`.

Полный набор (`python3 -m pytest -q`) запускать этими двумя пакетами
нельзя: он падает на сборе с `ModuleNotFoundError: No module named
'sqlalchemy'` — контрактные тесты API импортируют SQLAlchemy ещё до того,
как решится вопрос о базе. Чтобы весь набор хотя бы собрался, поставьте
зависимости целиком:

```bash
pip install -r requirements.txt
python3 -m pytest -q          # 8 passed, 39 skipped
```

39 пропущенных — контрактные тесты API. Они **разрушительные**.
Фикстура `guard` в `tests/conftest.py` проверяет только значение флага.
Если оно равно `1`, засеивание данных может удалить схемы `auth` и
`public` и заменить файл истории операций даже при неверно выбранной базе.
Адреса и пути нужно проверить самостоятельно. Для заданий оставьте флаг
равным `0`. Подробности ниже нужны только для отдельного запуска сервиса.

У веб-клиента автотестов нет: он проверяется руками в браузере.

## Если хотите поднять продукт целиком

Дальше — необязательная часть: задания курса без неё обходятся.

### Бэкенд и база

```bash
cd app/backend
docker compose up -d --build
docker compose exec api python -m tools.seed_demo --cohort-size 20
```

После этого работают:

| Что | Адрес |
|---|---|
| API | http://localhost:8000/api/… |
| Swagger UI | http://localhost:8000/docs |
| Файл спецификации | http://localhost:8000/openapi.yaml |
| Проверка живости | http://localhost:8000/api/health |
| Postgres 16 | `localhost:5433`, база `wallet`, пользователь `wallet` |

Логины и пароли сид кладёт в `data/cohort-credentials.csv` внутри контейнера:

```bash
docker compose exec api cat /app/data/cohort-credentials.csv
```

Вход в продукт — логином вида `student-01` и паролем из этого файла.
Регистрации в продукте нет.

Если Docker не подходит, в `app/backend/README.md` есть раздел
«Запуск без Docker»: Postgres 16, `pip install -r requirements.txt`,
`.env` по образцу `.env.example`, `alembic upgrade head`, сид и `uvicorn`.

### Веб-клиент

Бэкенд к этому моменту должен быть поднят.

```bash
cd app/web
python3 build.py     # соберёт dist/ и dist/next/
python3 serve.py     # http://localhost:5173/
```

`serve.py` отдаёт статику и проксирует `/api` в бэкенд, поэтому запросы
в DevTools остаются same-origin. Адрес бэкенда задаётся переменной
`WALLET_BACKEND` (по умолчанию `http://127.0.0.1:8000`), порт — `WALLET_PORT`.

Собираются сразу две версии продукта: `http://localhost:5173/` — сборка
1.4.0 (140), `http://localhost:5173/next/` — сборка 1.5.0 (150). Обе ходят
в один и тот же бэкенд и в одну базу. Версия видна в подвале каждой
страницы.

`dist/` — продукт сборки, а не исходник: он закрыт в `.gitignore`
и пересобирается из `src/` одной командой.

### Контрактные тесты API

Им нужна поднятая база — и обязательно отдельная, не та, в которой лежат
ваши данные. Создаётся один раз:

```bash
cd app/backend
docker compose exec db psql -U wallet -d postgres \
  -c "CREATE DATABASE wallet_test OWNER wallet"
```

Дальше прогон:

```bash
docker compose exec \
  -e DATABASE_URL=postgresql+psycopg2://wallet:wallet@db:5432/wallet_test \
  -e READONLY_DATABASE_URL=postgresql+psycopg2://qa_student:qa_student@db:5432/wallet_test \
  -e OPERATION_VIEW_PATH=/tmp/test_operation_view.jsonl \
  -e CREDENTIALS_OUT=/tmp/test-credentials.csv \
  -e WALLET_ALLOW_DESTRUCTIVE_TESTS=1 \
  api python -m pytest -q
```

Без Docker сначала проверьте настройки в `wallet/config.py`. Оба подключения
(`DATABASE_URL` и `READONLY_DATABASE_URL`) должны вести в отдельную
одноразовую базу. Для `OPERATION_VIEW_PATH` и `CREDENTIALS_OUT` задайте
новые файлы в закрытом временном каталоге. Убедитесь, что они не указывают
на чьи-либо данные. До этих проверок оставьте флаг равным `0`.

## Переменные окружения

Полный список с комментариями — `app/backend/.env.example`. Секретов в коде
нет: строки подключения, пароль роли SQL-консоли и ключ модели ассистента
приходят только окружением. Ключа модели у вас, скорее всего, не будет —
тогда ассистент штатно отвечает «временно недоступен», и это не поломка.

### Что попадает в рабочее дерево

В корне можно создать `local-demo.txt` с одной строкой `пример`.
Git его игнорирует. Когда Claude Code создаёт рабочее дерево, он может
скопировать этот файл по правилу из `.worktreeinclude`. Обычная команда
`git worktree add` этот список не читает.

Для тестов кэшбэка не нужны ключи, пароли и данные учётных записей.
Не добавляйте `.env` и `app/backend/data/` в список копирования.
В старом форке проверьте `.worktreeinclude` до создания новых деревьев
с помощью Claude Code. Если там перечислены эти пути, уберите их.
