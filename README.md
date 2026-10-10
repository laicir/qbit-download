# qbittorrent-plugin-downloader

This private repository contains scripts to download unofficial qBittorrent search plugins and package them into a zip. It includes:

- download_qbittorrent_plugins.py — Python script to fetch .py plugin files from the qBittorrent wiki and create a zip in the user's Downloads folder.
- download_qbittorrent_plugins.ps1 — PowerShell equivalent.

Build artifacts (dist/, build/) are ignored. The EXE is published as a GitHub Release rather than committed to the repository.

Usage
1. Run the Python script:
   py -3 download_qbittorrent_plugins.py

2. Or run the PowerShell script:
   ./download_qbittorrent_plugins.ps1
