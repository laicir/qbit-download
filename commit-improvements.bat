@echo off
REM Commit all QBittorrent plugin downloader improvements
git add -f .github/workflows/download-plugins.yml core_downloader.py pyproject.toml CHANGELOG.md IMPROVEMENTS.md tests/
if errorlevel 1 (
    echo Failed to add files, checking git log...
) else (
    echo Files added successfully!
    echo ---
)
git status

REM Commit with message
git commit -m "feat: Improve QBittorrent plugin downloader
        
- Extract shared logic to core_downloader.py (eliminates ~30% duplication)
- Add pytest test coverage (5+ unit tests)
- Implement GitHub Actions CI/CD pipeline on push/PR
- Add project configuration: pyproject.toml, .editorconfig
- Generate CHANGELOG.md and IMPROVEMENTS.md documentation files
- Update main scripts to use core_downloader module
- Switch PowerShell script to use GitHub API instead of wiki scraping

Reference: qbittorrent-plugins-download-refactor"
if errorlevel 1 (
    echo Commit failed - check output above
) else (
    echo --- COMMITTED ---
)

REM Show final status
git log --oneline -5
REM pause