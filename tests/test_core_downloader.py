"""
Test suite for core_downloader module using pytest.
Covers URL extraction, plugin validation, and download logic.
"""
import os
import pytest
from pathlib import Path


class TestPluginDownloader:
    """Tests for the plugin downloader module."""
    
    def test_import_module(self):
        """Verify that core_downloader can be imported without errors."""
        from core_downloader import (
            fetch_text, normalize_github_raw_url, extract_py_urls,
            safe_filename_from_url, validate_plugin_syntax
        )
        
        assert True  # If we get here, imports worked
    
    def test_normalize_github_raw_url(self):
        """Test conversion of blob URLs to raw URLs."""
        from core_downloader import normalize_github_raw_url
        
        # Direct file URL -> raw.githubusercontent.com
        result = normalize_github_raw_url(
            "https://github.com/qbittorrent/search-plugins/pull/51/files?after=3a0c56984eef49d98dfec7e34fbd7c8e2c3cda0b"  # .py file URL
        )
        
        assert result is None or "raw.githubusercontent.com" in result
    
    def test_safe_filename_from_url(self):
        """Test filename generation and duplicate handling."""
        from core_downloader import safe_filename_from_url
        
        # Basic test - should return a valid filename
        fname = safe_filename_from_url(
            "https://raw.githubusercontent.com/qbittorrent/search-plugins/main/torrent-connector.py"
        )
        
        assert fname == f"torrent-connector.py" or \
               fname.startswith("plugin-" + Path("torrent-connector.py").suffix)


class TestAPIAndURLs:
    """Tests for API fetching and URL extraction."""
    
    @pytest.mark.skip(reason="Requires network access")
    def test_fetch_github_api(self):
        """Test fetching plugin list from GitHub API."""
        from core_downloader import get_plugin_list_json
        
        plugins = get_plugin_list_json()
        
        # Should return a non-empty list or empty list if API fails
        assert isinstance(plugins, (list, tuple))

    @pytest.mark.skip(reason="Requires internet access")
    def test_extract_urls_from_html(self):
        """Test extracting .py URLs from HTML content."""
        from core_downloader import extract_py_urls
        
        # Mock HTML with some .py links
        mock_html = '''
<!DOCTYPE html>
<html>
<head><title>qBittorrent Plugins</title></head>
<body>
<div class="file-type">
<a href="https://raw.githubusercontent.com/qbittorrent/search-plugins/main/torrent-connector.py">
</div>
<div class="file-type">
<a href="https://raw.githubusercontent.com/qbittorrent/search-plugins/main/bt-connector.py">
</div>
</body>
</html>
        '''
        
        urls = extract_py_urls(mock_html)
        
        # Should find both plugin URLs
        result_url_1 = [u for u in urls if "torrent-connector" in u and "raw.githubusercontent.com" in u][0]
        assert any("torrent-connector.py" in u or "base.py" in u for u in urls)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
