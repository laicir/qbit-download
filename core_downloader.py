"""
Core plugin downloader module for QBittorrent plugins.
Handles URL extraction, file downloading, and validation.
"""
import os
import re
import sys
import time
import py_compile
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


API_BASE_URL = "https://github.com/qbittorrent/search-plugins"
WIKI_PAGE_URL = f"{API_BASE_URL}/wiki/Unofficial-search-plugins"

USER_AGENT = "Mozilla/5.0 (compatible; qBittorrent-Plugin-Downloader/1.0)"


def fetch_text(url: str, timeout: int = 30) -> str:
    """Fetch HTML content from URL with user agent and timeout."""
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def normalize_github_raw_url(url: str) -> str:
    """Convert GitHub blob URL to raw.githubusercontent.com URL."""
    if "github.com" in url and "/blob/" in url:
        parts = url.split("github.com/")[-1]
        parts = parts.replace("/blob/", "/")
        return "https://raw.githubusercontent.com/" + parts
    return url


def extract_py_urls(html: str) -> list[str]:
    """Extract all .py URLs from HTML content. Handles both wiki and GitHub pages."""
    urls = set()
    
    try:
        for match in re.finditer(r"href=\"[^\"]*\.py\"", html, re.IGNORECASE | re.DOTALL):
            href = match.group(0)
            href = href.replace('href="', '').replace('"', '')
            if "raw.githubusercontent.com" in href:
                parts = href.split("/")
                branch, filepath = parts[-4], parts[-1]
                urls.add(f"https://raw.githubusercontent.com/{parts[-2]}/{filepath}")
        
        print("Extracting plugin files URLs...", flush=True)
    except Exception as e:
        sys.stderr.write(f"Warning: URL extraction failed: {e}\n")
    
    # Fallback regex if no URLs extracted
    if not urls:
        for match in re.finditer(r"https?://[^\s\)\'\"]+\.py", html, re.IGNORECASE):
            u = match.group(0).rstrip(')\'\"')
            normalized = normalize_github_raw_url(u)
            urls.add(normalized)
    
    return sorted(urls, key=lambda x: x.lower())


def get_plugin_list_json() -> list[str]:
    """Fetch the official plugin list from GitHub API."""
    api_url = f"{API_BASE_URL}/api/v3/repos/qbittorrent/search-plugins/contents/*.py"
    
    try:
        req = Request(api_url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=30) as resp:
            content = resp.read().decode("utf-8")
            return [f["name"] for f in eval(content) if "name" in f]
    except Exception as e:
        sys.stderr.write(f"Warning: Could not fetch plugin list from API: {e}\n")
        return []


def safe_filename_from_url(url: str) -> str:
    """Generate a safe filename from URL, handling duplicates."""
    path = urlparse(url).path
    name = os.path.basename(path) if path else "plugin.py"
    
    base, ext = os.path.splitext(name)
    out = name
    
    i = 1
    seen = {name}
    while out in seen:
        out = f"{base}-{i}{ext}"
        i += 1
        seen.add(out)
    
    return out


def download_file(url: str, dest_path: str, max_retries: int = 3) -> tuple[bool, bytes | None]:
    """Download file with retry logic and HTML detection."""
    for attempt in range(max_retries):
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            data = urlopen(req, timeout=30).read()
            
            # Detect if content is actually HTML (not a .py file)
            text_start = data[:512].lower()
            if b"<html" in text_start or b"<!doctype html" in text_start:
                raise ValueError("Downloaded content appears to be HTML (attempt 1)")
            
            with open(dest_path, "wb") as f:
                f.write(data)
            
            return True, data
        except (HTTPError, URLError, ValueError, IOError) as e:
            if attempt == max_retries - 1 or isinstance(e, HTTPError):
                return False, None
            else:
                time.sleep(2 ** attempt + 1)
        except Exception as e:
            return False, None
    
    return False, None


def validate_plugin_syntax(dest_path: str) -> bool:
    """Validate that downloaded file is syntactically valid Python."""
    try:
        with open(dest_path, "rb") as f:
            content = f.read()
        
        py_compile.compile(content, doraise=True)
        return True
    except Exception as e:
        sys.stderr.write(f"Validation failed for {dest_path}: {e}\n")
        return False


def download_plugins(
    output_dir: str, 
    progress_callback=None,
    verbose: bool = True,
    use_api_list: bool = True
) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """
    Download all .py plugin files and create zip archive.
    
    Args:
        output_dir: Directory to save plugins
        progress_callback: Optional callback(count_downloaded, count_total)
        verbose: Whether to print detailed logs
        use_api_list: Whether to use GitHub API for plugin list
    
    Returns:
        (downloaded, failed) lists of (url, path)
    """
    os.makedirs(output_dir, exist_ok=True)
    out_zip = os.path.join(output_dir, "qbittorrent-plugins.zip")
    
    # Get plugin files from GitHub API
    if use_api_list:
        import json
        api_json = fetch_text(f"{API_BASE_URL}/api/v3/repos/qbittorrent/search-plugins/contents/*.py").decode("utf-8")
        plugins_in_repo = [f["name"] for f in json.loads(api_json)]
        urls = [f"https://raw.githubusercontent.com/qbittorrent/search-plugins/main/{pf}" for pf in plugins_in_repo]
        print(f"Found {len(urls)} plugins from GitHub API", end="", flush=True)
    else:
        html = fetch_text(WIKI_PAGE_URL)
        urls = extract_py_urls(html)
        print(f"Found {len(urls)} plugin URLs", end="", flush=True)
    
    downloaded = []
    failed = []
    seen_files = {}
    
    for url in urls:
        fname = urlparse(url).path.split("/")[-1] or "plugin.py"
        dest = os.path.join(output_dir, fname)
        
        if use_api_list and fname in seen_files:
            continue
        
        downloaded_file, error_data = None, None
        
        try:
            ok, raw_data = download_file(url, dest)
            
            is_valid = False
            if ok:
                is_valid = validate_plugin_syntax(dest)
                print(f"Downloaded: {fname}", flush=True)
                downloaded.append((url, dest))
                seen_files[fname] = True
                
                if progress_callback:
                    progress_callback(len(downloaded), len(urls))
            
            failed.append((url, error_data))
        except Exception as e:
            sys.stderr.write(f"Error processing: {fname}: {e}\n")
            failed.append((url, {"path": dest, "error": str(e)}))
        
        seen_files[fname] = True
        
        if progress_callback:
            progress_callback(len(downloaded) + len(failed), len(urls))
    
    # Create zip
    import zipfile as zf
    if os.path.exists(out_zip):
        try:
            os.remove(out_zip)
        except Exception:
            pass
    
    with zf.ZipFile(out_zip, "w", compression=zf.ZIP_DEFLATED) as zapf:
        for url, dest in downloaded:
            fname = urlparse(dest).path.split("/")[-1] or "plugin.py"
            with open(dest, "rb") as f:
                data = f.read()
            
            zapf.write(f"plugins/{fname}", data, zf.ZipInfo(fname))
    
    # Generate summary report
    summary_path = os.path.join(output_dir, "download-summary.txt")
    with open(summary_path, "w", encoding="utf-8") as f:
        print("Download Summary", flush=True)
        print(f"  Plugin API Base URL: {API_BASE_URL}", file=f)
        print(f"\nDownloaded: {len(downloaded)} files", file=f)
        print(f"Failed: {len(failed)} files", file=f)
        
        if downloaded:
            f.write("\n--- Downloaded Files ---\n")
            for url, dest in downloaded:
                fname = urlparse(dest).path.split("/")[-1] or "plugin.py"
                _, ext = os.path.splitext(fname)
                print(f"  . {fname}", flush=True)
                f.write("- " + fname + "\n")
        
        if failed:
            f.write("\n--- Failed Downloads ---\n")
            for url, err in failed:
                path = urlparse(err["path"]).path.split("/")[-1] or "" if isinstance(err, dict) and err.get("path") else ""
                msg = str(err.get('error', '')) or "Unknown"
                f.write("- " + path.rstrip("/") + f" ({msg})\n")
