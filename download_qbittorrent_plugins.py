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
import shutil
import zipfile
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from urllib.parse import urlsplit

WIKI_URL = "https://github.com/qbittorrent/search-plugins/wiki/Unofficial-search-plugins"
# Save downloads to the current user's Downloads folder
OUT_DIR = os.path.join(os.path.expanduser("~"), "Downloads", "qbittorrent-plugins")
OUT_ZIP = os.path.join(os.path.expanduser("~"), "Downloads", "qbittorrent-plugins.zip")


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


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print("Fetching wiki page...", file=sys.stderr)
    try:
        html = fetch_text(WIKI_URL)
    except Exception as e:
        print("Failed to fetch wiki page:", e, file=sys.stderr)
        sys.exit(1)

    urls = extract_py_urls(html)
    if not urls:
        print("No .py links found on the page.", file=sys.stderr)
        sys.exit(1)

    print(f"Found {len(urls)} .py links. Downloading...", file=sys.stderr)
    downloaded = []
    failed = []
    existing = set()
    for url in urls:
        fname = safe_filename_from_url(url, existing)
        dest = os.path.join(OUT_DIR, fname)
        ok, err = download_file(url, dest)
        if ok:
            downloaded.append((url, dest))
            existing.add(fname)
            print(f"Downloaded: {url} -> {dest}", file=sys.stderr)
        else:
            failed.append((url, err))
            print(f"Failed: {url}  ({err})", file=sys.stderr)

    # Create zip
    if os.path.exists(OUT_ZIP):
        try:
            os.remove(OUT_ZIP)
        except Exception:
            pass

    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for _, dest in downloaded:
            arcname = os.path.basename(dest)
            zf.write(dest, arcname=arcname)

    print("\nSummary:", file=sys.stderr)
    print(f"Downloaded: {len(downloaded)} files", file=sys.stderr)
    print(f"Failed: {len(failed)} files", file=sys.stderr)
    print(f"Zip archive created: {os.path.abspath(OUT_ZIP)}", file=sys.stderr)

    if failed:
        print("\nFailed downloads:", file=sys.stderr)
        for url, err in failed:
            print(f"- {url}  ({err})", file=sys.stderr)


if __name__ == "__main__":
    main()
