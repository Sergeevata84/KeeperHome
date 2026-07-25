import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')
from core.app import run, enable_ai
from core.storage import init_db, cleanup_old_dialogs
from core.voice import VoiceHandler, listen_input, speak_output
from modules.dashboard.module import DashboardModule
from modules.kitchen.seed import seed_recipes


def main_cli():
    init_db()
    try:
        cleanup_old_dialogs(30)
    except Exception:
        pass
    seed_recipes()
    dashboard = DashboardModule()
    print(dashboard.handle("", {}))
    print()
    while True:
        try:
            text = input("Ты: ")
            print(run(text))
        except (EOFError, KeyboardInterrupt):
            print("\nДо встречи!")
            break
        except Exception as e:
            print(f"Ошибка: {e}")


def main_voice():
    init_db()
    try:
        cleanup_old_dialogs(30)
    except Exception:
        pass
    seed_recipes()
    voice = VoiceHandler()
    if not voice.is_available():
        print("❌ Голосовой режим недоступен (нет микрофона или динамиков)")
        return

    print("🎙 Голосовой режим. Говори команды в микрофон.")
    print("   Скажи «стоп» или «выход» чтобы выйти.\n")

    dashboard = DashboardModule()
    voice.speak(dashboard.handle("", {}))
    voice.speak("Чем могу помочь?")

    while True:
        print("🎤 Слушаю...", end="", flush=True)
        text = voice.listen(timeout=5, phrase_limit=8)
        if text:
            print(f" {text}")
        else:
            print(" (не расслышал, повтори)")
            continue

        if text.lower() in ("стоп", "выход", "пока", "до свидания"):
            voice.speak("До встречи!")
            print("👋 До встречи!")
            break

        response = run(text)
        print(response)
        voice.speak(response)


def main_web():
    import uvicorn
    from web.app import app
    print("Запуск веб-интерфейса...")
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    if "--ai" in sys.argv:
        if enable_ai():
            print("🤖 AI-режим включён")
        else:
            print("⚠️ AI-режим недоступен — работает автономно")
            print("   Установи Ollama: https://ollama.com")
    if "--web" in sys.argv:
        main_web()
    elif "--voice" in sys.argv:
        main_voice()
    else:
        main_cli()
