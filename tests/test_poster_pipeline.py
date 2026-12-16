import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image

from poster_pipeline import MAX_POSTER_SIDE, normalize_poster_bytes


def _png(img: Image.Image) -> bytes:
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _transparent_poster() -> Image.Image:
    """Elips abu-abu opak; di luar elips alpha=0 dan RGB kotak hitam/putih."""
    img = Image.new("RGBA", (600, 300), (0, 0, 0, 0))
    px = img.load()
    cx, cy = 300, 150
    for y in range(300):
        for x in range(600):
            if ((x - cx) / 210) ** 2 + ((y - cy) / 110) ** 2 <= 1:
                px[x, y] = (138, 138, 138, 255)
            elif (x // 40 + y // 40) % 2 == 0:
                px[x, y] = (255, 255, 255, 0)
            else:
                px[x, y] = (0, 0, 0, 0)
    return img


class TestPosterPipeline(unittest.TestCase):
    def test_rgba_synthetic_normalize_save_readback(self):
        norm = normalize_poster_bytes(_png(_transparent_poster()), ".png")
        self.assertIsNotNone(norm)
        self.assertEqual(norm.mode, "RGBA")
        self.assertTrue(norm.had_alpha)
        self.assertEqual(norm.ext, ".png")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "poster.png"
            path.write_bytes(norm.data)
            with Image.open(path) as opened:
                self.assertEqual(opened.mode, "RGBA")
                self.assertEqual(opened.getpixel((300, 150))[3], 255)
                self.assertEqual(opened.getpixel((0, 0))[3], 0)
                self.assertEqual(opened.getpixel((10, 10))[3], 0)
                # RGB piksel beralpha 0 tidak diubah saat normalisasi.
                self.assertEqual(opened.getpixel((0, 0))[:3], (255, 255, 255))

    def test_opaque_jpeg_still_works(self):
        src = Image.new("RGB", (320, 180), (90, 70, 60))
        buf = BytesIO()
        src.save(buf, format="JPEG")
        norm = normalize_poster_bytes(buf.getvalue(), ".jpg")
        self.assertIsNotNone(norm)
        self.assertEqual(norm.mode, "RGB")
        self.assertFalse(norm.had_alpha)
        with Image.open(BytesIO(norm.data)) as opened:
            self.assertEqual(opened.mode, "RGB")
            r, g, b = opened.getpixel((160, 90))
            self.assertLess(abs(r - 90), 12)
            self.assertLess(abs(g - 70), 12)
            self.assertLess(abs(b - 60), 12)

    def test_animated_gif_uses_first_frame(self):
        red = Image.new("P", (120, 80))
        red.putpalette((255, 0, 0) + (0, 0, 0) * 255)
        red.paste(0, (0, 0, 120, 80))
        blue = Image.new("P", (120, 80))
        blue.putpalette((0, 0, 255) + (0, 0, 0) * 255)
        blue.paste(0, (0, 0, 120, 80))
        buf = BytesIO()
        red.save(buf, format="GIF", save_all=True, append_images=[blue], duration=100, loop=0)
        norm = normalize_poster_bytes(buf.getvalue(), ".gif")
        self.assertIsNotNone(norm)
        self.assertEqual(norm.source_format, "gif")
        with Image.open(BytesIO(norm.data)) as opened:
            self.assertEqual(opened.mode, "RGB")
            self.assertEqual(opened.getpixel((60, 40)), (255, 0, 0))

    def test_animated_webp_uses_first_frame(self):
        frames = [Image.new("RGB", (120, 80), c) for c in ((10, 20, 30), (200, 100, 50))]
        buf = BytesIO()
        try:
            frames[0].save(
                buf, format="WEBP", save_all=True,
                append_images=frames[1:], duration=100, loop=0,
            )
        except Exception as exc:
            self.skipTest(f"WebP animasi tidak didukung Pillow: {exc}")
        norm = normalize_poster_bytes(buf.getvalue(), ".webp")
        self.assertIsNotNone(norm)
        self.assertEqual(norm.source_format, "webp")
        with Image.open(BytesIO(norm.data)) as opened:
            r, g, b = opened.getpixel((60, 40))
            # WebP bisa lossy; cek frame pertama, bukan frame biru.
            self.assertLess(abs(r - 10), 12)
            self.assertLess(abs(g - 20), 12)
            self.assertLess(abs(b - 30), 12)

    def test_downscale_keeps_alpha(self):
        src = Image.new("RGBA", (2000, 100), (0, 0, 0, 0))
        px = src.load()
        for x in range(700, 1300):
            for y in range(20, 80):
                px[x, y] = (138, 138, 138, 255)
        norm = normalize_poster_bytes(_png(src), ".png")
        self.assertIsNotNone(norm)
        self.assertTrue(norm.resized)
        self.assertEqual(norm.mode, "RGBA")
        with Image.open(BytesIO(norm.data)) as opened:
            self.assertEqual(max(opened.size), MAX_POSTER_SIDE)
            self.assertEqual(opened.getpixel((0, 0))[3], 0)
            self.assertEqual(opened.getpixel((1000, 50))[3], 255)

    def test_invalid_bytes(self):
        self.assertIsNone(normalize_poster_bytes(b"bukan gambar", ".png"))
        self.assertIsNone(normalize_poster_bytes(b"", ".png"))


if __name__ == "__main__":
    unittest.main()
