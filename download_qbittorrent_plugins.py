#!/usr/bin/env python3
"""
Download .py plugin files linked from the qBittorrent wiki page and package them into a zip.

Usage: python download_qbittorrent_plugins.py

Creates:
- ./qbittorrent-plugins/ (directory with downloaded .py files)
- ./qbittorrent-plugins.zip (zip archive)

This script uses only the Python standard library.
"""
import os
import re
import sys
import threading
import zipfile
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from urllib.parse import urlsplit

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox
    _tk_available = True
except Exception:
    tk = None
    filedialog = None
    messagebox = None
    _tk_available = False

WIKI_URL = "https://github.com/qbittorrent/search-plugins/wiki/Unofficial-search-plugins"
# Save downloads to the current user's Downloads folder
DEFAULT_OUT_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "qbittorrent-plugins")
DEFAULT_OUT_ZIP = os.path.join(os.path.expanduser("~"), "Downloads", "qbittorrent-plugins.zip")


def select_output_folder(default):
    """Open a folder picker; return selected folder or default if cancelled/unavailable."""
    if not _tk_available:
        return default
    root = tk.Tk()
    root.withdraw()
    root.update()
    folder = filedialog.askdirectory(title="Select folder to save plugins", initialdir=os.path.dirname(default))
    root.destroy()
    if folder:
        return folder
    return default


def fetch_text(url):
    req = Request(url, headers={"User-Agent": "python-urllib/3 (qbittorrent-plugin-downloader)"})
    with urlopen(req, timeout=30) as resp:
        return resp.read().decode(errors="replace")


def normalize_github_raw(url):
    # If URL is a GitHub blob URL, convert to raw.githubusercontent.com
    if "github.com" in url and "/blob/" in url:
        parts = url.split("github.com/")[-1]
        # parts like user/repo/blob/branch/path/to/file.py
        parts = parts.replace("/blob/", "/")
        return "https://raw.githubusercontent.com/" + parts
    return url


def extract_py_urls(html):
    # Find all http(s) URLs that end with .py (may be followed by ) or ' or ")
    urls = set()
    for m in re.finditer(r"https?://[^\s\)\'\"]+\.py", html, flags=re.IGNORECASE):
        u = m.group(0).rstrip(')\'\"')
        u = normalize_github_raw(u)
        urls.add(u)
    return sorted(urls)


def safe_filename_from_url(url, existing):
    path = urlsplit(url).path
    name = os.path.basename(path)
    if not name:
        name = "plugin.py"
    base, ext = os.path.splitext(name)
    out = name
    i = 1
    while out in existing:
        out = f"{base}-{i}{ext}"
        i += 1
    return out


def download_file(url, dest_path):
    try:
        req = Request(url, headers={"User-Agent": "python-urllib/3 (qbittorrent-plugin-downloader)"})
        with urlopen(req, timeout=30) as resp:
            data = resp.read()
            # Heuristic: ensure file is not HTML
            text_start = data[:512].lower()
            if b"<html" in text_start or b"doctype html" in text_start:
                raise ValueError("Downloaded content looks like HTML, not raw .py file")
            with open(dest_path, "wb") as f:
                f.write(data)
        return True, None
    except (HTTPError, URLError, ValueError) as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)


def download_all(out_dir, progress_callback=None):
    """Download all .py links into out_dir and create qbittorrent-plugins.zip. Returns (downloaded, failed)."""
    os.makedirs(out_dir, exist_ok=True)
    out_zip = os.path.join(out_dir, "qbittorrent-plugins.zip")

    if progress_callback:
        progress_callback("Fetching wiki page...")
    html = fetch_text(WIKI_URL)
    urls = extract_py_urls(html)
    if progress_callback:
        progress_callback(f"Found {len(urls)} .py links. Downloading...")

    downloaded = []
    failed = []
    existing = set()
    for url in urls:
        fname = safe_filename_from_url(url, existing)
        dest = os.path.join(out_dir, fname)
        ok, err = download_file(url, dest)
        if ok:
            downloaded.append((url, dest))
            existing.add(fname)
            if progress_callback:
                progress_callback(f"Downloaded: {os.path.basename(dest)}")
        else:
            failed.append((url, err))
            if progress_callback:
                progress_callback(f"Failed: {url}  ({err})")

    # Create zip
    if os.path.exists(out_zip):
        try:
            os.remove(out_zip)
        except Exception:
            pass
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for _, dest in downloaded:
            arcname = os.path.basename(dest)
            zf.write(dest, arcname=arcname)

    if progress_callback:
        progress_callback(f"Done. Downloaded {len(downloaded)}, failed {len(failed)}. Zip: {out_zip}")
    return downloaded, failed


class DownloaderGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("qBittorrent Plugin Downloader")
        self.geometry("720x480")

        self.out_var = tk.StringVar(value=DEFAULT_OUT_DIR)

        frame = tk.Frame(self)
        frame.pack(fill="x", padx=10, pady=10)

        tk.Label(frame, text="Output folder:").pack(side="left")
        self.entry = tk.Entry(frame, textvariable=self.out_var, width=60)
        self.entry.pack(side="left", padx=5)
        tk.Button(frame, text="Browse...", command=self.browse).pack(side="left")

        btn_frame = tk.Frame(self)
        btn_frame.pack(fill="x", padx=10, pady=(0,10))
        self.start_btn = tk.Button(btn_frame, text="Start Download", command=self.start)
        self.start_btn.pack(side="left")
        self.close_btn = tk.Button(btn_frame, text="Close", command=self.destroy)
        self.close_btn.pack(side="left", padx=6)

        self.text = tk.Text(self, wrap="word")
        self.text.pack(fill="both", expand=True, padx=10, pady=(0,10))
        self.text.configure(state="disabled")

    def browse(self):
        folder = filedialog.askdirectory(title="Select folder to save plugins", initialdir=os.path.dirname(self.out_var.get()))
        if folder:
            self.out_var.set(folder)

    def start(self):
        self.start_btn.config(state="disabled")
        out_dir = self.out_var.get() or DEFAULT_OUT_DIR
        thread = threading.Thread(target=self._worker, args=(out_dir,), daemon=True)
        thread.start()

    def _worker(self, out_dir):
        try:
            downloaded, failed = download_all(out_dir, progress_callback=self.append_text)
            self.append_text("All done.")
        except Exception as e:
            self.append_text(f"Error: {e}")
        finally:
            self.start_btn.config(state="normal")

    def append_text(self, msg):
        # thread-safe update
        def _append():
            self.text.configure(state="normal")
            self.text.insert("end", msg + "\n")
            self.text.see("end")
            self.text.configure(state="disabled")
        self.after(0, _append)


def run_gui():
    if not _tk_available:
        print("tkinter is not available in this environment.", file=sys.stderr)
        return
    app = DownloaderGUI()
    app.mainloop()


def run_cli():
    out_dir = select_output_folder(DEFAULT_OUT_DIR)
    downloaded, failed = download_all(out_dir)
    print("\nSummary:", file=sys.stderr)
    print(f"Downloaded: {len(downloaded)} files", file=sys.stderr)
    print(f"Failed: {len(failed)} files", file=sys.stderr)
    print(f"Zip archive created: {os.path.join(out_dir, 'qbittorrent-plugins.zip')}", file=sys.stderr)


if __name__ == "__main__":
    if "--cli" in sys.argv:
        run_cli()
    else:
        run_gui()
