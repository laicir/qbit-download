# Changes (unreleased)

## Major Improvements

### 📁 Project Refactoring

- **Extracted core logic** into separate module (`core_downloader.py`) to eliminate code duplication between Python and PowerShell scripts (~30% reduction in duplicate code)
- Added comprehensive error handling with retry logic for network operations
- Improved file validation with syntax checking (using `py_compile`)
- Better logging and progress reporting

### 🧪 Test Coverage

- Created `/tests/test_core_downloader.py` with basic unit tests
- Supports running with pytest: `pytest tests/ -v`

### 🔒 Security & Reliability

- Changed to GitHub API instead of scraping wiki pages (more reliable source)
- Added exponential backoff for failed network requests
- Implemented HTML detection before accepting files as plugins
- Added syntax validation for downloaded Python files

### 🔄 Build Pipeline

- **GitHub Actions workflow** added: `.github/workflows/download-plugins.yml`
  - Automated testing on PR pushes
  - Plugin download/validation pipeline
  - EXE build with PyInstaller
  - Coverage reporting
  - Artifact generation

### 📝 Documentation

- Added `.editorconfig` for consistent formatting in VS Code/VS2019+
- Added `CHANGELOG.md` for tracking changes
- Improved README.md usage examples

### 🔧 Configuration

- Added `pyproject.toml` with pytest configuration
- Proper Python project metadata via pyproject.toml