
import unittest
import time
from server.services.web_search import _process_scraped_content

class TestWebSearchCleaning(unittest.TestCase):
    def test_cleaning_logic(self):
        html = """
        <html>
            <head>
                <meta property="article:published_time" content="2023-10-27T10:00:00Z">
                <meta name="author" content="Test Author">
            </head>
            <body>
                <header>
                    <div class="menu">Menu Item</div>
                </header>
                <div class="container">
                    <aside class="sidebar">
                        <div class="ad">Buy Now</div>
                    </aside>
                    <main class="article-content">
                        <h1>Important Article</h1>
                        <p>This is the real content that should be preserved.</p>
                        <div class="share-buttons">Share on FB</div>
                    </main>
                    <footer>
                        <p>Copyright 2023</p>
                    </footer>
                </div>
            </body>
        </html>
        """

        # Mock max_words and start time
        start_time = time.time()
        result = _process_scraped_content(html, "http://test.com", max_words=100, scrape_start=start_time)

        # Check metadata
        self.assertIn("Published: 2023-10-27", result)
        self.assertIn("Author: Test Author", result)

        # Check content
        self.assertIn("Important Article", result)
        self.assertIn("This is the real content that should be preserved.", result)

        # Check noise removal
        self.assertNotIn("Menu Item", result) # Header/Menu
        self.assertNotIn("Buy Now", result)   # Sidebar/Ad
        self.assertNotIn("Share on FB", result) # Noise inside content (Wait, assumes 'share-buttons' matches NOISE_REGEX)
        self.assertNotIn("Copyright 2023", result) # Footer

    def test_fallback_cleaning(self):
        # HTML without explicit semantic tags, relying on body fallback
        html = """
        <html>
            <body>
                <div class="ad-banner">Ad</div>
                <div class="content">
                    <p>Some content here without article tag.</p>
                </div>
                <script>console.log('script');</script>
            </body>
        </html>
        """
        start_time = time.time()
        result = _process_scraped_content(html, "http://test.com", max_words=100, scrape_start=start_time)

        self.assertIn("Some content here without article tag.", result)
        self.assertNotIn("Ad", result)
        self.assertNotIn("console.log", result)

if __name__ == "__main__":
    unittest.main()
