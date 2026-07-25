from core.responses import (
    pick, CHILD_GREET, CHILD_SCHOOL, CHILD_GAME, CHILD_DEFAULT,
    CHILD_OCCUPY, CHILD_ADHD_IDEAS, CHILD_GAMES_LIST,
    CHILD_GAMES_ACTIVE, CHILD_GAMES_QUIET,
)


class ChildModule:
    def handle(self, text: str, context: dict) -> str:
        text = text.lower()
        routine = context.get("routine", {})
        time_info = context.get("time", {})
        period = time_info.get("period", "day")

        if any(w in text for w in ["сдвг", "гиперактив", "внимания", "нейроотлич"]):
            return pick(CHILD_ADHD_IDEAS)

        if any(w in text for w in ["все сделал", "всё сделал", "все готово", "всё готово",
                                    "закончил", "сделал", "выполнил", "готов",
                                    "все уроки", "всё уроки", "домашк"]):
            return ("Супер, Михаил! Молодец! 🎉\n\n"
                    "Ты молодец что всё сделал. Теперь можно и поиграть!\n\n"
                    + pick(CHILD_GAMES_LIST))

        if any(w in text for w in ["настроение", "как дел", "что чувствует"]):
            return self._mood_response(period)

        if any(w in text for w in ["режим", "распорядок", "что делаем", "план на день"]):
            return self._daily_plan(routine, period)

        if any(w in text for w in ["занять", "чем дел", "скучно", "задержал", "достал", "отвлек", "задергал", "дёрг"]):
            child = routine.get("child", {})
            if child.get("busy") and child.get("activity") == "school":
                return "По расписанию Миша сейчас в школе. Если он дома — возможно, расписание изменилось?"
            if child.get("busy"):
                return (f"По расписанию Миша занят ({child.get('label', '')}).\n"
                        "Если уже всё сделал — напиши «все готово» и поможем выбрать игру! 🎮")
            extra = ""
            me = routine.get("me", {})
            if me.get("busy"):
                extra = " Я вижу, ты тоже занят. Может, включить Мише мультик на 20 мин?"
            else:
                if period in ("evening", "night"):
                    extra = " Уже вечер — может, спокойные игры перед сном?"
                else:
                    extra = " Если устала — включи мультик и отдохни 15 минут."
            return pick(CHILD_OCCUPY) + "\n" + extra

        if any(w in text for w in ["школ", "урок", "учеб", "домашк", "класс"]):
            child = routine.get("child", {})
            if child.get("busy") and child.get("activity") == "school":
                return "Миша сейчас в школе. Всё по расписанию! 📚"
            extra = ""
            if child.get("busy"):
                extra = f" Но сейчас он занят ({child.get('label', '')})."
            return pick(CHILD_SCHOOL) + extra

        if any(w in text for w in ["список игр", "какие игры", "все игры", "все варианты"]):
            return pick(CHILD_GAMES_LIST)

        if any(w in text for w in ["игр", "поигра", "игра", "развлеч", "мульт", "кино"]):
            child = routine.get("child", {})
            if child.get("busy") and not any(w in text for w in ["все", "всё", "сделал", "готов", "закончил"]):
                return "Сейчас по расписанию Миша занят. Но если ты уже всё сделал — напиши «все готово» и давай играть!"
            return pick(CHILD_GAME) + "\n\nНапиши «список игр» — покажу все варианты!"

        if any(w in text for w in ["активн", "подвижн", "побегать", "подвигаться", "танц"]):
            return pick(CHILD_GAMES_ACTIVE)

        if any(w in text for w in ["спокойн", "тихая", "умная", "задумайка", "отгадай", "книжк", "рисов", "сказк"]):
            return pick(CHILD_GAMES_QUIET)

        if any(w in text for w in ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]):
            game_num = text.strip()
            game_map = {
                "1": "прятки",
                "2": "догонялки",
                "3": "танцевальный баттл",
                "4": "море волнуется",
                "5": "построить башню",
                "6": "найти пару",
                "7": "маленький повар",
                "8": "рисуем вместе",
                "9": "собираем пазл",
                "10": "сказка на двоих",
            }
            if game_num in game_map:
                name = game_map[game_num]
                return f"🎮 Играем в «{name}»!\n\nНапиши «начали» — и мы начинаем! А мама поможет! 😊"
            return pick(CHILD_GAME) + "\n\nНапиши номер от 1 до 10!"

        if any(w in text for w in ["начали", "поехали", "старт", "давай", "играем"]):
            return ("🎮 Играем!\n\n"
                    "Напиши:\n"
                    "  • «список игр» — все варианты\n"
                    "  • «активные» — побегать и подвигаться\n"
                    "  • «спокойные» — порисовать или почитать\n"
                    "  • номер от 1 до 10 — конкретная игра!")

        if any(w in text for w in ["привет", "ребенок", "ребёнок", "миша", "михаил"]):
            greeting = pick(CHILD_GREET)
            if period == "morning":
                greeting += " Хорошего дня в школе!"
            elif period == "evening":
                greeting += " Как прошёл день?"
            return greeting

        if any(w in text for w in ["сон", "ложись", "спать", "отбой"]):
            return ("Время готовиться ко сну! 🌙\n"
                    "Ритуал: зубки → пижама → книжка → сон.\n"
                    "Мише можно рассказать одну короткую сказку и выключить свет.")

        return pick(CHILD_DEFAULT)

    def _mood_response(self, period: str) -> str:
        if period == "morning":
            return ("Доброе утро! Как Миша проснулся? 😊\n"
                    "Оцените настроение по шкале 1-10:\n"
                    "😊 10 — отличное | 🙂 7-9 — хорошее | 😐 4-6 — нейтральное | 😔 1-3 — грустное\n"
                    "Запишите в чат, и я запомню!")
        elif period == "evening":
            return ("Как прошёл день у Миши? 🌅\n"
                    "Вспомните: что было хорошего? Что было сложного?\n"
                    "Вечер — время для обсуждения и объятий!")
        return ("Как настроение у Миши? 😊\n"
                "Отметьте: хорошее, нейтральное или грустное.\n"
                "Это поможет отслеживать динамику!")

    def _daily_plan(self, routine: dict, period: str) -> str:
        child = routine.get("child", {})
        if child.get("busy"):
            activity = child.get("label", "занят")
            lines = [
                f"Сейчас Миша: {activity} 📋",
                "",
                "Что делать дальше:"
            ]
        else:
            lines = ["Миша свободен! Вот план на остаток дня:", ""]

        if period == "morning":
            lines.extend([
                "🌅 Утро:",
                "  • Завтрак",
                "  • Собраться в школу",
                "  • 5 мин настроение перед выходом",
            ])
        elif period == "day":
            lines.extend([
                "☀️ День:",
                "  • Школа / занятия",
                "  • Перекус после школы",
                "  • Домашнее задание (15-20 мин)",
            ])
        else:
            lines.extend([
                "🌙 Вечер:",
                "  • Ужин",
                "  • Свободное время / игры",
                "  • Подготовка ко сну",
                "  • Чтение перед сном",
            ])
        return "\n".join(lines)
