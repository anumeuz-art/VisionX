import os
import threading
import asyncio
import time
import cv2
import tempfile
import keyboard
from recorder import ScreenRecorder
from tts_manager import TTSManager
from ui import ScreenRecorderUI
from prompts import get_prompt_text as get_prompt, get_random_prompt_text as get_random_prompt
from PyQt5.QtWidgets import QSplashScreen, QLabel, QVBoxLayout, QWidget, QProgressBar, QApplication, QDialog, QPushButton
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QPixmap

class ScreenRecorderApp(ScreenRecorderUI):
    def __init__(self):
        self.recorder = ScreenRecorder()
        self.create_loading_screen("Loading TTS Model...")
        super().__init__(recorder=self.recorder)
        self.analyzing_video = False
        if hasattr(self, 'splash') and self.splash.isVisible(): self.splash.close()
        self.signals.video_analysis_status.connect(self.update_video_analysis_status)
        self.hotkey_input.hotkeyChanged.connect(self.on_hotkey_changed)
        self.analyze_button.clicked.connect(self._trigger_video_analysis)
        self.hotkey_input.init()

    def on_hotkey_changed(self, h): keyboard.add_hotkey(h, self._trigger_video_analysis)
    def update_video_analysis_status(self, s):
        if s in ["error", "completed"]: self.signals.status_update.emit("Ready")

    def create_loading_screen(self, msg):
        import random
        splashes = [
            "Now with 100% more AI!", "Optimized for biological units", 
            "Thinking in layers!", "Syncing neural nodes...", 
            "Better than your organic brain!", "1.21.AI — The Update!",
            "Cyberpunk version ready!", "VisionX: Made in Uzbekistan!",
            "Loading Neural Core...", "Bypassing firewalls..."
        ]
        
        self.splash = QDialog(None, Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.splash.resize(500, 350)
        self.splash.setStyleSheet("background-color: #0f111a; border: 2px solid #3D84C6; border-radius: 15px;")
        
        layout = QVBoxLayout(self.splash)
        
        # Icon
        icon_label = QLabel()
        pixmap = QPixmap("icon.png")
        if not pixmap.isNull():
            icon_label.setPixmap(pixmap.scaled(120, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)
        
        # Title like Minecraft
        title = QLabel("VISIONX")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: white; font-size: 40px; font-weight: bold; margin-top: 20px;")
        layout.addWidget(title)
        
        # Splash text (Yellow and slanted)
        self.splash_text_label = QLabel(random.choice(splashes))
        self.splash_text_label.setObjectName("splash_text")
        self.splash_text_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.splash_text_label)
        
        layout.addStretch()
        
        # Status text
        self.loading_label = QLabel(msg)
        self.loading_label.setStyleSheet("color: #888; font-size: 12px;")
        self.loading_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.loading_label)
        
        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setObjectName("splash_progress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(20)
        layout.addWidget(self.progress_bar)
        
        self.splash.show()
        
        # Fake progress animation to look like it's loading modules
        for i in range(101):
            if i == 20: self.loading_label.setText("Initializing Neural Core...")
            if i == 40: self.loading_label.setText("Syncing Syllable Weights...")
            if i == 60: self.loading_label.setText("Loading Vision Protocols...")
            if i == 80: self.loading_label.setText("Verifying API Node Stability...")
            self.progress_bar.setValue(i)
            QApplication.processEvents()
            time.sleep(0.02) # Fast but visible load

    async def get_sarcastic_commentary(self, api_key=None, context_id="sarcastic_friend", tts_enabled=True, tts_volume=None, tts_rate=None, tts_voice=None, prompt_title=None):
        from prompts import get_prompt_text, get_random_prompt_text
        try:
            prep_start = time.time()
            engine = self.settings.value("engine_mode", "gemini")
            user_info = self.user_memory_input.toPlainText().strip()
            prompt = get_prompt_text(prompt_title, user_info) or get_random_prompt_text(user_info)
            
            # Sync keys
            self.recorder.gemini_api.api_key = self.api_key_input.toPlainText().strip()
            self.recorder.groq_api.api_key = self.groq_key_input.toPlainText().strip()
            self.recorder.mistral_api.api_key = self.mistral_key_input.toPlainText().strip()
            self.recorder.openrouter_api.api_key = self.openrouter_key_input.toPlainText().strip()

            if engine in ["groq", "mistral", "openrouter", "ollama"]:
                frame = self.recorder.get_last_frame_bytes()
                if not frame: return {"commentary": "No frames", "error": True}
                api_start = time.time()
                if engine == "groq": res = await self.recorder.groq_api.analyze_frame(frame, prompt)
                elif engine == "mistral": res = await self.recorder.mistral_api.analyze_frame(frame, prompt)
                elif engine == "openrouter": res = await self.recorder.openrouter_api.analyze_frame(frame, prompt)
                else: res = await self.recorder.ollama_api.analyze_frame_local(frame, prompt)
                api_result = {"commentary": res, "api_request_time": time.time() - api_start}
            else:
                frames = await self.recorder._prepare_video_frames(5.0)
                if not frames: return {"commentary": "No frames", "error": True}
                v_bytes = self.recorder._encode_frames_to_video(frames)
                a_bytes = self.recorder._prepare_audio_bytes(5.0)
                api_start = time.time()
                try: res = await self._get_gemini_response(v_bytes, context_id, prompt_title, a_bytes)
                except Exception as e: return {"commentary": f"Gemini Error: {e}", "error": True}
                api_result = res

            self._handle_tts_output(api_result["commentary"], tts_enabled, tts_volume, tts_rate, tts_voice)
            return {**api_result, "total_time": time.time() - prep_start}
        except Exception as e: return {"commentary": f"App Error: {e}", "error": True}

    async def _get_gemini_response(self, v, cid, pt, a=None):
        prompt = get_prompt(pt) or get_random_prompt()
        ctx = self.recorder.context_storage.get(cid, None)
        res = await self.recorder.gemini_api.analyze_video(v, prompt, ctx, a)
        self.recorder.context_storage[cid] = {"last_response": res.strip(), "timestamp": time.time()}
        return {"commentary": res.strip(), "api_request_time": 0}

    def _handle_tts_output(self, text, enabled, vol, rate, voice):
        if not (enabled and text and self.tts_manager): return
        if vol is not None: self.tts_manager.set_tts_properties(volume=vol/100.0)
        self.recorder.thread_pool.submit(self.tts_manager.speak_text, text)

    def _trigger_video_analysis(self):
        if self.analyzing_video: return
        self.analyzing_video = True; self.signals.status_update.emit("Thinking...")
        def runner():
            loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
            res = loop.run_until_complete(self.get_sarcastic_commentary(prompt_title=self.prompt_combo.currentText()))
            self.signals.commentary_received.emit(res.get("commentary", "Error"))
            self.signals.video_analysis_status.emit("completed" if not res.get("error") else "error")
            self.analyzing_video = False
        threading.Thread(target=runner, daemon=True).start()
