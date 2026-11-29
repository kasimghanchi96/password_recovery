#!/usr/bin/env python3
"""
Password Recovery Tool for ZIP and PDF files
Supports dictionary attacks, brute-force, and hybrid wordlist generation
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import zipfile
import itertools
import string
import queue
import time
import os
import sys

try:
    from pypdf import PdfReader
    PDF_SUPPORT = True
except ImportError:
    try:
        import PyPDF2
        PDF_SUPPORT = True
        PYPDF2_MODE = True
    except ImportError:
        PDF_SUPPORT = False

PYPDF2_MODE = False


# ─────────────────────────── Core cracking logic ────────────────────────────

def try_zip_password(zip_path, password):
    try:
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(pwd=password.encode())
            return True
    except Exception:
        return False


def try_pdf_password(pdf_path, password):
    try:
        if PYPDF2_MODE:
            import PyPDF2
            with open(pdf_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                if reader.is_encrypted:
                    return reader.decrypt(password) != 0
                return True
        else:
            reader = PdfReader(pdf_path)
            if reader.is_encrypted:
                return reader.decrypt(password)
            return True
    except Exception:
        return False


def generate_wordlist(config):
    """Yield passwords based on the wordlist configuration dict."""
    mode = config["mode"]

    if mode == "dictionary":
        path = config.get("dict_path", "")
        if path and os.path.isfile(path):
            with open(path, "r", errors="ignore") as f:
                for line in f:
                    word = line.rstrip("\n")
                    if config.get("case_variants"):
                        yield word
                        yield word.lower()
                        yield word.upper()
                        yield word.capitalize()
                    else:
                        yield word
                    if config.get("leet"):
                        yield word.replace("a", "@").replace("e", "3").replace(
                            "i", "1").replace("o", "0").replace("s", "$")
                    if config.get("append_digits"):
                        for d in ["1", "123", "1234", "12345", "2024", "2023", "0", "99"]:
                            yield word + d
                    if config.get("append_special"):
                        for s in ["!", "@", "#", ".", "_", "-"]:
                            yield word + s

    elif mode == "brute":
        charset = ""
        if config.get("use_lower"):   charset += string.ascii_lowercase
        if config.get("use_upper"):   charset += string.ascii_uppercase
        if config.get("use_digits"):  charset += string.digits
        if config.get("use_special"): charset += string.punctuation
        if config.get("custom_chars"):
            for c in config["custom_chars"]:
                if c not in charset:
                    charset += c
        if not charset:
            charset = string.ascii_lowercase
        min_len = config.get("min_len", 1)
        max_len = config.get("max_len", 4)
        for length in range(min_len, max_len + 1):
            for combo in itertools.product(charset, repeat=length):
                yield "".join(combo)

    elif mode == "hybrid":
        # Dictionary words + brute suffix/prefix
        dict_path = config.get("dict_path", "")
        words = []
        if dict_path and os.path.isfile(dict_path):
            with open(dict_path, "r", errors="ignore") as f:
                words = [l.rstrip("\n") for l in f]
        charset = ""
        if config.get("use_lower"):   charset += string.ascii_lowercase
        if config.get("use_upper"):   charset += string.ascii_uppercase
        if config.get("use_digits"):  charset += string.digits
        if config.get("use_special"): charset += string.punctuation
        if not charset:
            charset = string.digits
        suffix_len = config.get("suffix_len", 2)
        for word in words:
            yield word
            for combo in itertools.product(charset, repeat=suffix_len):
                yield word + "".join(combo)

    elif mode == "mask":
        # e.g. "?l?l?d?d" → lower lower digit digit
        mask = config.get("mask_pattern", "?l?l?d?d")
        char_map = {
            "?l": string.ascii_lowercase,
            "?u": string.ascii_uppercase,
            "?d": string.digits,
            "?s": string.punctuation,
            "?a": string.ascii_letters + string.digits + string.punctuation,
        }
        # Parse mask into list of charsets
        segments = []
        i = 0
        while i < len(mask):
            if mask[i] == "?" and i + 1 < len(mask):
                token = mask[i:i+2]
                segments.append(char_map.get(token, [token[1]]))
                i += 2
            else:
                segments.append([mask[i]])
                i += 1
        for combo in itertools.product(*segments):
            yield "".join(combo)

    elif mode == "common":
        common = [
            "password", "123456", "12345678", "password1", "qwerty", "abc123",
            "letmein", "monkey", "1234567", "dragon", "111111", "baseball",
            "iloveyou", "master", "sunshine", "ashley", "bailey", "passw0rd",
            "shadow", "123123", "654321", "superman", "qazwsx", "michael",
            "football", "admin", "welcome", "login", "pass", "test", "guest",
            "1234", "12345", "0000", "1111", "9999", "000000", "Password",
            "Password1", "Password123", "admin123", "root", "toor", "pass123",
        ]
        for pw in common:
            yield pw


# ────────────────────────────── GUI Application ──────────────────────────────

class PasswordRecoveryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🔓 Password Recovery Tool")
        self.geometry("780x720")
        self.resizable(True, True)
        self.configure(bg="#1e1e2e")

        self._stop_event = threading.Event()
        self._result_queue = queue.Queue()
        self._worker = None
        self._start_time = None
        self._attempt_count = 0

        self._build_styles()
        self._build_ui()
        self.after(200, self._poll_queue)

    # ── Styles ────────────────────────────────────────────────────────────────
    def _build_styles(self):
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        bg, fg, accent = "#1e1e2e", "#cdd6f4", "#89b4fa"
        self.style.configure("TFrame",        background=bg)
        self.style.configure("TLabel",        background=bg, foreground=fg, font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", background=bg, foreground=accent, font=("Segoe UI", 13, "bold"))
        self.style.configure("TLabelframe",   background=bg, foreground=accent, font=("Segoe UI", 10, "bold"))
        self.style.configure("TLabelframe.Label", background=bg, foreground=accent)
        self.style.configure("TCheckbutton",  background=bg, foreground=fg)
        self.style.configure("TRadiobutton",  background=bg, foreground=fg)
        self.style.configure("TEntry",        fieldbackground="#313244", foreground=fg, insertcolor=fg)
        self.style.configure("TCombobox",     fieldbackground="#313244", foreground=fg)
        self.style.configure("TNotebook",     background=bg, tabmargins=[2, 5, 2, 0])
        self.style.configure("TNotebook.Tab", background="#313244", foreground=fg, padding=[10, 4])
        self.style.map("TNotebook.Tab",       background=[("selected", "#45475a")])
        self.style.configure("Run.TButton",   background="#a6e3a1", foreground="#1e1e2e",
                               font=("Segoe UI", 11, "bold"), padding=6)
        self.style.configure("Stop.TButton",  background="#f38ba8", foreground="#1e1e2e",
                               font=("Segoe UI", 11, "bold"), padding=6)
        self.style.configure("TProgressbar",  troughcolor="#313244", background="#89b4fa")

    # ── Main UI ───────────────────────────────────────────────────────────────
    def _build_ui(self):
        pad = {"padx": 12, "pady": 6}

        # Title
        ttk.Label(self, text="🔓 Password Recovery Tool", style="Header.TLabel").pack(**pad)

        # ── Target file ──
        file_frame = ttk.LabelFrame(self, text=" Target File ")
        file_frame.pack(fill="x", **pad)

        self.file_type = tk.StringVar(value="zip")
        for txt, val in [("ZIP Archive", "zip"), ("PDF Document", "pdf")]:
            ttk.Radiobutton(file_frame, text=txt, variable=self.file_type, value=val,
                            command=self._on_type_change).pack(side="left", padx=10, pady=4)

        path_row = ttk.Frame(file_frame)
        path_row.pack(fill="x", padx=8, pady=4)
        self.file_path = tk.StringVar()
        ttk.Entry(path_row, textvariable=self.file_path, width=60).pack(side="left", expand=True, fill="x")
        ttk.Button(path_row, text="Browse…", command=self._browse_file).pack(side="left", padx=(6, 0))

        self.file_status = ttk.Label(file_frame, text="")
        self.file_status.pack(anchor="w", padx=8, pady=(0, 4))

        # ── Wordlist tabs ──
        wl_outer = ttk.LabelFrame(self, text=" Wordlist / Attack Configuration ")
        wl_outer.pack(fill="both", expand=True, **pad)

        self.nb = ttk.Notebook(wl_outer)
        self.nb.pack(fill="both", expand=True, padx=6, pady=6)

        self._tab_common()
        self._tab_dictionary()
        self._tab_brute()
        self._tab_hybrid()
        self._tab_mask()

        # ── Options ──
        opt_frame = ttk.LabelFrame(self, text=" Options ")
        opt_frame.pack(fill="x", **pad)
        self.threads_var = tk.IntVar(value=4)
        ttk.Label(opt_frame, text="Threads:").pack(side="left", padx=(8, 2))
        ttk.Spinbox(opt_frame, from_=1, to=16, textvariable=self.threads_var,
                    width=4, state="readonly").pack(side="left")
        self.timeout_var = tk.IntVar(value=0)
        ttk.Label(opt_frame, text="  Timeout (s, 0=∞):").pack(side="left", padx=(12, 2))
        ttk.Entry(opt_frame, textvariable=self.timeout_var, width=6).pack(side="left")

        # ── Run controls ──
        ctrl = ttk.Frame(self)
        ctrl.pack(**pad)
        self.run_btn  = ttk.Button(ctrl, text="▶  Start Attack", style="Run.TButton", command=self._start)
        self.stop_btn = ttk.Button(ctrl, text="■  Stop",        style="Stop.TButton", command=self._stop, state="disabled")
        self.run_btn.pack(side="left", padx=6)
        self.stop_btn.pack(side="left", padx=6)

        # ── Progress ──
        prog_frame = ttk.Frame(self)
        prog_frame.pack(fill="x", padx=12)
        self.progress = ttk.Progressbar(prog_frame, mode="indeterminate")
        self.progress.pack(fill="x")
        self.status_var = tk.StringVar(value="Ready.")
        ttk.Label(prog_frame, textvariable=self.status_var, font=("Segoe UI", 9)).pack(anchor="w")

        # ── Log ──
        log_frame = ttk.LabelFrame(self, text=" Log ")
        log_frame.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        self.log = scrolledtext.ScrolledText(log_frame, height=8, bg="#181825",
                                              fg="#cdd6f4", font=("Consolas", 9),
                                              insertbackground="#cdd6f4", state="disabled")
        self.log.pack(fill="both", expand=True, padx=4, pady=4)
        self.log.tag_config("success", foreground="#a6e3a1")
        self.log.tag_config("fail",    foreground="#f38ba8")
        self.log.tag_config("info",    foreground="#89dceb")

    # ── Tab builders ──────────────────────────────────────────────────────────
    def _tab_common(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text="Common Passwords")
        ttk.Label(f, text="Try a built-in list of the most common passwords (~40 entries).\n"
                           "Fast first-pass check — takes under a second.",
                  wraplength=500, justify="left").pack(padx=12, pady=16)

    def _tab_dictionary(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text="Dictionary")

        row = ttk.Frame(f)
        row.pack(fill="x", padx=12, pady=8)
        ttk.Label(row, text="Wordlist file:").pack(side="left")
        self.dict_path = tk.StringVar()
        ttk.Entry(row, textvariable=self.dict_path, width=46).pack(side="left", padx=4)
        ttk.Button(row, text="Browse…", command=self._browse_dict).pack(side="left")

        ttk.Label(f, text="Mutations to apply to each word:", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12)
        self.dict_case    = tk.BooleanVar(value=True)
        self.dict_leet    = tk.BooleanVar()
        self.dict_digits  = tk.BooleanVar(value=True)
        self.dict_special = tk.BooleanVar()
        for text, var in [
            ("Case variants (lower / UPPER / Capitalize)", self.dict_case),
            ("Leet substitutions  (a→@ e→3 i→1 o→0 s→$)", self.dict_leet),
            ("Append common digits  (1, 123, 1234, 2024…)", self.dict_digits),
            ("Append special chars  (! @ # . _ -)", self.dict_special),
        ]:
            ttk.Checkbutton(f, text=text, variable=var).pack(anchor="w", padx=24, pady=1)

    def _tab_brute(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text="Brute Force")

        self.bf_lower   = tk.BooleanVar(value=True)
        self.bf_upper   = tk.BooleanVar()
        self.bf_digits  = tk.BooleanVar(value=True)
        self.bf_special = tk.BooleanVar()
        ttk.Label(f, text="Character sets:", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(8, 2))
        for txt, var in [
            ("Lowercase  a-z",    self.bf_lower),
            ("Uppercase  A-Z",    self.bf_upper),
            ("Digits      0-9",   self.bf_digits),
            ("Special    !@#…",   self.bf_special),
        ]:
            ttk.Checkbutton(f, text=txt, variable=var).pack(anchor="w", padx=24, pady=1)

        custom_row = ttk.Frame(f)
        custom_row.pack(fill="x", padx=12, pady=4)
        ttk.Label(custom_row, text="Extra chars:").pack(side="left")
        self.bf_custom = tk.StringVar()
        ttk.Entry(custom_row, textvariable=self.bf_custom, width=20).pack(side="left", padx=4)

        len_row = ttk.Frame(f)
        len_row.pack(fill="x", padx=12, pady=4)
        ttk.Label(len_row, text="Length range:").pack(side="left")
        self.bf_min = tk.IntVar(value=1)
        self.bf_max = tk.IntVar(value=4)
        ttk.Spinbox(len_row, from_=1, to=12, textvariable=self.bf_min, width=4, state="readonly").pack(side="left", padx=4)
        ttk.Label(len_row, text="to").pack(side="left")
        ttk.Spinbox(len_row, from_=1, to=12, textvariable=self.bf_max, width=4, state="readonly").pack(side="left", padx=4)

        ttk.Label(f, text="⚠  Brute force grows exponentially — keep max length ≤ 6 for speed.",
                  foreground="#fab387", background="#1e1e2e").pack(anchor="w", padx=12, pady=4)

    def _tab_hybrid(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text="Hybrid")
        ttk.Label(f, text="Dictionary word  +  brute-force suffix", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=8)

        row = ttk.Frame(f)
        row.pack(fill="x", padx=12)
        ttk.Label(row, text="Wordlist file:").pack(side="left")
        self.hyb_dict = tk.StringVar()
        ttk.Entry(row, textvariable=self.hyb_dict, width=44).pack(side="left", padx=4)
        ttk.Button(row, text="Browse…", command=self._browse_hyb).pack(side="left")

        self.hyb_lower   = tk.BooleanVar()
        self.hyb_upper   = tk.BooleanVar()
        self.hyb_digits  = tk.BooleanVar(value=True)
        self.hyb_special = tk.BooleanVar()
        ttk.Label(f, text="Suffix charset:").pack(anchor="w", padx=12, pady=(8, 2))
        for txt, var in [
            ("Lowercase", self.hyb_lower), ("Uppercase", self.hyb_upper),
            ("Digits",    self.hyb_digits), ("Special",  self.hyb_special),
        ]:
            ttk.Checkbutton(f, text=txt, variable=var).pack(anchor="w", padx=24, pady=1)

        suf_row = ttk.Frame(f)
        suf_row.pack(fill="x", padx=12, pady=4)
        ttk.Label(suf_row, text="Suffix length:").pack(side="left")
        self.hyb_suf_len = tk.IntVar(value=2)
        ttk.Spinbox(suf_row, from_=1, to=5, textvariable=self.hyb_suf_len, width=4, state="readonly").pack(side="left", padx=4)

    def _tab_mask(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text="Mask Attack")
        ttk.Label(f, text="Define a pattern using placeholders:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=8)
        legend = "  ?l = lowercase   ?u = uppercase   ?d = digit   ?s = special   ?a = all"
        ttk.Label(f, text=legend, foreground="#89dceb", background="#1e1e2e",
                  font=("Consolas", 9)).pack(anchor="w", padx=12)

        row = ttk.Frame(f)
        row.pack(fill="x", padx=12, pady=8)
        ttk.Label(row, text="Mask:").pack(side="left")
        self.mask_var = tk.StringVar(value="?l?l?l?d?d")
        ttk.Entry(row, textvariable=self.mask_var, width=30, font=("Consolas", 11)).pack(side="left", padx=6)

        # Quick presets
        presets = ttk.LabelFrame(f, text=" Quick Presets ")
        presets.pack(fill="x", padx=12, pady=4)
        preset_list = [
            ("3 lower + 2 digits",   "?l?l?l?d?d"),
            ("6 lowercase",          "?l?l?l?l?l?l"),
            ("4 digits (PIN)",       "?d?d?d?d"),
            ("Word + 4 digits",      "?l?l?l?l?l?d?d?d?d"),
            ("Mixed 8-char",         "?a?a?a?a?a?a?a?a"),
        ]
        for label, pat in preset_list:
            ttk.Button(presets, text=label,
                       command=lambda p=pat: self.mask_var.set(p)).pack(side="left", padx=4, pady=4)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _browse_file(self):
        ft = self.file_type.get()
        filetypes = [("ZIP files", "*.zip")] if ft == "zip" else [("PDF files", "*.pdf")]
        path = filedialog.askopenfilename(filetypes=filetypes)
        if path:
            self.file_path.set(path)
            self._check_file(path)

    def _browse_dict(self):
        path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt *.lst *.dic"), ("All", "*.*")])
        if path:
            self.dict_path.set(path)

    def _browse_hyb(self):
        path = filedialog.askopenfilename(filetypes=[("Text files", "*.txt *.lst *.dic"), ("All", "*.*")])
        if path:
            self.hyb_dict.set(path)

    def _on_type_change(self):
        path = self.file_path.get()
        if path:
            self._check_file(path)

    def _check_file(self, path):
        ft = self.file_type.get()
        if not os.path.isfile(path):
            self.file_status.config(text="⚠ File not found", foreground="#f38ba8")
            return
        try:
            if ft == "zip":
                with zipfile.ZipFile(path) as z:
                    encrypted = any(info.flag_bits & 0x1 for info in z.infolist())
                self.file_status.config(
                    text=f"✔ Valid ZIP  {'(encrypted)' if encrypted else '(NOT encrypted — no password needed)'}",
                    foreground="#a6e3a1" if encrypted else "#fab387")
            else:
                if not PDF_SUPPORT:
                    self.file_status.config(text="⚠ pypdf not installed — PDF support unavailable", foreground="#f38ba8")
                    return
                reader = PdfReader(path) if not PYPDF2_MODE else None
                if PYPDF2_MODE:
                    import PyPDF2
                    with open(path, "rb") as fh:
                        reader = PyPDF2.PdfReader(fh)
                        enc = reader.is_encrypted
                else:
                    enc = reader.is_encrypted
                self.file_status.config(
                    text=f"✔ Valid PDF  {'(encrypted)' if enc else '(NOT encrypted)'}",
                    foreground="#a6e3a1" if enc else "#fab387")
        except Exception as e:
            self.file_status.config(text=f"⚠ Error: {e}", foreground="#f38ba8")

    def _log(self, msg, tag=""):
        self.log.config(state="normal")
        self.log.insert("end", msg + "\n", tag)
        self.log.see("end")
        self.log.config(state="disabled")

    def _get_config(self):
        tab_names = ["common", "dictionary", "brute", "hybrid", "mask"]
        mode = tab_names[self.nb.index("current")]
        cfg = {"mode": mode}
        if mode == "dictionary":
            cfg.update(dict_path=self.dict_path.get(),
                       case_variants=self.dict_case.get(),
                       leet=self.dict_leet.get(),
                       append_digits=self.dict_digits.get(),
                       append_special=self.dict_special.get())
        elif mode == "brute":
            cfg.update(use_lower=self.bf_lower.get(), use_upper=self.bf_upper.get(),
                       use_digits=self.bf_digits.get(), use_special=self.bf_special.get(),
                       custom_chars=self.bf_custom.get(),
                       min_len=self.bf_min.get(), max_len=self.bf_max.get())
        elif mode == "hybrid":
            cfg.update(dict_path=self.hyb_dict.get(),
                       use_lower=self.hyb_lower.get(), use_upper=self.hyb_upper.get(),
                       use_digits=self.hyb_digits.get(), use_special=self.hyb_special.get(),
                       suffix_len=self.hyb_suf_len.get())
        elif mode == "mask":
            cfg["mask_pattern"] = self.mask_var.get()
        return cfg

    # ── Run / Stop ────────────────────────────────────────────────────────────
    def _start(self):
        path = self.file_path.get().strip()
        if not path or not os.path.isfile(path):
            messagebox.showerror("Error", "Please select a valid target file.")
            return
        ft = self.file_type.get()
        if ft == "pdf" and not PDF_SUPPORT:
            messagebox.showerror("Error", "pypdf is not installed.\nRun: pip install pypdf")
            return

        self._stop_event.clear()
        self.run_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.progress.start(10)
        self._start_time = time.time()
        self._attempt_count = 0

        config = self._get_config()
        self._log(f"\n{'─'*55}", "info")
        self._log(f"[{time.strftime('%H:%M:%S')}] Starting {ft.upper()} attack  mode={config['mode']}", "info")
        self._log(f"Target: {path}", "info")

        timeout = self.timeout_var.get()

        self._worker = threading.Thread(
            target=self._crack_worker,
            args=(path, ft, config, timeout),
            daemon=True)
        self._worker.start()

    def _stop(self):
        self._stop_event.set()
        self._log("⏹ Stop requested…", "info")

    def _crack_worker(self, path, ft, config, timeout):
        try_fn = try_zip_password if ft == "zip" else try_pdf_password
        t0 = time.time()
        found = None
        count = 0
        for password in generate_wordlist(config):
            if self._stop_event.is_set():
                self._result_queue.put(("stopped", count, None))
                return
            if timeout and (time.time() - t0) > timeout:
                self._result_queue.put(("timeout", count, None))
                return
            count += 1
            if count % 500 == 0:
                self._result_queue.put(("progress", count, password))
            if try_fn(path, password):
                found = password
                self._result_queue.put(("found", count, password))
                return
        self._result_queue.put(("exhausted", count, None))

    def _poll_queue(self):
        try:
            while True:
                event, count, data = self._result_queue.get_nowait()
                elapsed = time.time() - self._start_time if self._start_time else 0
                rate = count / elapsed if elapsed > 0 else 0

                if event == "progress":
                    self.status_var.set(f"Tried {count:,} passwords  ({rate:.0f}/s)  — last: {data}")

                elif event == "found":
                    self.progress.stop()
                    self.run_btn.config(state="normal")
                    self.stop_btn.config(state="disabled")
                    self._log(f"\n✅  PASSWORD FOUND: «{data}»", "success")
                    self._log(f"   Attempts: {count:,}  |  Time: {elapsed:.1f}s  |  Rate: {rate:.0f}/s", "success")
                    self.status_var.set(f"✅ Password found: {data}")
                    messagebox.showinfo("Success!", f"Password found:\n\n{data}")

                elif event == "exhausted":
                    self.progress.stop()
                    self.run_btn.config(state="normal")
                    self.stop_btn.config(state="disabled")
                    self._log(f"❌  Wordlist exhausted — password not found.", "fail")
                    self._log(f"   Attempts: {count:,}  |  Time: {elapsed:.1f}s", "fail")
                    self.status_var.set("❌ Not found — try a different wordlist or mode.")

                elif event == "stopped":
                    self.progress.stop()
                    self.run_btn.config(state="normal")
                    self.stop_btn.config(state="disabled")
                    self._log(f"⏹  Stopped after {count:,} attempts  ({elapsed:.1f}s).", "info")
                    self.status_var.set("Stopped.")

                elif event == "timeout":
                    self.progress.stop()
                    self.run_btn.config(state="normal")
                    self.stop_btn.config(state="disabled")
                    self._log(f"⏱  Timeout after {count:,} attempts.", "info")
                    self.status_var.set("Timed out.")

        except queue.Empty:
            pass
        self.after(150, self._poll_queue)


if __name__ == "__main__":
    app = PasswordRecoveryApp()
    app.mainloop()
