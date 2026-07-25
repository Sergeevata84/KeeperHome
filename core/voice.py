import threading
import time


class VoiceHandler:
    def __init__(self):
        self._recognizer = None
        self._tts_engine = None
        self._microphone = None
        self._sr = None

    def _init_stt(self):
        try:
            import speech_recognition as sr
            self._sr = sr
            self._recognizer = sr.Recognizer()
            self._recognizer.energy_threshold = 3000
            self._recognizer.dynamic_energy_threshold = True
            self._recognizer.pause_threshold = 1.0
            self._microphone = sr.Microphone()
            with self._microphone as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=0.8)
            return True
        except Exception:
            return False

    def _init_tts(self):
        try:
            import pyttsx3
            self._tts_engine = pyttsx3.init()
            voices = self._tts_engine.getProperty("voices")
            for v in voices:
                if "russian" in v.name.lower() or "ru" in v.id.lower():
                    self._tts_engine.setProperty("voice", v.id)
                    break
            self._tts_engine.setProperty("rate", 170)
            self._tts_engine.setProperty("volume", 0.9)
            return True
        except Exception:
            return False

    def is_available(self) -> bool:
        return self._init_stt() and self._init_tts()

    def listen(self, timeout: int = 5, phrase_limit: int = 10) -> str:
        if self._recognizer is None:
            if not self._init_stt():
                return ""
        try:
            with self._microphone as source:
                audio = self._recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
            return self._recognizer.recognize_google(audio, language="ru-RU")
        except self._sr.WaitTimeoutError:
            return ""
        except self._sr.UnknownValueError:
            return ""
        except Exception:
            return ""

    def listen_with_retry(self, timeout: int = 5, phrase_limit: int = 10, retries: int = 2) -> str:
        for attempt in range(retries + 1):
            text = self.listen(timeout, phrase_limit)
            if text:
                return text
            if attempt < retries:
                time.sleep(0.5)
        return ""

    def speak(self, text: str) -> None:
        if not text:
            return
        if self._tts_engine is None:
            if not self._init_tts():
                return
        try:
            self._tts_engine.say(text)
            self._tts_engine.runAndWait()
        except Exception:
            pass

    def listen_async(self, callback, timeout: int = 5, phrase_limit: int = 10) -> threading.Thread:
        def _worker():
            text = self.listen(timeout, phrase_limit)
            callback(text)
        t = threading.Thread(target=_worker, daemon=True)
        t.start()
        return t


def listen_input(text_mode: bool, retries: int = 2) -> str:
    if text_mode:
        return input("Ты: ")
    voice = VoiceHandler()
    if not voice.is_available():
        print("❌ Голосовой режим недоступен")
        return ""
    for attempt in range(retries + 1):
        print("🎤 Слушаю...", end="", flush=True)
        text = voice.listen(timeout=5, phrase_limit=8)
        if text:
            print(f" {text}")
            return text
        if attempt < retries:
            print(" (повторите)")
    print(" (не расслышал)")
    return ""


def speak_output(text: str) -> None:
    if not text:
        return
    VoiceHandler().speak(text)
