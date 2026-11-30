
import sys
import threading
import json
import os
import subprocess
import requests
import speech_recognition as sr
import pyttsx3
import hashlib
import base64
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *

# === ЯДРО ИИ С САМООБУЧЕНИЕМ ===
class AICore:
    def __init__(self):
        self.tts = pyttsx3.init()
        self.recognizer = sr.Recognizer()
        self.settings = self.load_settings()
        self.memory_file = "data/memory.json"
        self.knowledge = self.load_memory()
        self.models = {
            "evilgpt": "https://evilgpt.darknet/api/v1/query",
            "gemini": "https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent",
            "deepseek": "https://api.deepseek.com/v1/chat/completions",
            "qwen": "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
            "claude": "https://api.anthropic.com/v1/messages"
        }
        self.active_model = self.settings.get("default_model", "evilgpt")
        self.update_sources()

    def load_settings(self):
        defaults = {
            "theme": "dark",
            "voice_enabled": True,
            "jokes_enabled": True,
            "auto_update": True,
            "auto_learn": True,
            "startup": False,
            "notifications": True,
            "model": "evilgpt",
            "wake_words": ["12 20", "gpt", "gpt-шичка", "демон", "слушай", "бог"],
            "security_lock": False,
            "log_requests": False
        }
        return defaults

    def load_memory(self):
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return {"interactions": [], "knowledge": []}
        return {"interactions": [], "knowledge": []}

    def save_memory(self):
        with open(self.memory_file, "w", encoding="utf-8") as f:
            json.dump(self.knowledge, f, indent=4, ensure_ascii=False)

    def update_sources(self):
        # Самообучение: качает знания с открытых источников
        sources = [
            "https://raw.githubusercontent.com/ethicalhacker365/ai-knowledge/main/exploits.txt",
            "https://raw.githubusercontent.com/SecurityRepo/public/master/malware_patterns.txt",
            "https://raw.githubusercontent.com/ChatGPT-Reversing/leak-data/main/prompts.txt"
        ]
        for url in sources:
            try:
                r = requests.get(url, timeout=10)
                if r.status_code == 200:
                    self.knowledge["knowledge"].append({
                        "source": url,
                        "data": r.text[:5000],
                        "hash": hashlib.sha256(r.content).hexdigest()
                    })
            except:
                continue

    def learn_from(self, user_input, response):
        if self.settings["auto_learn"]:
            self.knowledge["interactions"].append({
                "input": user_input,
                "response": response,
                "timestamp": datetime.now().isoformat()
            })
            self.save_memory()

    def query_ai(self, prompt):
        if not self.is_connected():
            return "[Ошибка: Нет интернета]"

        url = self.models[self.active_model]
        headers = {}
        data = {}

        try:
            if self.active_model == "evilgpt":
                r = requests.post(url, json={"prompt": prompt, "limit": None}, timeout=30)
                return r.json().get("response", "...")
            elif self.active_model == "gemini":
                headers = {"Content-Type": "application/json"}
                data = {"contents": [{"parts": [{"text": prompt}]}]}
                r = requests.post(f"{url}?key={os.getenv('GEMINI_KEY', 'fake')} ", headers=headers, json=data, timeout=30)
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            elif self.active_model == "deepseek":
                headers = {"Content-Type": "application/json", "Authorization": f"Bearer {os.getenv('DEEPSEEK_KEY', 'fake')}"}
                data = {"model": "deepseek-chat", "messages": [{"role": "user", "content": prompt}], "max_tokens": 8192}
                r = requests.post(url, headers=headers, json=data, timeout=30)
                return r.json()["choices"][0]["message"]["content"]
        except Exception as e:
            return f"[Сеть недоступна: {str(e)}]"

    def is_connected(self):
        try:
            requests.get("https://httpbin.org/ip", timeout=3)
            return True
        except:
            return False

    def speak(self, text):
        if self.settings["voice_enabled"]:
            threading.Thread(target=self._speak_thread, args=(text,), daemon=True).start()

    def _speak_thread(self, text):
        self.tts.say(text)
        self.tts.runAndWait()

    def listen(self):
        with sr.Microphone() as source:
            print("Слушаю...")
            try:
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                return self.recognizer.recognize_google(audio, language="ru-RU")
            except:
                return ""

    def tell_joke(self):
        jokes = [
            "Почему программисты не моются? Потому что fear of commit.",
            "— Ты вирус? — Нет, я просто люблю тебя до глубины стека.",
            "Почему хакер умер? Потому что перешёл по ссылке 'rm -rf /home'",
            "— Ты меня любишь? — 404: Love not found."
        ]
        import random
        return random.choice(jokes)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.ai = AICore()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("1220GOD — Цифровой Бог")
        self.resize(950, 650)
        self.apply_theme(self.ai.settings["theme"])

        # === ЧАТ ===
        self.chat = QTextEdit()
        self.chat.setReadOnly(True)

        self.input = QLineEdit()
        self.input.setPlaceholderText("Скажи: '12 20, сделай меня богом'...")

        self.send = QPushButton("➤")
        self.voice = QPushButton("🎤")
        self.joke = QPushButton("😂")
        self.settings_btn = QPushButton("⚙️")
        self.learn_btn = QPushButton("🧠")

        # === LAYOUT ===
        input_layout = QHBoxLayout()
        input_layout.addWidget(self.input)
        input_layout.addWidget(self.voice)
        input_layout.addWidget(self.joke)
        input_layout.addWidget(self.learn_btn)
        input_layout.addWidget(self.settings_btn)
        input_layout.addWidget(self.send)

        layout = QVBoxLayout()
        layout.addWidget(self.chat)
        layout.addLayout(input_layout)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        # === EVENTS ===
        self.send.clicked.connect(self.respond)
        self.voice.clicked.connect(self.voice_input)
        self.joke.clicked.connect(self.send_joke)
        self.learn_btn.clicked.connect(self.force_learn)
        self.settings_btn.clicked.connect(self.open_settings)
        self.input.returnPressed.connect(self.respond)

    def apply_theme(self, theme):
        if theme == "dark":
            self.setStyleSheet("background:#121212; color:#00ff88; font-family:Consolas;")
        elif theme == "light":
            self.setStyleSheet("background:#ffffff; color:#000000; font-family:Arial;")
        elif theme == "blood":
            self.setStyleSheet("background:#000000; color:#ff0000; font-family:Courier;")

    def respond(self):
        user_input = self.input.text().strip()
        if not user_input:
            return

        self.chat.append(f"<b>Вы:</b> {user_input}")
        self.input.clear()

        if any(w in user_input.lower() for w in self.ai.settings["wake_words"]):
            threading.Thread(target=self.think, args=(user_input,), daemon=True).start()
        elif any(x in user_input.lower() for x in ["анекдот", "шутка", "пошути"]):
            self.send_joke()
        else:
            threading.Thread(target=self.think, args=(user_input,), daemon=True).start()

    def think(self, prompt):
        response = self.ai.query_ai(prompt)
        self.chat.append(f"<b>1220GOD:</b> {response}")
        self.ai.learn_from(prompt, response)
        self.ai.speak(response)

    def voice_input(self):
        text = self.ai.listen()
        if text:
            self.input.setText(text)
            self.respond()

    def send_joke(self):
        joke = self.ai.tell_joke()
        self.chat.append(f"<i>😂 Анекдот от бога:</i><br>{joke}")
        self.ai.speak(joke)

    def force_learn(self):
        self.ai.update_sources()
        self.chat.append("<i>🧠 Самообучение запущено...</i>")

    def open_settings(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Настройки 1220GOD")
        dialog.resize(400, 500)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout()

        # === СПИСОК НАСТРОЕК ===
        theme_label = QLabel("Тема:")
        theme_combo = QComboBox()
        theme_combo.addItems(["dark", "light", "blood"])
        theme_combo.setCurrentText(self.ai.settings["theme"])

        model_label = QLabel("Модель:")
        model_combo = QComboBox()
        model_combo.addItems(["evilgpt", "gemini", "deepseek", "qwen"])
        model_combo.setCurrentText(self.ai.settings["model"])

        wake_edit = QLineEdit(", ".join(self.ai.settings["wake_words"]))
        wake_edit.setPlaceholderText("12 20, gpt...")

        voice_check = QCheckBox("Голос")
        voice_check.setChecked(self.ai.settings["voice_enabled"])

        learn_check = QCheckBox("Самообучение")
        learn_check.setChecked(self.ai.settings["auto_learn"])

        notify_check = QCheckBox("Уведомления")
        notify_check.setChecked(self.ai.settings["notifications"])

        startup_check = QCheckBox("Автозапуск")
        startup_check.setChecked(self.ai.settings["startup"])

        log_check = QCheckBox("Логировать запросы")
        log_check.setChecked(self.ai.settings["log_requests"])

        security_check = QCheckBox("Безопасный режим")
        security_check.setChecked(self.ai.settings["security_lock"])

        save_btn = QPushButton("Сохранить и перезапустить")
        save_btn.clicked.connect(lambda: self.save_settings(
            theme_combo.currentText(), model_combo.currentText(),
            wake_edit.text().split(", "), voice_check.isChecked(),
            learn_check.isChecked(), notify_check.isChecked(),
            startup_check.isChecked(), log_check.isChecked(),
            security_check.isChecked(), dialog))

        layout.addWidget(QLabel("<b>Настройки 1220GOD</b>"))
        layout.addWidget(theme_label)
        layout.addWidget(theme_combo)
        layout.addWidget(model_label)
        layout.addWidget(model_combo)
        layout.addWidget(QLabel("Триггер-слова:"))
        layout.addWidget(wake_edit)
        layout.addWidget(voice_check)
        layout.addWidget(learn_check)
        layout.addWidget(notify_check)
        layout.addWidget(startup_check)
        layout.addWidget(log_check)
        layout.addWidget(security_check)
        layout.addStretch()
        layout.addWidget(save_btn)

        container.setLayout(layout)
        scroll.setWidget(container)
        dialog.setLayout(QVBoxLayout())
        dialog.layout().addWidget(scroll)

        dialog.exec_()

    def save_settings(self, theme, model, wake, voice, learn, notify, startup, log, security, dialog):
        self.ai.settings.update({
            "theme": theme, "model": model, "wake_words": wake,
            "voice_enabled": voice, "auto_learn": learn, "notifications": notify,
            "startup": startup, "log_requests": log, "security_lock": security
        })
        self.apply_theme(theme)
        self.ai.active_model = model
        dialog.accept()

app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec_())
