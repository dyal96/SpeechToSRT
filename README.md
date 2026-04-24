# Speech to SRT 🎙️

A powerful, standalone, and fully portable Speech-to-Text transcription tool that generates `.srt` subtitle files from audio and video files. It features a clean GUI, batch processing, watch folder mode, and supports the three leading Whisper transcription engines for optimal performance on any hardware.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)

## ✨ Features

- **Three Powerful Engines**: Choose between `openai-whisper`, `faster-whisper`, and `insanely-fast-whisper` (via Hugging Face Transformers) based on your speed and hardware requirements.
- **100% Portable / USB Drive Ready**: Run the installer once, and you can move the entire folder to a USB drive and run it on any offline Windows machine without needing to install Python or FFmpeg!
- **Zero-Config Plug & Play**: If you already have Python and FFmpeg on your system, just run `transcribe_gui.bat`. It will dynamically detect and auto-install any missing libraries on the fly!
- **Auto Hardware Detection**: Automatically detects your system's RAM and GPU VRAM to recommend the optimal model size, and automatically leverages CUDA for GPU acceleration.
- **Offline Custom Models**: Safely downloads all models into a localized `/models` folder to keep your C: drive clean. Fully supports pointing to custom offline models.
- **Batch Processing**: Transcribe an entire folder of video/audio files with one click.
- **Watch Mode**: Automatically monitor a folder and transcribe files the moment they are dropped in.

---

## 🚀 Getting Started

### Method 1: The Portable Installer (Recommended for USB Drives)
This method makes the app completely standalone. It downloads its own embedded version of Python and FFmpeg.

1. Double-click `install.bat`.
2. Wait for it to download portable Python, FFmpeg, and the required dependencies.
3. You can now move this folder to a USB drive and use it anywhere. 

### Method 2: Plug & Play (For developers with Python/FFmpeg)
If you already have Python and FFmpeg installed globally on your machine:
1. Double-click `transcribe_gui.bat` (or run `python transcribe_to_srt.py`).
2. The script will instantly verify FFmpeg and auto-install any missing Python dependencies (`faster-whisper`, `torch`, etc.) while streaming the progress to the GUI log.

---

## 💻 Usage 

### Graphical Interface (GUI)
Run `transcribe_gui.bat`. 
- **Transcribe Single File**: Browse for an audio/video file and hit Start.
- **Batch Process**: Select an input directory full of media, and it will churn through all of them.
- **Engine Selection**: Select `insanely-fast-whisper` for the fastest possible chunk-level transcription on high-end GPUs, or `faster-whisper` for excellent speed with low memory overhead.
- **Cancel Support**: Safely abort long-running transcriptions with the click of a button.

### Command Line (CLI)
You can also run the tool entirely via the command line for automation:

```bash
# Basic transcription
python transcribe_to_srt.py --cli -i video.mp4

# Force an engine and model size
python transcribe_to_srt.py --cli -i video.mp4 -e faster-whisper -m small

# Batch process a folder
python transcribe_to_srt.py --cli -i ./input_folder -o ./output_folder

# View hardware stats and recommended models
python transcribe_to_srt.py --info
```

### Watch Mode
Run `start_watch_mode.bat`. Any audio or video files dropped into the `input/` folder will be automatically detected, transcribed, and saved as a `.srt` file in the `output/` folder.

---

## 🧠 Managing Models

This application is designed to keep your system clean. All models are cached locally in the `models/` directory.

- **OpenAI Whisper**: Downloads sizes (`tiny`, `small`, etc.) directly to the `models/` folder.
- **Insanely-Fast-Whisper**: Overrides the default Hugging Face cache to store models securely in `models/hf_cache`.
- **Custom Local Models**: Have a pre-downloaded CTranslate2 model for `faster-whisper`? Just drop the folder inside the `models/` directory (e.g., `models/my_custom_model`). The GUI will automatically detect it and add it to the Model dropdown!

---

## 🛠 Supported Formats
`.mp3`, `.wav`, `.flac`, `.aac`, `.ogg`, `.wma`, `.m4a`, `.mp4`, `.mkv`, `.avi`, `.mov`, `.webm`, `.wmv`, `.flv`, `.ts`, `.mka`

## 📝 License
This project is open-source and available under the MIT License.
