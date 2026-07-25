# KeeperHome — AGENTS.md

Правила разработки для всех агентов (и меня тоже).

---

## 1. Функции: определение перед вызовом

**Причина инцидента:** `populateRichCards()` вызывалась в `renderDashboard()`, но была определена ниже в файле. JavaScript hoisting подхватывает объявления функций (`function foo()`), но если функция была удалена или переименована — происходит `ReferenceError`, который молча поглощается `.catch()`.

**Правило:**
- Перед добавлением вызова функции — **найди её определение** (`grep` по `function <имя>`).
- Если функции нет — **создай её ДО первого вызова** в порядке потока выполнения.
- Если функция определена как `const fn = () => {}` — hoisting НЕ работает, определение обязано быть **строго выше** вызова.

---

## 2. Catch-обработчики: никогда не проглатывай ошибки

**Правило:**
```js
// ❌ НЕПРАВИЛЬНО — ошибка проглатывается тихо
}).catch(function() {
  renderDashboardFallback();
});

// ✅ ПРАВИЛЬНО — логируем перед fallback
}).catch(function(err) {
  console.error('[KeeperHome]', err && err.message || err);
  renderDashboardFallback();
});
```

Каждый `.catch()` обязан содержать `console.error()` или `console.warn()`.
В продакшене это можно оставить — ошибки видны в DevTools.

---

## 3. Проверка ссылок при добавлении/удалении функции

**Правило:**
- При **удалении** или **переименовании** функции: `grep -r "имя_функции" .` и обнови все вызовы.
- При **добавлении** нового вызова: убедись что определение существует и доступно в области видимости.

---

## 4. Fallback-рендер должен содержать размеры карточек

**Правило:** Если `renderDashboardFallback()` показывает карточки — они **обязаны** содержать `sizeClass` из `CARD_SIZES`, иначе лейаут ломается.

```js
// ❌ НЕПРАВИЛЬНО — fallback без размеров
return '<div class="dash-card" ...>'

// ✅ ПРАВИЛЬНО — fallback с размерами
var sizeClass = CARD_SIZES[m.key] || '';
return '<div class="dash-card ' + sizeClass + '" ...>'
```

---

## 5. Тестирование JS-изменений

**Правило:** После изменения JS-кода в `index.html`:
1. Запусти сервер (`python main.py --web`).
2. Открой в браузере, проверь DevTools Console на ошибки.
3. Убедись что карточки рендераются с классами `card-hero`, `card-wide`, `card-tall`.
4. Проверь что модули открываются без ошибок.

---

## Диагностика: карточки рендерятся без размеров

Если карточки на дашборде не имеют классов `card-hero`/`card-wide`/`card-tall`:

1. **Открой DevTools → Console** — ищи ошибки `ReferenceError`, `TypeError`.
2. **Проверь `.catch()`** — добавь `console.error()` в обработчик ошибок рендера.
3. **Проверь что функции существуют** — `grep -r "function <имя>" web/templates/index.html`.
4. **Проверь fallback** — если `hasRetryBtn: true` в DOM, значит основной рендер падает.
5. **Проверь `CARD_SIZES`** — `JSON.stringify(Object.keys(CARD_SIZES))` в консоли.

---

## Инцидент: populateRichCards (2026-07-25)

**Что произошло:** Функция `populateRichCards()` вызывалась в `renderDashboard()` (строка 2475), но не была определена нигде в файле.

**Цепочка:**
1. `renderDashboard()` → `Promise.all` → `.then()` → `populateRichCards()` → **ReferenceError**
2. `.catch()` поглотил ошибку → `renderDashboardFallback()` → generic карточки без `hero-inner`/`wide-inner`/`tall-inner`
3. `renderDashboardFallback` повторялся 3 раза (retry) → все 3 раза падали → generic карточки

**Решение:** Добавлена функция `populateRichCards()` перед `renderDashboard()`, которая вызывает `updateHeroWeather()`, `updateHeroSummary()`, `updateKitchenCard()`, `updateChildCard()`.

**Время диагностики:** ~15 минут (поиск через Playwright headless browser).

---

## Инцидент: hero-card загрузка (2026-07-25)

**Что произошло:** Карточка «Дом» бесконечно показывала «загрузка...». Часы показывали `--:--`, дата — `загрузка...`, приветствие было статичным.

**Цепочка:**
1. В HTML-шаблоне карточки создаются элементы `#hero-clock`, `#hero-date`, `.hero-greeting`.
2. Функция `updateHeroClock()` **не существовала** — часы никогда не обновлялись.
3. Функция `updateDate()` писала в `#date-line` (заголовок страницы), а **не** в `#hero-date` (карточка). Это разные элементы.
4. Приветствие `.hero-greeting` было статичным текстом — `updateGreeting()` писал в `#greeting` (заголовок).
5. `updateHeroWeather()` и `updateHeroSummary()` работали корректно — данные погоды и сводки загружались.

**Решение:** Создана функция `updateHeroClock()`, которая обновляет `#hero-clock` (часы), `#hero-date` (дата), `.hero-greeting` (приветствие). Вызывается при загрузке + `setInterval` каждые 30 секунд. Добавлен `heroFetchWithTimeout()` для защиты от зависших fetch-запросов (таймаут 5 сек).

**Время диагностики:** ~10 минут.

---

## Правило 6: Обновление DOM-элементов

**Правило:** Если в HTML-шаблоне создаётся элемент с `id`, проверь что **существует функция**, которая обновляет именно этот `id`:

```bash
grep -r "getElementById('hero-clock')" web/templates/index.html
```

Если элемент создаётся в одном контексте (карточка), а обновляется в другом (заголовок) — это **разные элементы** с разными `id`. Убедись что `id` совпадают.

---

## Правило 7: Таймауты для fetch-запросов

**Правило:** Все fetch-запросы к API должны иметь таймаут (3–5 сек). Используй `heroFetchWithTimeout()` или аналогичный паттерн:

```js
function heroFetchWithTimeout(url, timeout) {
  var controller = new AbortController();
  var timer = setTimeout(function() { controller.abort(); }, timeout);
  return fetch(url, {signal: controller.signal}).then(function(r) {
    clearTimeout(timer);
    return r;
  });
}
```

Если fetch зависает — элемент должен показать fallback-состояние, а не бесконечную «загрузку».
