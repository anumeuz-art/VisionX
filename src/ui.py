import os
import threading
import asyncio
import time
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QSpinBox,
    QGroupBox, QComboBox, QApplication, QFrame
)
from PyQt5.QtCore import Qt, pyqtSlot, QMetaObject, Q_ARG, QObject, pyqtSignal, QSettings
from PyQt5.QtGui import QKeySequence, QFont, QIcon
import keyboard
from hotkey_input import HotkeyInput
from prompts import get_all_prompts, get_prompt_text as get_prompt, load_prompts
from translations import TRANSLATIONS
from tts_manager import TTSManager
from styles import get_qss_theme

class UISignals(QObject):
    analysis_result = pyqtSignal(str)
    status_update = pyqtSignal(str)
    commentary_received = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    video_analysis_status = pyqtSignal(str)

class ScreenRecorderUI(QMainWindow):
    def __init__(self, recorder):
        super().__init__()
        self.recorder = recorder
        self.setWindowIcon(QIcon("icon.png"))
        self.settings = QSettings("VisionX", "VisionX_App")
        self.current_language = self.settings.value("language", "en")
        load_prompts(self.current_language)
        self.signals = UISignals()
        self.signals.analysis_result.connect(self.update_analysis_result)
        self.signals.status_update.connect(self.update_status)
        self.signals.commentary_received.connect(self.update_commentary)
        self.signals.error_occurred.connect(self.update_error_occurred)
        
        self.initUI()
        self.apply_theme()
        self.load_saved_settings()
        
        self.tts_manager = TTSManager(self.current_language)
        self.tts_manager.signals.speech_complete.connect(self.on_speech_complete)
        self.tts_manager.signals.error_occurred.connect(self.on_tts_error)
        self.wait_for_tts_model_loaded()
        self.update_tts_properties()
        self.load_saved_tts_settings()

    def apply_theme(self):
        self.setStyleSheet(get_qss_theme("dark"))

    def initUI(self):
        self.setWindowTitle("VisionX AI Assistant")
        self.setGeometry(100, 100, 800, 850)
        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Header with Title
        header_layout = QHBoxLayout()
        title_label = QLabel("VISIONX")
        title_label.setObjectName("window_title")
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        
        self.language_combo = QComboBox()
        self.language_combo.addItem("🇺🇸 EN", "en"); 
        self.language_combo.addItem("🇷🇺 RU", "ru");
        self.language_combo.addItem("🇺🇿 UZ", "uz")
        idx = self.language_combo.findData(self.current_language)
        if idx >= 0: self.language_combo.setCurrentIndex(idx)
        self.language_combo.currentIndexChanged.connect(self.change_language)
        header_layout.addWidget(self.language_combo)
        main_layout.addLayout(header_layout)

        # Status Bar
        self.status_label = QLabel(TRANSLATIONS[self.current_language]["status_ready"])
        self.status_label.setObjectName("status_label")
        self.status_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.status_label)

        # Main Grid Layout for Controls
        grid_layout = QHBoxLayout()
        
        # Left Side - Capturing Protocol
        left_panel = QVBoxLayout()
        rec_section = QGroupBox(TRANSLATIONS[self.current_language]["recording_controls"])
        rec_layout = QVBoxLayout(rec_section)
        
        buf_row = QHBoxLayout()
        buf_row.addWidget(QLabel(TRANSLATIONS[self.current_language]["buffer_size"]))
        self.buffer_size_spinner = QSpinBox(); self.buffer_size_spinner.setRange(5, 60)
        self.buffer_size_spinner.setValue(self.recorder.buffer_size)
        self.buffer_size_spinner.valueChanged.connect(self.update_buffer_size)
        buf_row.addWidget(self.buffer_size_spinner)
        rec_layout.addLayout(buf_row)

        self.start_button = QPushButton(TRANSLATIONS[self.current_language]["start_recording"])
        self.start_button.setFixedHeight(45)
        self.start_button.clicked.connect(self.start_capture); rec_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton(TRANSLATIONS[self.current_language]["stop_recording"])
        self.stop_button.setFixedHeight(45)
        self.stop_button.clicked.connect(self.stop_capture); self.stop_button.setEnabled(False)
        rec_layout.addWidget(self.stop_button)
        left_panel.addWidget(rec_section)

        # AI Core Settings
        ana_section = QGroupBox(TRANSLATIONS[self.current_language]["analysis_controls"])
        ana_layout = QVBoxLayout(ana_section)
        
        ana_layout.addWidget(QLabel("Neural Engine:"))
        self.engine_combo = QComboBox()
        self.engine_combo.addItem("Gemini 2.0 (Video/Audio)", "gemini")
        self.engine_combo.addItem("Groq (Super Fast)", "groq")
        self.engine_combo.addItem("Mistral (Pixtral)", "mistral")
        self.engine_combo.addItem("OpenRouter (Gemini)", "openrouter")
        self.engine_combo.addItem("Ollama (Local)", "ollama")
        self.engine_combo.currentIndexChanged.connect(self.save_engine_mode)
        ana_layout.addWidget(self.engine_combo)

        ana_layout.addWidget(QLabel(TRANSLATIONS[self.current_language]["prompt"]))
        self.prompt_combo = QComboBox()
        for p in get_all_prompts(): self.prompt_combo.addItem(p["title"])
        self.prompt_combo.currentTextChanged.connect(self.save_selected_prompt)
        ana_layout.addWidget(self.prompt_combo)
        left_panel.addWidget(ana_section)
        grid_layout.addLayout(left_panel, 1)

        # Right Side - Analysis & TTS
        right_panel = QVBoxLayout()
        act_section = QGroupBox("Execution & Trigger")
        act_layout = QVBoxLayout(act_section)
        
        self.analyze_button = QPushButton(TRANSLATIONS[self.current_language]["run_analysis"])
        self.analyze_button.setFixedHeight(50)
        self.analyze_button.setEnabled(False); self.analyze_button.clicked.connect(self.run_analysis)
        act_layout.addWidget(self.analyze_button)
        
        hk_row = QHBoxLayout()
        hk_row.addWidget(QLabel(TRANSLATIONS[self.current_language]["hotkey"]))
        self.hotkey_input = HotkeyInput(); self.hotkey_input.textChanged.connect(self.save_hotkey)
        hk_row.addWidget(self.hotkey_input)
        act_layout.addLayout(hk_row)
        right_panel.addWidget(act_section)

        tts_section = QGroupBox("Audio Neuralization")
        tts_layout = QVBoxLayout(tts_section)
        
        vol_row = QHBoxLayout(); vol_row.addWidget(QLabel(TRANSLATIONS[self.current_language]["tts_volume"]))
        self.volume_slider = QSpinBox(); self.volume_slider.setRange(0, 100); self.volume_slider.valueChanged.connect(self.update_tts_volume)
        vol_row.addWidget(self.volume_slider); tts_layout.addLayout(vol_row)
        
        spd_row = QHBoxLayout(); spd_row.addWidget(QLabel(TRANSLATIONS[self.current_language]["tts_speed"]))
        self.speed_slider = QSpinBox(); self.speed_slider.setRange(50, 300); self.speed_slider.valueChanged.connect(self.update_tts_speed)
        spd_row.addWidget(self.speed_slider); tts_layout.addLayout(spd_row)

        tts_layout.addWidget(QLabel(TRANSLATIONS[self.current_language]["tts_voice"]))
        self.voice_combo = QComboBox(); self.voice_combo.currentIndexChanged.connect(self.update_tts_voice)
        tts_layout.addWidget(self.voice_combo)
        right_panel.addWidget(tts_section)
        grid_layout.addLayout(right_panel, 1)
        
        main_layout.addLayout(grid_layout)

        # Results Stream (Full Width)
        res_section = QGroupBox(TRANSLATIONS[self.current_language]["analysis_results"])
        res_layout = QVBoxLayout(res_section)
        self.analysis_result = QTextEdit()
        self.analysis_result.setReadOnly(True)
        self.analysis_result.setPlaceholderText("Awaiting neural stream...")
        res_layout.addWidget(self.analysis_result)
        main_layout.addWidget(res_section, 2)

        # API Settings (Collapsible feel)
        api_section = QGroupBox("Neural Keys Interface")
        api_layout = QVBoxLayout(api_section)
        self.api_key_input = QTextEdit(); self.api_key_input.setMaximumHeight(35); self.api_key_input.setPlaceholderText("Gemini API Key...")
        self.groq_key_input = QTextEdit(); self.groq_key_input.setMaximumHeight(35); self.groq_key_input.setPlaceholderText("Groq API Key...")
        self.mistral_key_input = QTextEdit(); self.mistral_key_input.setMaximumHeight(35); self.mistral_key_input.setPlaceholderText("Mistral API Key...")
        self.openrouter_key_input = QTextEdit(); self.openrouter_key_input.setMaximumHeight(35); self.openrouter_key_input.setPlaceholderText("OpenRouter API Key...")
        self.groq_key_input = QTextEdit(); self.groq_key_input.setMaximumHeight(35); self.groq_key_input.setPlaceholderText("Groq API Key...")
        api_layout.addWidget(self.api_key_input)
        api_layout.addWidget(self.groq_key_input)
        api_layout.addWidget(self.mistral_key_input)
        api_layout.addWidget(self.openrouter_key_input)
        main_layout.addWidget(api_section)

        # User Memory Section
        mem_section = QGroupBox("User Profile Memory")
        mem_layout = QVBoxLayout(mem_section)
        self.user_memory_input = QTextEdit()
        self.user_memory_input.setMaximumHeight(60)
        self.user_memory_input.setPlaceholderText("Tell VisionX about yourself (e.g., Loves anime, prefers coffee, fan of Interstellar)...")
        mem_layout.addWidget(self.user_memory_input)
        main_layout.addWidget(mem_section)

        self.setCentralWidget(central_widget)

    def load_saved_settings(self):
        self.buffer_size_spinner.setValue(self.settings.value("buffer_size", 10, type=int))
        self.api_key_input.setText(self.settings.value("api_key", ""))
        self.groq_key_input.setText(self.settings.value("groq_key", ""))
        self.mistral_key_input.setText(self.settings.value("mistral_key", ""))
        self.openrouter_key_input.setText(self.settings.value("openrouter_key", ""))
        self.user_memory_input.setText(self.settings.value("user_memory", ""))
        self.hotkey_input.setText(self.settings.value("hotkey", "Pause"))
        mode = self.settings.value("engine_mode", "gemini")
        idx = self.engine_combo.findData(mode)
        if idx >= 0: self.engine_combo.setCurrentIndex(idx)
        prompt = self.settings.value("selected_prompt", "")
        if prompt:
            idx = self.prompt_combo.findText(prompt)
            if idx >= 0: self.prompt_combo.setCurrentIndex(idx)

    def save_engine_mode(self, idx): self.settings.setValue("engine_mode", self.engine_combo.itemData(idx))
    def save_selected_prompt(self, t): self.settings.setValue("selected_prompt", t)
    def save_hotkey(self): self.settings.setValue("hotkey", self.hotkey_input.toPlainText())
    def update_buffer_size(self, v): self.recorder.set_buffer_size(v); self.settings.setValue("buffer_size", v)

    def start_capture(self):
        self.settings.setValue("api_key", self.api_key_input.toPlainText().strip())
        self.settings.setValue("groq_key", self.groq_key_input.toPlainText().strip())
        self.settings.setValue("user_memory", self.user_memory_input.toPlainText().strip())
        self.recorder.start_capture(self.api_key_input.toPlainText().strip())
        self.update_status(TRANSLATIONS[self.current_language]["status_capturing"])
        self.start_button.setEnabled(False); self.stop_button.setEnabled(True); self.analyze_button.setEnabled(True)

    def stop_capture(self):
        self.recorder.stop_capture()
        self.update_status(TRANSLATIONS[self.current_language]["status_ready"])
        self.start_button.setEnabled(True); self.stop_button.setEnabled(False); self.analyze_button.setEnabled(False)

    def update_tts_volume(self, v): self.tts_manager.set_tts_properties(volume=v/100.0); self.settings.setValue("tts_volume", v)
    def update_tts_speed(self, v): self.tts_manager.set_tts_properties(rate=v/150.0); self.settings.setValue("tts_speed", v)
    def update_tts_voice(self, idx):
        v_id = self.voice_combo.itemData(idx)
        if v_id and v_id != "default": self.tts_manager.set_tts_properties(voice=v_id)
        self.settings.setValue("tts_voice", v_id)

    def update_analysis_result(self, r): self.analysis_result.setText(r)
    def update_status(self, s): self.status_label.setText(s)
    def update_commentary(self, c): self.analysis_result.setText(c)
    def update_error_occurred(self, e): self.status_label.setText(f"ERROR: {e}")
    def on_speech_complete(self): self.analyze_button.setEnabled(True); self.signals.video_analysis_status.emit("completed")
    def on_tts_error(self, e): print(f"TTS Error: {e}"); self.signals.video_analysis_status.emit("error")

    def run_analysis(self):
        # Implementation in screen_recorder_app.py
        pass

    def wait_for_tts_model_loaded(self):
        while self.tts_manager.model is None: QApplication.processEvents(); time.sleep(0.1)
    
    def update_tts_properties(self):
        self.voice_combo.clear(); self.voice_combo.addItem("Default (Neural Mode)", "default")
        for v in self.tts_manager.get_available_voices():
            lang = "RU" if "ru" in v['id'].lower() else "EN"
            self.voice_combo.addItem(f"{v['name']} ({lang})", v['id'])

    def load_saved_tts_settings(self):
        self.volume_slider.setValue(self.settings.value("tts_volume", 100, type=int))
        self.speed_slider.setValue(self.settings.value("tts_speed", 150, type=int))

    def change_language(self, idx):
        l = self.language_combo.itemData(idx); self.current_language = l; self.settings.setValue("language", l); load_prompts(l)
        # Update UI texts
        self.initUI()
        self.apply_theme()
        self.load_saved_settings()
        self.update_tts_properties()
        self.load_saved_tts_settings()
