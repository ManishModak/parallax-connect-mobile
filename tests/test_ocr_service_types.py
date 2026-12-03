import unittest
import sys
from unittest.mock import MagicMock, patch
import io

# Mock missing modules
sys.modules["paddleocr"] = MagicMock()
sys.modules["easyocr"] = MagicMock()
sys.modules["numpy"] = MagicMock() # Mock numpy as well since it's missing

# Import after mocking
from server.services.ocr_service import OCRService

class TestOCRBytearray(unittest.TestCase):
    def setUp(self):
        self.service = OCRService(enabled=True)
        # Mock the reader objects
        self.mock_reader = MagicMock()
        self.service._reader = ("paddleocr", self.mock_reader)

    def test_paddleocr_accepts_bytearray(self):
        # Setup
        self.service.engine = "paddleocr"
        self.service._reader = ("paddleocr", self.mock_reader)

        # Create a small valid image bytearray
        png_data = bytearray(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82')

        with patch("PIL.Image.open") as mock_open, \
             patch("numpy.array") as mock_array:

            mock_image = MagicMock()
            mock_open.return_value = mock_image
            mock_array.return_value = MagicMock() # dummy array

            # Configure mock reader
            self.mock_reader.ocr.return_value = [[[[[10, 10], [20, 10], [20, 20], [10, 20]], ("test text", 0.99)]]]
            if hasattr(self.mock_reader, "predict"):
                del self.mock_reader.predict

            # Act
            self.service._extract_paddleocr(self.mock_reader, png_data)

            # Assert
            args, _ = mock_open.call_args
            self.assertIsInstance(args[0], io.BytesIO)
            self.assertEqual(args[0].getvalue(), png_data)

    def test_easyocr_converts_bytearray(self):
        self.service.engine = "easyocr"
        self.service._reader = ("easyocr", self.mock_reader)

        data = bytearray(b"some fake image data")

        # Mock readtext
        self.mock_reader.readtext.return_value = []

        # Act
        self.service._extract_easyocr(self.mock_reader, data)

        # Assert
        args, _ = self.mock_reader.readtext.call_args
        self.assertIsInstance(args[0], bytes)
        self.assertEqual(args[0], b"some fake image data")

if __name__ == "__main__":
    unittest.main()
