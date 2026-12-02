# LuciiOSINT

A local OSINT framework — no servers, no logs, your data stays yours.

Built for Linux. Pull info on a target from leaked databases, paste sites, social platforms, web dorks, and dark web indexes. Everything saved locally to SQLite.

---

## Features

- **Breach lookup** — LeakCheck, HIBP (paid key optional), DeHashed (paid key optional)
- **Username scan** — 30 platforms with content-verified results (no false positives from 200-only checks)
- **Web dorking** — DuckDuckGo-based dorks across 8 templates, filtered to relevant hits only
- **Paste site scraping** — pastebin.com, paste.ee, ghostbin.com
- **Dark web indexing** — Ahmia clearnet mirror (no Tor needed)
- **Local storage** — SQLite under `~/.luciiosint/`, never leaves your machine
- **Manual notes** — add structured fields or free text to any target profile
- **Multi-target** — save and switch between targets

---

## Install

```bash
git clone https://github.com/LuciiModz/LuciiOsint.git
cd LuciiOsint
chmod +x install_linux.sh
./install_linux.sh
```

Then run from anywhere:

```bash
luciiosint
```

---

## API Keys (optional)

Edit `LuciiOSINT/config.json` to add paid API keys for deeper results:

```json
{
  "hibp_api_key":      "your_key_here",
  "dehashed_api_key":  "your_key_here",
  "dehashed_email":    "your_email_here"
}
```

- **HIBP** — https://haveibeenpwned.com/API/Key — email breach lookup
- **LeakCheck** — https://leakcheck.io — free tier gives breach source names; paid gives passwords/hashes
- **DeHashed** — https://dehashed.com — deep leaked DB search

All three are optional. The tool runs fully without any keys.

---

## Data

All target profiles and intel are stored in `~/.luciiosint/luciiosint.db`. Nothing is ever sent to a server.

---

## Legal

This tool is for authorized security research and OSINT on targets you have permission to investigate. Misuse is your problem.

---

*by Lucii*
