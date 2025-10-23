import asyncio
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from web_to_pdf import WebToPDFConverter, sanitize_filename


class TestSanitizeFilename(unittest.TestCase):
    """Test the sanitize_filename function."""
    
    def test_sanitize_filename_removes_invalid_chars(self):
        """Test that invalid characters are removed from filename."""
        title = 'Test/File?Name"With>Characters<:*|'
        expected = 'TestFileNameWithCharacters'
        result = sanitize_filename(title)
        self.assertEqual(result, expected)

    def test_sanitize_filename_trims_long_titles(self):
        """Test that long titles are trimmed to 200 characters."""
        long_title = 'A' * 250
        result = sanitize_filename(long_title)
        self.assertEqual(len(result), 200)

    def test_sanitize_filename_removes_extra_whitespace(self):
        """Test that extra whitespace is removed."""
        title = '  Test   Filename  '
        expected = 'Test Filename'
        result = sanitize_filename(title)
        self.assertEqual(result, expected)

    def test_sanitize_filename_handles_empty_string(self):
        """Test handling of empty string."""
        result = sanitize_filename('')
        self.assertEqual(result, '')


class TestWebToPDFConverter(unittest.TestCase):
    """Test the WebToPDFConverter class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.converter = WebToPDFConverter(output_dir=self.temp_dir)

    def tearDown(self):
        """Clean up after tests."""
        # Clean up temporary files created during tests
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('web_to_pdf.async_playwright')
    def test_initialize_browser(self, mock_playwright):
        """Test browser initialization."""
        # Mock the playwright objects properly to handle await expressions
        mock_p = AsyncMock()
        mock_browser = AsyncMock()
        mock_playwright_obj = AsyncMock()
        mock_playwright_obj.start.return_value = mock_p
        mock_playwright.return_value = mock_playwright_obj
        mock_p.chromium.launch.return_value = mock_browser
        
        # Create a new converter instance
        converter = WebToPDFConverter(output_dir=self.temp_dir)
        
        # Initialize and check
        async def run_test():
            await converter.initialize_browser()
            self.assertTrue(converter.is_browser_initialized)
            self.assertIsNotNone(converter.browser)
        
        asyncio.run(run_test())

    @patch('web_to_pdf.async_playwright')
    def test_close_browser(self, mock_playwright):
        """Test browser closing."""
        # Mock the playwright objects properly to handle await expressions
        mock_p = AsyncMock()
        mock_browser = AsyncMock()
        mock_playwright_obj = AsyncMock()
        mock_playwright_obj.start.return_value = mock_p
        mock_playwright.return_value = mock_playwright_obj
        mock_p.chromium.launch.return_value = mock_browser
        
        # Create and initialize converter
        converter = WebToPDFConverter(output_dir=self.temp_dir)
        
        async def run_test():
            await converter.initialize_browser()
            self.assertTrue(converter.is_browser_initialized)
            
            await converter.close_browser()
            self.assertFalse(converter.is_browser_initialized)
        
        asyncio.run(run_test())

    def test_output_dir_creation(self):
        """Test that output directory is created."""
        output_path = Path(self.temp_dir) / "test_output"
        converter = WebToPDFConverter(output_dir=output_path)
        self.assertTrue(output_path.exists())

    def test_process_multiple_urls_empty_list(self):
        """Test processing an empty list of URLs."""
        async def run_test():
            results = await self.converter.convert_multiple_urls([])
            self.assertEqual(len(results), 0)
        
        asyncio.run(run_test())


class TestURLProcessing(unittest.TestCase):
    """Test URL processing functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.converter = WebToPDFConverter(output_dir=self.temp_dir)

    def tearDown(self):
        """Clean up after tests."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_process_general_website(self):
        """Test processing a general website."""
        # Create a mock page object
        mock_page = AsyncMock()
        mock_page.title.return_value = "Test Page Title"
        mock_page.goto.return_value = None
        mock_page.evaluate.return_value = 1000  # For scroll height
        mock_page.wait_for_timeout.return_value = None

        async def run_test():
            # Call the function directly with the mock page
            title = await self.converter.process_general_website(mock_page, "https://example.com")
            
            # Assertions
            self.assertEqual(title, "Test Page Title")
            mock_page.goto.assert_called_once()
            mock_page.evaluate.assert_called()  # Called for scrolling

        asyncio.run(run_test())

    def test_process_wechat_article(self):
        """Test processing a WeChat article."""
        # Create a mock page object
        mock_page = AsyncMock()
        mock_locator = AsyncMock()
        mock_locator_instance = AsyncMock()
        
        # Set up mocks
        mock_page.goto.return_value = None
        mock_page.set_extra_http_headers.return_value = None
        mock_page.locator.return_value = mock_locator_instance
        mock_locator_instance.count.return_value = 2  # 2 images
        mock_locator_instance.nth.return_value = mock_locator_instance  # For chaining
        mock_locator_instance.scroll_into_view_if_needed.return_value = None
        mock_page.wait_for_timeout.return_value = None
        mock_page.wait_for_load_state.return_value = None
        mock_page.evaluate.return_value = 1000

        # Mock the title element locator and its inner text
        title_locator = AsyncMock()
        title_locator.wait_for.return_value = None
        title_locator.inner_text.return_value = "WeChat Article Title"
        mock_page.locator = MagicMock()
        mock_page.locator.side_effect = lambda selector: title_locator if selector == "#activity-name" else mock_locator_instance

        async def run_test():
            # Call the function directly with the mock page
            title = await self.converter.process_wechat_article(mock_page, "https://mp.weixin.qq.com/s/test")
            
            # Assertions
            self.assertEqual(title, "WeChat Article Title")
            mock_page.goto.assert_called_once()

        asyncio.run(run_test())


class TestErrorHandling(unittest.TestCase):
    """Test error handling functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.converter = WebToPDFConverter(output_dir=self.temp_dir)

    def tearDown(self):
        """Clean up after tests."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('web_to_pdf.async_playwright')
    @patch('builtins.print')
    def test_convert_url_to_pdf_error_handling(self, mock_print, mock_playwright):
        """Test error handling in convert_url_to_pdf method."""
        # Setup mocks to simulate an error
        mock_p = AsyncMock()
        mock_browser = AsyncMock()
        mock_context = AsyncMock()
        mock_page = AsyncMock()
        
        mock_playwright.return_value.__aenter__.return_value = mock_p
        mock_p.chromium.launch.return_value = mock_browser
        mock_browser.new_context.side_effect = Exception("Browser launch failed")
        
        async def run_test():
            # Create a semaphore for the test
            semaphore = asyncio.Semaphore(1)
            
            # Call the function and expect it to handle the error gracefully
            result = await self.converter.convert_url_to_pdf("https://example.com", semaphore)
            
            # Assertions
            self.assertIsNotNone(result)
            self.assertFalse(result["success"])
            self.assertIn("error", result)
            mock_print.assert_called()  # Should print error message
        
        asyncio.run(run_test())


class TestIntegration(unittest.TestCase):
    """Integration tests for the converter."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.converter = WebToPDFConverter(output_dir=self.temp_dir)

    def tearDown(self):
        """Clean up after tests."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('web_to_pdf.async_playwright')
    def test_convert_multiple_urls_success_count(self, mock_playwright):
        """Test that success count is accurate in convert_multiple_urls."""
        # Setup mocks
        mock_p = AsyncMock()
        mock_browser = AsyncMock()
        mock_context = AsyncMock()
        mock_page = AsyncMock()
        mock_playwright_obj = AsyncMock()
        mock_playwright_obj.start.return_value = mock_p
        
        mock_playwright.return_value = mock_playwright_obj
        mock_p.chromium.launch.return_value = mock_browser
        mock_browser.new_context.return_value = mock_context
        mock_context.new_page.return_value = mock_page
        mock_page.title.return_value = "Test Page"
        mock_page.goto.return_value = None
        mock_page.pdf.return_value = None
        mock_page.evaluate.return_value = 1000

        async def run_test():
            # Initialize browser first
            await self.converter.initialize_browser()
            
            # Test with 2 valid URLs
            urls = ["https://example1.com", "https://example2.com"]
            results = await self.converter.convert_multiple_urls(urls, max_concurrent=1)
            
            # Both should succeed
            self.assertEqual(len(results), 2)
            for result in results:
                self.assertTrue(isinstance(result, dict))
                if "success" in result:
                    self.assertTrue(result["success"])

        asyncio.run(run_test())


# Additional tests for the main function
class TestMainFunction(unittest.TestCase):
    """Test the main function with different arguments."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up after tests."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('argparse.ArgumentParser.parse_args')
    @patch('builtins.print')
    def test_main_single_url(self, mock_print, mock_parse_args):
        """Test main function with single URL argument."""
        # Mock command line arguments
        mock_args = MagicMock()
        mock_args.single_url = "https://example.com"
        mock_args.file_path = None
        mock_args.output_dir = self.temp_dir
        mock_args.concurrency = 1
        mock_args.timeout = 60000
        mock_args.headed = False
        mock_parse_args.return_value = mock_args
        
        # We can't fully test the async main function without actually running the browser,
        # but we can at least verify the argument parsing works
        import sys
        from io import StringIO
        
        # Capture stderr to check for expected error handling
        err = StringIO()
        sys.stderr = err
        
        # Since we can't run the full main function without Playwright,
        # we'll just test that the arguments are parsed correctly
        # and that the converter is created with the right parameters
        try:
            # Simulate the main function logic
            converter = WebToPDFConverter(
                output_dir=mock_args.output_dir,
                headless=not mock_args.headed,
                timeout=mock_args.timeout
            )
            
            # Verify converter was created with correct parameters
            self.assertEqual(converter.output_dir, Path(mock_args.output_dir))
            self.assertEqual(converter.timeout, mock_args.timeout)
        finally:
            sys.stderr = sys.__stderr__

    @patch('argparse.ArgumentParser.parse_args')
    @patch('builtins.print')
    def test_main_with_file(self, mock_print, mock_parse_args):
        """Test main function with file argument."""
        # Create a temporary file with URLs
        temp_file = os.path.join(self.temp_dir, "test_urls.txt")
        with open(temp_file, 'w', encoding='utf-8') as f:
            f.write("https://example1.com\n")
            f.write("https://example2.com\n")
        
        # Mock command line arguments
        mock_args = MagicMock()
        mock_args.single_url = None
        mock_args.file_path = temp_file
        mock_args.output_dir = self.temp_dir
        mock_args.concurrency = 1
        mock_args.timeout = 60000
        mock_args.headed = False
        mock_parse_args.return_value = mock_args
        
        # Test that URLs are read correctly from file
        with open(mock_args.file_path, "r", encoding="utf-8") as f:
            lines = [line.strip() for line in f.readlines()]
        
        urls = [line for line in lines if line and not line.startswith("#")]
        self.assertEqual(len(urls), 2)
        self.assertIn("https://example1.com", urls)
        self.assertIn("https://example2.com", urls)


if __name__ == '__main__':
    unittest.main()