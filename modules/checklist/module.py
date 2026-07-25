import re
from modules.checklist.storage import ChecklistStorage

storage = ChecklistStorage()


_HELP_TEXT = """✅ Чек-листы

Я помогу создать и вести списки дел:

  • «создай чек-лист покупок» — новый список
  • «покажи чек-листы» — все списки
  • «чек-лист уборки» — открыть список
  • «добавь в чек-лист» — добавить пункт
  • «чек-лист готов» — отметить выполненным
"""


class ChecklistModule:
    def handle(self, text: str, context: dict) -> str:
        text_lower = text.lower()

        if any(w in text_lower for w in ["помощ", "help", "что уме"]):
            return _HELP_TEXT

        # Create new checklist
        create_match = re.search(
            r"(?:создай|новы[йя]|сделай|добавь)\s*(?:чек-лист|чеклист|список)\s*(.*?)(?:\s*с\s*пунктами|\s+с\s+такими|\s*:)?$",
            text_lower,
        )
        if create_match:
            title = create_match.group(1).strip().capitalize() or "Список"
            # Extract items from the text
            items = self._extract_items(text)
            if items:
                cid, rows = storage.create(title, items)
                lines = "\n".join(f"[ ] {r['text']}" for r in rows)
                return f"✅ Чек-лист «{title}» создан!\nID: {cid}\n\n{lines}\n\n➡ Отметьте пункты в приложении"
            cid, rows = storage.create(title, [])
            return f"✅ Чек-лист «{title}» создан (ID: {cid})! Добавьте пункты командой «добавь в чек-лист ...»"

        # Show all checklists
        if any(w in text_lower for w in ["покажи", "все", "списки", "мои"]):
            lists = storage.all()
            if not lists:
                return "📋 У вас нет чек-листов. Создайте: «создай чек-лист уборки»"
            lines = []
            for cl in lists:
                items_count = len(storage.get(cl["id"])["items"]) if storage.get(cl["id"]) else 0
                lines.append(f"  #{cl['id']} {cl['title']} ({items_count} пунктов)")
            return "📋 Ваши чек-листы:\n" + "\n".join(lines)

        # Open specific checklist by ID or title
        id_match = re.search(r"(?:открой|покажи|чек-лист|чеклист)\s*#?(\d+)", text_lower)
        if id_match:
            cid = int(id_match.group(1))
            cl = storage.get(cid)
            if not cl:
                return f"❌ Чек-лист #{cid} не найден"
            return self._render_checklist(cl)

        # Add item to checklist
        add_match = re.search(
            r"(?:добав[иь]|допиши)\s+(?:в\s+)?(?:чек-лист|чеклист|список)\s+#?(\d+)\s+(.+?)$",
            text_lower,
        )
        if add_match:
            cid = int(add_match.group(1))
            item_text = add_match.group(2).strip()
            item_id = storage.add_item(cid, item_text)
            if item_id:
                return f"✅ Добавлено в чек-лист #{cid}: «{item_text}»"
            return f"❌ Чек-лист #{cid} не найден"

        # Toggle item
        toggle_match = re.search(
            r"(?:отметь|сделай|выполни|готово|сделано)\s+(?:в\s+)?(?:чек-лист|чеклист)\s+#?(\d+)\s+(.+?)$",
            text_lower,
        )
        if toggle_match:
            cid = int(toggle_match.group(1))
            item_text = toggle_match.group(2).strip()
            cl = storage.get(cid)
            if not cl:
                return f"❌ Чек-лист #{cid} не найден"
            for item in cl["items"]:
                if item_text in item["text"].lower():
                    storage.toggle(item["id"])
                    status = "✅" if not item["checked"] else "◻"
                    return f"{status} «{item['text']}» отмечено!"
            return f"Пункт «{item_text}» не найден в чек-листе #{cid}"

        # Try to detect via keywords
        if "покуп" in text_lower:
            title = "Покупки"
            items = self._extract_shopping_items(text)
            cid, rows = storage.create(title, items or ["Молоко", "Хлеб", "Яйца"])
            lines = "\n".join(f"[ ] {r['text']}" for r in rows)
            return f"✅ Чек-лист «{title}» создан!\n{lines}\n\n➡ Отмечайте выполненные пункты в приложении"

        if "уборк" in text_lower:
            items = [
                "Пропылесосить", "Вытереть пыль",
                "Помыть полы", "Разобрать вещи",
            ]
            cid, rows = storage.create("Уборка", items)
            lines = "\n".join(f"[ ] {r['text']}" for r in rows)
            return f"✅ Чек-лист «Уборка» создан!\n{lines}\n\n➡ Отмечайте выполненные пункты в приложении"

        return _HELP_TEXT

    def _render_checklist(self, cl: dict) -> str:
        checked = sum(1 for it in cl["items"] if it["checked"])
        total = len(cl["items"])
        progress = f"\n📊 Выполнено: {checked}/{total}\n\n" if total else "\n"
        items = []
        for it in cl["items"]:
            ch = "✅" if it["checked"] else "◻"
            items.append(f"  {ch} #{it['id']} {it['text']}")
        return (
            f"📋 Чек-лист: {cl['title']}\n"
            f"━━━━━━━━━━━━━━━━\n"
            + "\n".join(items)
            + progress
        )

    def _extract_items(self, text: str) -> list[str]:
        items = []
        # Look for items after colon, dash, or numbered list
        parts = re.split(r":|\.\.\.", text, maxsplit=1)
        if len(parts) > 1:
            remainder = parts[1]
            items = re.findall(r"(?:^|\n)\s*[-–•*]\s*(.+?)(?:\n|$)", remainder)
            items = [it.strip() for it in items if it.strip()]
        if not items:
            items = re.findall(r"(?:^|\n)\s*\d+[.)]\s*(.+?)(?:\n|$)", text)
            items = [it.strip() for it in items if it.strip()]
        if not items:
            items = re.findall(r"\b(молоко|хлеб|яйц[ао]|масло|сыр|мясо|куриц[ау]|рыба|овощи|фрукты|вода|сок|чай|кофе|сахар|соль|мука|рис|гречк|макарон)\b", text)
        return items[:50]

    def _extract_shopping_items(self, text: str) -> list[str]:
        defaults = ["Молоко", "Хлеб", "Яйца", "Масло", "Сыр", "Фрукты"]
        items = self._extract_items(text)
        return items or defaults
