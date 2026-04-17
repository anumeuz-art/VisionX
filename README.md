# VisionX: AI Screen Intelligence 2.0

VisionX is a next-generation neural interface designed for real-time screen analysis and interactive AI assistance. Powered by advanced LLM engines (Gemini, Groq, Mistral, Ollama), it transforms your desktop experience into a synchronized data stream.

## Key Features
- **Neural Sync Protocol:** Real-time capture and analysis of video/audio streams.
- **Multi-Engine Integration:** Seamless switching between cloud nodes (Gemini, Groq, Mistral) and local execution (Ollama).
- **Acoustic Neuralization:** High-quality local Text-to-Speech (Silero) for AI auditory output.
- **Cyberpunk UI:** Modern dark interface with glassmorphism elements and intuitive control grid.
- **Dual Language Protocol:** Full support for English and Russian neural locales.

## System Requirements
- **OS:** Windows 10/11 (64-bit).
- **Python:** 3.10+ (3.12 recommended).
- **GPU:** NVIDIA (recommended for NVENC acceleration).

## Initialization

1. **Clone the Sync Node:**
   ```bash
   git clone https://github.com/your-repo/visionx.git
   cd visionx
   ```

2. **Setup Neural Environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure API Nodes:**
   Input your Gemini or Groq keys directly into the "Neural Keys Interface" within the app.

## Operation

```bash
python src/main.py
```

### Usage
1. Initialize the **SYNC INTERFACE**.
2. Select your **Intelligence Node** (Prompt personality).
3. Trigger **NEURAL ANALYSIS** via button or hotkey (Default: `Pause`).
4. Experience real-time auditory feedback from the **VisionX Nexus**.

## Architecture
- `src/main.py` — Sync entry point.
- `src/ui.py` — Neural interface logic.
- `src/styles.py` — Visual protocol definitions.
- `src/tts_manager.py` — Acoustic output engine.
- `src/recorder.py` — Data capture stream.

## Neural Node Author
Laziz (@anumeuz-art)
