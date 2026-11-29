# 🔓 CIPHER BREACH

```
 ██████╗██╗██████╗ ██╗  ██╗███████╗██████╗     ██████╗ ██████╗ ███████╗ █████╗  ██████╗██╗  ██╗
██╔════╝██║██╔══██╗██║  ██║██╔════╝██╔══██╗    ██╔══██╗██╔══██╗██╔════╝██╔══██╗██╔════╝██║  ██║
██║     ██║██████╔╝███████║█████╗  ██████╔╝    ██████╔╝██████╔╝█████╗  ███████║██║     ███████║
██║     ██║██╔═══╝ ██╔══██║██╔══╝  ██╔══██╗    ██╔══██╗██╔══██╗██╔══╝  ██╔══██║██║     ██╔══██║
╚██████╗██║██║     ██║  ██║███████╗██║  ██║    ██████╔╝██║  ██║███████╗██║  ██║╚██████╗██║  ██║
 ╚═════╝╚═╝╚═╝     ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝    ╚═════╝ ╚═╝  ╚═╝╚══════╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝
```

<div align="center">

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python&logoColor=white&color=0d1117&labelColor=89b4fa)
![Dependencies](https://img.shields.io/badge/Dependencies-ZERO-brightgreen?style=for-the-badge&color=0d1117&labelColor=a6e3a1)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-purple?style=for-the-badge&color=0d1117&labelColor=cba6f7)
![License](https://img.shields.io/badge/License-MIT-red?style=for-the-badge&color=0d1117&labelColor=f38ba8)
![Status](https://img.shields.io/badge/Status-OPERATIONAL-green?style=for-the-badge&color=0d1117&labelColor=a6e3a1)

*A next-generation password recovery system built entirely on Python's standard library.*
*No installations. No permissions. No compromises.*

[Features](#-attack-vectors) · [Usage](#-deployment) · [Attack Modes](#-attack-matrix) · [Architecture](#-system-architecture)

</div>

---

## ◈ TRANSMISSION INTERCEPT

> *"In the year 2187, all classified archives are encrypted. CIPHER BREACH is the standard-issue decryption suite carried by every recon operative — compact enough to fit in a neural implant, powerful enough to crack a colony's security grid."*

CIPHER BREACH is a **GUI-based password recovery tool** for `ZIP` and `PDF` files, engineered for environments where installing packages is impossible — corporate lockdowns, air-gapped systems, restricted terminals. It runs on **pure Python stdlib** with zero external dependencies.

---

## ⚡ QUICK BOOT

```bash
# No pip. No venv. No setup.py. Just:
python password_recovery.py
```

That's it. The GUI launches immediately.

---

## ◈ ATTACK VECTORS

| Module | Code | Description |
|--------|------|-------------|
| 🗝️ Common Sweep | `SWEEP-01` | 45 high-probability passwords. Completes in <1s. Always run first. |
| 📖 Dictionary | `DICT-02` | Load any wordlist. Apply mutation layers on every word. |
| 💥 Brute Force | `BRUTE-03` | Full keyspace enumeration across configurable character sets. |
| 🧬 Hybrid | `HYB-04` | Dictionary base + brute-force suffix — the best of both. |
| 🎭 Mask Attack | `MASK-05` | Pattern-based cracking. `?l?l?l?d?d` = 3 letters + 2 digits. |

---

## ◈ ATTACK MATRIX

### MODULE 01 — COMMON SWEEP
Fires 45 statistically-dominant passwords in under a second. The first module any operative should engage.

### MODULE 02 — DICTIONARY ATTACK
```
INPUT:  wordlist.txt  (rockyou, hashcat, custom — any .txt)
MUTATIONS (stackable):
  ├── Case Variants     →  password / PASSWORD / Password
  ├── Leet Substitution →  p@$$w0rd / l33t5p34k
  ├── Digit Append      →  password1 / password2024
  └── Special Append    →  password! / password#
```

### MODULE 03 — BRUTE FORCE
```
CHARSETS (combinable):
  ├── [a-z]  26 chars
  ├── [A-Z]  26 chars
  ├── [0-9]  10 chars
  ├── [!@#]  32 chars
  └── [???]  custom injection

LENGTH: 1 → 10 chars  (⚠ exponential growth above 6)
```

### MODULE 04 — HYBRID
Takes your dictionary. Appends a full brute-force suffix to every word.
Catches `password123`, `admin2024`, `letmein!!`.

### MODULE 05 — MASK ATTACK
```
PLACEHOLDERS:
  ?l  →  abcdefghijklmnopqrstuvwxyz
  ?u  →  ABCDEFGHIJKLMNOPQRSTUVWXYZ
  ?d  →  0123456789
  ?s  →  !"#$%&'()*+,-./:;<=>?@[\]^_`{|}~
  ?a  →  all of the above

EXAMPLES:
  ?u?l?l?l?d?d?d   →  Admin007
  ?d?d?d?d          →  0000–9999  (PIN sweep)
  ?l?l?l?l?l?l      →  all 6-letter lowercase words

QUICK PRESETS (built into GUI):
  3 lower + 2 dig   │  4-digit PIN   │  6 lowercase
  Upper + 5 lower   │  8 mixed chars
```

---

## ◈ SYSTEM ARCHITECTURE

```
┌─────────────────────────────────────────────────────────┐
│                    CIPHER BREACH v1.0                   │
├─────────────────────────────────────────────────────────┤
│                                                         │
│   ┌──────────────┐        ┌──────────────────────────┐  │
│   │  GUI LAYER   │        │    WORDLIST ENGINE       │  │
│   │  (tkinter)   │◄──────►│  generate_wordlist()     │  │
│   │              │        │  Lazy generator — no RAM │  │
│   └──────┬───────┘        │  blowout on huge lists   │  │
│          │                └──────────────────────────┘  │
│          │                                              │
│   ┌──────▼───────┐        ┌──────────────────────────┐  │
│   │   THREAD     │        │    CRYPTO CORE           │  │
│   │   WORKER     │───────►│  ZIP: zipfile (stdlib)   │  │
│   │  (daemon)    │        │  PDF: RC4 + MD5 (stdlib) │  │
│   └──────┬───────┘        └──────────────────────────┘  │
│          │                                              │
│   ┌──────▼──────────────────────────────────────────┐  │
│   │  RESULT QUEUE  →  GUI POLL (150ms tick)          │  │
│   └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### PDF Decryption Engine (Zero-Dependency)

Implements the **PDF Reference 1.4–1.6** encryption specification natively:

```
1. Parse /Encrypt object from raw binary
2. Extract /O (owner hash), /U (user hash), /P (permissions), /ID
3. Derive encryption key:
   key = MD5( pad(password) + O + P + file_id )  × 50 rounds (rev≥3)
4. Verify against /U hash using RC4 stream cipher
5. Match → password confirmed
```

Supports: **PDF Rev 2** (40-bit RC4) · **PDF Rev 3–4** (128-bit RC4)

---

## ◈ DEPLOYMENT

### Requirements
```
Python 3.8+     ← that's literally it
```

### Launch
```bash
# Windows
python password_recovery.py

# Linux / macOS
python3 password_recovery.py
```

### Recommended Wordlists
| List | Size | Use Case |
|------|------|----------|
| [rockyou.txt](https://github.com/brannondorsey/naive-hashcat/releases/tag/data) | 133MB / 14M words | General purpose — start here |
| [SecLists](https://github.com/danielmiessler/SecLists/tree/master/Passwords) | Various | Curated by use case |
| Custom `.txt` | Any | Target-specific guesses |

---

## ◈ OPERATIVE FIELD NOTES

```
[INTEL-01]  Always run Common Sweep first. 30% of targets fall here.
[INTEL-02]  Dictionary + Digit Append catches ~60% of corporate passwords.
[INTEL-03]  Mask attack is optimal when you know the password pattern.
[INTEL-04]  Hybrid mode is the most powerful for truly unknown passwords.
[INTEL-05]  Brute force above length 6 requires significant time investment.
[INTEL-06]  Use Timeout to cap long operations and pivot to another mode.
```

---

## ◈ KNOWN LIMITATIONS

| Limitation | Status | Notes |
|------------|--------|-------|
| PDF AES-256 (Rev 5+) | ⚠ Unsupported | Requires `pypdf`. Used by Acrobat DC, Word 2019+ |
| ZIP AES encryption | ⚠ Partial | WinZip AES differs from standard ZIP crypto |
| Multi-threaded cracking | 🔄 Planned | Currently single-threaded worker |
| GPU acceleration | 🔄 Planned | Future hashcat integration |

---

## ◈ SYSTEM MODULES

```python
password_recovery.py
├── _rc4()                  # RC4 stream cipher — pure Python
├── _parse_pdf_encrypt()    # Binary PDF parser — extracts crypto params
├── _make_pdf_key()         # PDF key derivation (MD5 + padding spec)
├── _check_pdf_key()        # Key verification against /U hash
├── try_pdf_password()      # High-level PDF unlock attempt
├── try_zip_password()      # ZIP unlock via stdlib zipfile
├── generate_wordlist()     # Lazy generator — all 5 attack modes
└── App()                   # tkinter GUI — dark-themed, threaded
```

---

## ◈ DISCLAIMER

```
╔══════════════════════════════════════════════════════════════╗
║  CIPHER BREACH is intended for AUTHORIZED USE ONLY.         ║
║  Use this tool only on files you own or have explicit        ║
║  written permission to test. Unauthorized access to          ║
║  protected files may violate local and international law.    ║
║                                                              ║
║  The developers assume no liability for misuse.              ║
╚══════════════════════════════════════════════════════════════╝
```

---

<div align="center">

*Built for operatives who can't run pip.*
*Zero dependencies. Maximum impact.*

`[ CIPHER BREACH — ALWAYS OPERATIONAL ]`

</div>
