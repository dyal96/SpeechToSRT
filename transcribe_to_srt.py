"""
Speech to SRT - Transcription Tool
===================================
GUI mode:   python transcribe_to_srt.py
CLI mode:   python transcribe_to_srt.py --cli -i file.mp4
Batch:      python transcribe_to_srt.py --cli -i ./input -o ./output
Watch:      python transcribe_to_srt.py --cli --watch -i ./input -o ./output
Info:       python transcribe_to_srt.py --info
"""

import sys, os, time, argparse, threading, struct, ctypes, glob, json
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent.resolve()
MODELS_DIR = SCRIPT_DIR / "models"
SUPPORTED = (".mp3",".wav",".flac",".aac",".ogg",".wma",".m4a",
             ".mp4",".mkv",".avi",".mov",".webm",".wmv",".flv",".ts",".mka")
MODELS = ["tiny","base","small","medium","large"]
LANGUAGES = ["auto","en","hi","es","fr","de","it","pt","ja","ko","zh","ar","ru","nl","tr","pl"]

# ═══════════════════════════════════════════════════════════════
#  Hardware Detection
# ═══════════════════════════════════════════════════════════════
def get_ram_gb():
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(stat)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return stat.ullTotalPhys / (1024**3)
    except:
        return 8.0

def get_gpu_info():
    try:
        import torch
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            return {"name": props.name, "vram_gb": props.total_mem / (1024**3), "cuda": True}
    except:
        pass
    return {"name": "None", "vram_gb": 0, "cuda": False}

def recommend_model():
    gpu = get_gpu_info()
    ram = get_ram_gb()
    if gpu["cuda"]:
        vram = gpu["vram_gb"]
        if vram >= 10: return "large"
        if vram >= 5:  return "medium"
        if vram >= 2:  return "small"
        return "base"
    else:
        if ram >= 16: return "medium"
        if ram >= 8:  return "small"
        if ram >= 4:  return "base"
        return "tiny"

def print_hw_info():
    gpu = get_gpu_info()
    ram = get_ram_gb()
    rec = recommend_model()
    print(f"\n{'='*50}")
    print(f"  HARDWARE INFO")
    print(f"{'='*50}")
    print(f"  RAM:       {ram:.1f} GB")
    print(f"  GPU:       {gpu['name']}")
    print(f"  VRAM:      {gpu['vram_gb']:.1f} GB" if gpu['cuda'] else "  CUDA:      Not available (CPU mode)")
    print(f"  Recommend: {rec}")
    print(f"{'='*50}\n")
    return rec

# ═══════════════════════════════════════════════════════════════
#  Model Manager
# ═══════════════════════════════════════════════════════════════
def ensure_whisper():
    try:
        import whisper; return True
    except ImportError:
        return False

def install_whisper():
    import subprocess
    print("[SETUP] Installing openai-whisper...")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "openai-whisper"], capture_output=True, text=True)
    if r.returncode != 0:
        print(f"[ERROR] {r.stderr}"); return False
    print("[OK] Installed."); return True

def load_model(model_name, log=print):
    MODELS_DIR.mkdir(exist_ok=True)
    if not ensure_whisper():
        log("[SETUP] Whisper not installed. Installing...")
        if not install_whisper(): return None
    import whisper
    log(f"[MODEL] Loading '{model_name}' from {MODELS_DIR}")
    log(f"[MODEL] First run will download the model, please wait...")
    return whisper.load_model(model_name, download_root=str(MODELS_DIR))

# ═══════════════════════════════════════════════════════════════
#  Transcription Core
# ═══════════════════════════════════════════════════════════════
def format_ts(sec):
    h = int(sec // 3600); m = int((sec % 3600) // 60)
    s = int(sec % 60); ms = int((sec % 1) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def transcribe_file(model, filepath, output_dir=None, language="auto", task="transcribe", log=print):
    filepath = Path(filepath)
    if output_dir:
        out_path = Path(output_dir) / filepath.with_suffix(".srt").name
    else:
        out_path = filepath.with_suffix(".srt")

    log(f"[TRANSCRIBE] {filepath.name}")
    t0 = time.time()
    opts = {"task": task, "verbose": False}
    if language != "auto": opts["language"] = language
    result = model.transcribe(str(filepath), **opts)
    elapsed = time.time() - t0

    segments = result.get("segments", [])
    with open(out_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            f.write(f"{i}\n{format_ts(seg['start'])} --> {format_ts(seg['end'])}\n{seg['text'].strip()}\n\n")

    lang = result.get("language", "?")
    log(f"[DONE] {out_path.name} | {len(segments)} segments | {lang} | {elapsed:.1f}s")
    return str(out_path)

# ═══════════════════════════════════════════════════════════════
#  Watch Mode
# ═══════════════════════════════════════════════════════════════
def watch_folder(input_dir, output_dir, model_name="auto", language="auto", task="transcribe", interval=5):
    input_dir = Path(input_dir); output_dir = Path(output_dir)
    input_dir.mkdir(parents=True, exist_ok=True); output_dir.mkdir(parents=True, exist_ok=True)

    if model_name == "auto": model_name = recommend_model()
    print(f"\n[WATCH] Input:  {input_dir}")
    print(f"[WATCH] Output: {output_dir}")
    print(f"[WATCH] Model:  {model_name}")
    print(f"[WATCH] Polling every {interval}s — Press Ctrl+C to stop\n")

    model = load_model(model_name)
    if not model: return

    processed = set()
    # Load already-processed files (check existing SRTs in output)
    for srt in output_dir.glob("*.srt"):
        processed.add(srt.stem)

    try:
        while True:
            for ext in SUPPORTED:
                for fp in input_dir.glob(f"*{ext}"):
                    if fp.stem not in processed:
                        try:
                            transcribe_file(model, fp, str(output_dir), language, task)
                            processed.add(fp.stem)
                        except Exception as e:
                            print(f"[ERROR] {fp.name}: {e}")
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\n[WATCH] Stopped.")

# ═══════════════════════════════════════════════════════════════
#  CLI Mode
# ═══════════════════════════════════════════════════════════════
def cli_main(args):
    if args.info:
        print_hw_info(); return

    model_name = args.model
    if model_name == "auto":
        model_name = recommend_model()
        print(f"[AUTO] Recommended model: {model_name}")

    if args.watch:
        if not args.input:
            print("[ERROR] --watch requires --input folder"); return
        out = args.output or str(Path(args.input) / "srt_output")
        watch_folder(args.input, out, model_name, args.language, args.task, args.interval)
        return

    if not args.input:
        print("[ERROR] --input (-i) is required in CLI mode"); return

    inp = Path(args.input)
    if inp.is_file():
        files = [inp]
    elif inp.is_dir():
        files = [f for f in inp.iterdir() if f.suffix.lower() in SUPPORTED]
        if not files:
            print(f"[ERROR] No supported files in {inp}"); return
        print(f"[BATCH] Found {len(files)} files")
    else:
        print(f"[ERROR] Not found: {inp}"); return

    out_dir = args.output
    if out_dir: Path(out_dir).mkdir(parents=True, exist_ok=True)

    model = load_model(model_name)
    if not model: return

    for i, fp in enumerate(files, 1):
        print(f"\n[{i}/{len(files)}] ", end="")
        try:
            transcribe_file(model, fp, out_dir, args.language, args.task)
        except Exception as e:
            print(f"[ERROR] {fp.name}: {e}")

    print(f"\n[COMPLETE] Processed {len(files)} file(s)")

# ═══════════════════════════════════════════════════════════════
#  GUI Mode
# ═══════════════════════════════════════════════════════════════
def gui_main(initial_file=None):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox

    BG="#0d1117"; BG2="#161b22"; BG3="#1c2128"; BD="#30363d"
    TX="#e6edf3"; TXD="#8b949e"; AC="#58a6ff"; GR="#3fb950"; RD="#f85149"; YL="#d29922"; OR="#db6d28"

    class App(tk.Tk):
        def __init__(self):
            super().__init__()
            self.title("Speech to SRT")
            self.geometry("740x700")
            self.configure(bg=BG)
            self.minsize(600, 550)
            self._build_ui()
            if initial_file and os.path.isfile(initial_file):
                self.file_var.set(initial_file)

        def _build_ui(self):
            # Title
            tf = tk.Frame(self, bg=BG); tf.pack(fill="x", padx=24, pady=(18,4))
            tk.Label(tf, text="🎙 Speech to SRT", font=("Segoe UI",18,"bold"), bg=BG, fg=TX).pack(side="left")
            rec = recommend_model()
            tk.Label(tf, text=f"Recommended: {rec}", font=("Segoe UI",9), bg=BG, fg=GR).pack(side="right")

            # ── File card ──
            fc = tk.Frame(self, bg=BG3, highlightbackground=BD, highlightthickness=1)
            fc.pack(fill="x", padx=24, pady=(10,4))
            tk.Label(fc, text="INPUT FILE", font=("Segoe UI",8,"bold"), bg=BG3, fg=TXD).pack(anchor="w", padx=14, pady=(8,2))
            fr = tk.Frame(fc, bg=BG3); fr.pack(fill="x", padx=14, pady=(0,4))
            self.file_var = tk.StringVar()
            tk.Entry(fr, textvariable=self.file_var, font=("Consolas",10), bg=BG2, fg=TX,
                     insertbackground=TX, relief="flat", highlightthickness=1,
                     highlightbackground=BD, highlightcolor=AC).pack(side="left", fill="x", expand=True, ipady=5, padx=(0,8))
            tk.Button(fr, text="Browse", font=("Segoe UI",9,"bold"), bg=AC, fg="#fff",
                      relief="flat", cursor="hand2", padx=14, command=self._browse).pack(side="right")
            self.out_lbl = tk.Label(fc, text="Output: —", font=("Segoe UI",8), bg=BG3, fg=TXD)
            self.out_lbl.pack(anchor="w", padx=14, pady=(0,6))
            self.file_var.trace_add("write", lambda *_: self._upd_out())

            # ── Folder batch card ──
            bc = tk.Frame(self, bg=BG3, highlightbackground=BD, highlightthickness=1)
            bc.pack(fill="x", padx=24, pady=4)
            tk.Label(bc, text="BATCH / WATCH MODE", font=("Segoe UI",8,"bold"), bg=BG3, fg=TXD).pack(anchor="w", padx=14, pady=(8,2))
            br1 = tk.Frame(bc, bg=BG3); br1.pack(fill="x", padx=14, pady=2)
            tk.Label(br1, text="Input Folder", font=("Segoe UI",9), bg=BG3, fg=TX, width=11, anchor="w").pack(side="left")
            self.infolder_var = tk.StringVar()
            tk.Entry(br1, textvariable=self.infolder_var, font=("Consolas",9), bg=BG2, fg=TX,
                     relief="flat", highlightthickness=1, highlightbackground=BD, highlightcolor=AC,
                     insertbackground=TX).pack(side="left", fill="x", expand=True, ipady=4, padx=(4,8))
            tk.Button(br1, text="...", font=("Segoe UI",9), bg=BG2, fg=TX, relief="flat",
                      cursor="hand2", command=lambda: self._browse_dir(self.infolder_var)).pack(side="right")
            br2 = tk.Frame(bc, bg=BG3); br2.pack(fill="x", padx=14, pady=2)
            tk.Label(br2, text="Output Folder", font=("Segoe UI",9), bg=BG3, fg=TX, width=11, anchor="w").pack(side="left")
            self.outfolder_var = tk.StringVar()
            tk.Entry(br2, textvariable=self.outfolder_var, font=("Consolas",9), bg=BG2, fg=TX,
                     relief="flat", highlightthickness=1, highlightbackground=BD, highlightcolor=AC,
                     insertbackground=TX).pack(side="left", fill="x", expand=True, ipady=4, padx=(4,8))
            tk.Button(br2, text="...", font=("Segoe UI",9), bg=BG2, fg=TX, relief="flat",
                      cursor="hand2", command=lambda: self._browse_dir(self.outfolder_var)).pack(side="right")
            bb = tk.Frame(bc, bg=BG3); bb.pack(fill="x", padx=14, pady=(4,8))
            self.batch_btn = tk.Button(bb, text="⚡ Batch Process Folder", font=("Segoe UI",9,"bold"),
                                       bg=YL, fg="#fff", relief="flat", cursor="hand2", padx=12, command=self._start_batch)
            self.batch_btn.pack(side="left", padx=(0,8))
            self.watch_btn = tk.Button(bb, text="👁 Start Watch Mode", font=("Segoe UI",9,"bold"),
                                       bg=OR, fg="#fff", relief="flat", cursor="hand2", padx=12, command=self._toggle_watch)
            self.watch_btn.pack(side="left")
            self.watching = False; self.watch_stop = threading.Event()

            # ── Settings card ──
            sc = tk.Frame(self, bg=BG3, highlightbackground=BD, highlightthickness=1)
            sc.pack(fill="x", padx=24, pady=4)
            tk.Label(sc, text="SETTINGS", font=("Segoe UI",8,"bold"), bg=BG3, fg=TXD).pack(anchor="w", padx=14, pady=(8,2))
            sg = tk.Frame(sc, bg=BG3); sg.pack(fill="x", padx=14, pady=(0,8))
            for col, (lbl, var_name, vals, default) in enumerate([
                ("Model","model_var",["auto"]+MODELS,"auto"),
                ("Language","lang_var",LANGUAGES,"auto"),
                ("Task","task_var",["transcribe","translate"],"transcribe")
            ]):
                tk.Label(sg, text=lbl, font=("Segoe UI",9), bg=BG3, fg=TX).grid(row=0, column=col*2, sticky="w", padx=(0,4))
                setattr(self, var_name, tk.StringVar(value=default))
                ttk.Combobox(sg, textvariable=getattr(self, var_name), values=vals, state="readonly", width=11
                             ).grid(row=0, column=col*2+1, sticky="w", padx=(0,16))

            # ── Single file button ──
            bf = tk.Frame(self, bg=BG); bf.pack(fill="x", padx=24, pady=6)
            self.trans_btn = tk.Button(bf, text="▶  Transcribe Single File", font=("Segoe UI",11,"bold"),
                                       bg=GR, fg="#fff", relief="flat", cursor="hand2", pady=7, command=self._start_single)
            self.trans_btn.pack(fill="x")
            style = ttk.Style(); style.theme_use("default")
            style.configure("g.Horizontal.TProgressbar", troughcolor=BG2, background=GR, bordercolor=BD)
            self.prog = ttk.Progressbar(bf, mode="indeterminate", style="g.Horizontal.TProgressbar")

            # ── HW info ──
            gpu = get_gpu_info()
            hw_text = f"RAM: {get_ram_gb():.0f}GB | GPU: {gpu['name']} | VRAM: {gpu['vram_gb']:.1f}GB | Models: {MODELS_DIR}"
            tk.Label(self, text=hw_text, font=("Consolas",8), bg=BG, fg=TXD).pack(padx=24, anchor="w")

            # ── Log ──
            lc = tk.Frame(self, bg=BG3, highlightbackground=BD, highlightthickness=1)
            lc.pack(fill="both", expand=True, padx=24, pady=(4,16))
            tk.Label(lc, text="LOG", font=("Segoe UI",8,"bold"), bg=BG3, fg=TXD).pack(anchor="w", padx=14, pady=(6,2))
            self.log = tk.Text(lc, font=("Consolas",9), bg=BG2, fg=TX, relief="flat", wrap="word",
                               insertbackground=TX, highlightthickness=0, padx=10, pady=6)
            self.log.pack(fill="both", expand=True, padx=10, pady=(0,8))
            self.log.tag_configure("info", foreground=AC)
            self.log.tag_configure("ok", foreground=GR)
            self.log.tag_configure("err", foreground=RD)
            self.log.tag_configure("warn", foreground=YL)
            self._log(f"Ready. Recommended model: {rec}\n", "info")

        def _log(self, m, t=None): self.log.insert("end", m, t or ()); self.log.see("end")
        def _tlog(self, m, t=None): self.after(0, lambda: self._log(m, t))

        def _browse(self):
            p = filedialog.askopenfilename(filetypes=[("Audio/Video"," ".join(f"*{e}" for e in SUPPORTED)),("All","*.*")])
            if p: self.file_var.set(p)

        def _browse_dir(self, var):
            p = filedialog.askdirectory()
            if p: var.set(p)

        def _upd_out(self):
            fp = self.file_var.get().strip()
            if fp and os.path.isfile(fp): self.out_lbl.config(text=f"Output: {Path(fp).with_suffix('.srt')}")
            else: self.out_lbl.config(text="Output: —")

        def _busy(self, on, btn=None):
            btn = btn or self.trans_btn
            if on:
                btn.config(state="disabled"); self.prog.pack(fill="x", pady=(4,0)); self.prog.start(15)
            else:
                btn.config(state="normal"); self.prog.stop(); self.prog.pack_forget()

        def _get_model_name(self):
            m = self.model_var.get()
            return recommend_model() if m == "auto" else m

        def _start_single(self):
            fp = self.file_var.get().strip()
            if not fp: messagebox.showwarning("No File","Select a file first."); return
            if not os.path.isfile(fp): messagebox.showerror("Not Found", fp); return
            self._busy(True)
            self.log.delete("1.0","end")
            threading.Thread(target=self._do_single, args=(fp,), daemon=True).start()

        def _do_single(self, fp):
            try:
                mn = self._get_model_name()
                self._tlog(f"[MODEL] {mn}\n","info")
                model = load_model(mn, log=lambda m: self._tlog(m+"\n","info"))
                if not model: self._tlog("[ERROR] Model load failed\n","err"); return
                out = transcribe_file(model, fp, language=self.lang_var.get(),
                                      task=self.task_var.get(), log=lambda m: self._tlog(m+"\n","ok"))
                self._tlog(f"\n✅ Saved: {out}\n","ok")
            except Exception as e:
                self._tlog(f"[ERROR] {e}\n","err")
            finally:
                self.after(0, lambda: self._busy(False))

        def _start_batch(self):
            ind = self.infolder_var.get().strip()
            if not ind or not os.path.isdir(ind):
                messagebox.showwarning("Input Folder","Select a valid input folder."); return
            outd = self.outfolder_var.get().strip() or str(Path(ind)/"srt_output")
            Path(outd).mkdir(parents=True, exist_ok=True)
            files = [f for f in Path(ind).iterdir() if f.suffix.lower() in SUPPORTED]
            if not files: messagebox.showinfo("Empty","No supported files found."); return
            self._busy(True, self.batch_btn)
            self.log.delete("1.0","end")
            threading.Thread(target=self._do_batch, args=(files, outd), daemon=True).start()

        def _do_batch(self, files, outd):
            try:
                mn = self._get_model_name()
                self._tlog(f"[BATCH] {len(files)} files | Model: {mn}\n","info")
                model = load_model(mn, log=lambda m: self._tlog(m+"\n","info"))
                if not model: return
                for i, fp in enumerate(files, 1):
                    self._tlog(f"\n[{i}/{len(files)}] ","info")
                    try:
                        transcribe_file(model, fp, outd, self.lang_var.get(), self.task_var.get(),
                                        log=lambda m: self._tlog(m+"\n","ok"))
                    except Exception as e:
                        self._tlog(f"[ERROR] {fp.name}: {e}\n","err")
                self._tlog(f"\n✅ Batch complete! Output: {outd}\n","ok")
            finally:
                self.after(0, lambda: self._busy(False, self.batch_btn))

        def _toggle_watch(self):
            if self.watching:
                self.watch_stop.set(); self.watching = False
                self.watch_btn.config(text="👁 Start Watch Mode", bg=OR)
                self._log("[WATCH] Stopped.\n","warn"); return
            ind = self.infolder_var.get().strip()
            if not ind or not os.path.isdir(ind):
                messagebox.showwarning("Input","Select input folder."); return
            outd = self.outfolder_var.get().strip() or str(Path(ind)/"srt_output")
            Path(outd).mkdir(parents=True, exist_ok=True)
            self.watching = True; self.watch_stop.clear()
            self.watch_btn.config(text="⏹ Stop Watching", bg=RD)
            self.log.delete("1.0","end")
            threading.Thread(target=self._do_watch, args=(ind, outd), daemon=True).start()

        def _do_watch(self, ind, outd):
            try:
                mn = self._get_model_name()
                self._tlog(f"[WATCH] Monitoring: {ind}\n","info")
                self._tlog(f"[WATCH] Output: {outd}\n","info")
                model = load_model(mn, log=lambda m: self._tlog(m+"\n","info"))
                if not model: return
                done = {p.stem for p in Path(outd).glob("*.srt")}
                while not self.watch_stop.is_set():
                    for fp in Path(ind).iterdir():
                        if fp.suffix.lower() in SUPPORTED and fp.stem not in done:
                            self._tlog(f"[NEW] ","warn")
                            try:
                                transcribe_file(model, fp, outd, self.lang_var.get(), self.task_var.get(),
                                                log=lambda m: self._tlog(m+"\n","ok"))
                                done.add(fp.stem)
                            except Exception as e:
                                self._tlog(f"[ERROR] {fp.name}: {e}\n","err")
                    self.watch_stop.wait(5)
            finally:
                self.after(0, lambda: (
                    setattr(self, 'watching', False),
                    self.watch_btn.config(text="👁 Start Watch Mode", bg=OR)
                ))

    App().mainloop()

# ═══════════════════════════════════════════════════════════════
#  Main Entry
# ═══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Speech to SRT Transcription Tool")
    parser.add_argument("file", nargs="?", help="Audio/video file (GUI mode if omitted)")
    parser.add_argument("--cli", action="store_true", help="Run in CLI mode (no GUI)")
    parser.add_argument("--info", action="store_true", help="Show hardware info and recommended model")
    parser.add_argument("-i", "--input", help="Input file or folder")
    parser.add_argument("-o", "--output", help="Output folder for SRT files")
    parser.add_argument("-m", "--model", default="auto", choices=["auto"]+MODELS, help="Whisper model (default: auto)")
    parser.add_argument("-l", "--language", default="auto", help="Language code or 'auto'")
    parser.add_argument("-t", "--task", default="transcribe", choices=["transcribe","translate"])
    parser.add_argument("--watch", action="store_true", help="Watch input folder for new files")
    parser.add_argument("--interval", type=int, default=5, help="Watch polling interval in seconds")
    args = parser.parse_args()

    if args.info:
        print_hw_info()
    elif args.cli or args.input or args.watch:
        if not args.input and args.file:
            args.input = args.file
        cli_main(args)
    else:
        gui_main(args.file or args.input)
