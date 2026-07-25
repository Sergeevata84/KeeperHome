# Project Audit — Sprint 1

## Что уже присутствовало

### Директории
- `core/` — с модулями `app.py`, `brain.py`, `memory.py`, `router.py`
- `modules/` — с подкаталогами `child/`, `home/`, `parent/`, `health/` (пустой)
- `config/` — пустой
- `docs/` — пустой
- `scenarios/` — пустой

### Файлы
- `main.py` — CLI-точка входа
- `core/app.py` — фабрика Brain
- `core/brain.py` — оркестратор (Router + Memory)
- `core/memory.py` — in-memory хранилище диалогов
- `core/router.py` — роутер на ключевых словах
- `modules/home/module.py` — модуль "Дом"
- `modules/child/module.py` — модуль "Ребёнок"
- `modules/parent/module.py` — модуль "Родитель"

## Какие изменения внесены

### Инфраструктура
- Создан `.gitignore` (Python, IDE, OS)
- Создан `requirements.txt`
- Создан `README.md` (минимальный)
- Создан `CHANGELOG.md` (запись v0.2)
- Создан `LICENSE` (MIT)

### Директории (созданы)
- `research/` — для материалов диплома
- `skills/` — для модулей навыков
- `prompts/` — для системных промптов
- `tests/` — для тестов
- `memory/` — для будущего постоянного хранилища
- `assets/` — для статических файлов

### Поддиректории (созданы)
- `skills/home/`
- `skills/kitchen/`
- `skills/health/`
- `skills/calendar/`

### Файлы-заготовки (пустые)
- `research/problem.md`
- `research/users.md`
- `research/mvp.md`
- `research/future.md`
- `prompts/system.md`

### Документация
- `docs/project_audit.md` (данный файл)

## Что рекомендуется в следующих Sprint

### Sprint 2 — Фундамент
- Добавить `__init__.py` в пакеты при необходимости
- Реализовать `Memory` с persistent storage (JSON / SQLite)
- Написать unit-тесты для `Brain`, `Router`, `Memory`
- Добавить базовую конфигурацию через `config/`

### Sprint 3 — Навыки
- Перенести логику из `modules/` в архитектуру навыков `skills/`
- Реализовать первый навык (Calendar/Kitchen)
- Подключить LLM для обработки естественного языка

### Sprint 4 — Голосовой интерфейс
- Добавить ASR (распознавание речи)
- Добавить TTS (синтез речи)
- Интеграция с умным домом

### Sprint 5 — Продукт
- UI (веб / десктоп)
- Многопользовательский режим
- Деплой / CI
- Документация диплома
