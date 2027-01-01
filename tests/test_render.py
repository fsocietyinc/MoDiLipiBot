import unittest
from io import BytesIO

from PIL import Image, ImageChops

from modilipi_bot import quote2image as renderer


class RenderTests(unittest.TestCase):
    def test_modi_text_is_centered_with_margins(self):
        for text in ("𑘦𑘻𑘚𑘲", "𑘡𑘦𑘭𑘿𑘎𑘰𑘨 " * 55, "𑘡𑘦𑘭𑘿𑘎𑘰𑘨 - 𑘦𑘻𑘚𑘲"):
            with self.subTest(text=text[:12]):
                png = renderer.render_png(text)
                self.assertIsNotNone(png)
                with Image.open(BytesIO(png)) as image:
                    self.assertEqual(image.format, "PNG")
                    self.assertEqual(image.size, (1920, 1080))
                    pixels = ImageChops.difference(image, renderer._background())
                    left, top, right, bottom = pixels.getbbox()
                    self.assertAlmostEqual((left + right) / 2, 960, delta=6)
                    self.assertAlmostEqual((top + bottom) / 2, 540, delta=6)
                    self.assertLessEqual(right - left, renderer.MAX_WIDTH + 2)
                    self.assertLessEqual(bottom - top, renderer.MAX_HEIGHT + 2)

    def test_background_is_reused_without_retaining_previous_quotes(self):
        renderer._background.cache_clear()
        first = renderer.render_png("𑘦𑘻𑘚𑘲")
        second = renderer.render_png("𑘩𑘲𑘢𑘲")
        self.assertNotEqual(first, second)
        self.assertEqual(first, renderer.render_png("𑘦𑘻𑘚𑘲"))
        self.assertEqual(renderer._background.cache_info().misses, 1)

    def test_empty_and_oversized_inputs_are_not_rendered(self):
        for text in (" \n ", "𑘀" * 500, "𑘀\n" * 100):
            with self.subTest(text=text[:12]):
                self.assertIsNone(renderer.render_png(text))
