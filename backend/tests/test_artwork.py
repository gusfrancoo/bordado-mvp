from io import BytesIO
import unittest

import numpy as np
from PIL import Image

from app.conversao.imagem import read_artwork
from app.conversao.normalizacao import decode_image


def make_png(pixels: np.ndarray, **options: int) -> bytes:
    content = BytesIO()
    Image.fromarray(pixels).save(content, format='PNG', **options)
    return content.getvalue()


class ArtworkTests(unittest.TestCase):
    def test_groups_texture_while_preserving_color_boundaries_and_holes(self) -> None:
        pixels = np.zeros((100, 160, 4), dtype=np.uint8)
        noise = np.random.default_rng(6).integers(-8, 9, size=(80, 70, 1))
        pixels[10:90, 10:80, :3] = np.array((165, 40, 55)) + noise
        pixels[10:90, 80:150, :3] = np.array((30, 135, 50)) + noise
        pixels[10:90, 10:150, 3] = 255
        pixels[35:60, 35:60, 3] = 0

        artwork = read_artwork(make_png(pixels))

        self.assertEqual(len(artwork.regions), 2)
        self.assertCountEqual([len(region.paths) for region in artwork.regions], (1, 2))
        with Image.open(BytesIO(artwork.preview_png)) as preview:
            red = preview.getpixel((10, 10))
            green = preview.getpixel((120, 10))
            self.assertGreater(red[0], red[1])
            self.assertGreater(green[1], green[0])
            self.assertEqual(preview.getpixel((30, 30))[3], 0)
            self.assertIn(red, {tuple(pixel) for pixel in pixels[10:90, 10:80].reshape(-1, 4)})
            self.assertIn(green, {tuple(pixel) for pixel in pixels[10:90, 80:150].reshape(-1, 4)})

    def test_similarity_does_not_merge_an_entire_gradient_by_chaining_neighbors(self) -> None:
        levels = np.arange(40, 201, dtype=np.uint8)
        pixels = np.broadcast_to(levels, (40, len(levels)))

        artwork = read_artwork(make_png(pixels))

        with Image.open(BytesIO(artwork.preview_png)) as preview:
            self.assertLess(preview.getpixel((0, 20))[0], 60)
            self.assertGreater(preview.getpixel((160, 20))[0], 180)

    def test_limits_a_large_palette_across_disconnected_regions(self) -> None:
        colors = [(index % 256, 80, index // 256) for index in range(300)]
        pixels = np.zeros((220, 290, 4), dtype=np.uint8)
        for index, color in enumerate(colors):
            x = 5 + 14 * (index % 20)
            y = 5 + 14 * (index // 20)
            pixels[y:y + 10, x:x + 10] = (*color, 255)

        artwork = read_artwork(make_png(pixels))

        self.assertEqual(len(artwork.colors), 12)
        self.assertEqual(len(artwork.regions), 300)
        self.assertTrue(set(artwork.colors) <= {'#{:02x}{:02x}{:02x}'.format(*color) for color in colors})
        self.assertEqual(artwork, read_artwork(make_png(pixels)))
        with Image.open(BytesIO(artwork.preview_png)) as preview:
            self.assertEqual(preview.getpixel((12, 5))[3], 0)
            preview_colors = {'#{:02x}{:02x}{:02x}'.format(red, green, blue)
                              for _, (red, green, blue, alpha) in preview.getcolors(13) if alpha}
            self.assertEqual(preview_colors, set(artwork.colors))

    def test_resizing_an_opaque_png_does_not_create_intermediate_colors(self) -> None:
        pixels = np.full((120, 1600, 3), (255, 0, 0), dtype=np.uint8)
        pixels[:, 799:] = (0, 255, 0)

        artwork = read_artwork(make_png(pixels))

        self.assertCountEqual(artwork.colors, ('#ff0000', '#00ff00'))

    def test_keeps_a_small_transparent_hole(self) -> None:
        pixels = np.full((1000, 1000, 4), (95, 30, 60, 255), dtype=np.uint8)
        pixels[496:504, 496:504, 3] = 0

        artwork = read_artwork(make_png(pixels))

        self.assertEqual(len(artwork.regions), 1)
        self.assertEqual(len(artwork.regions[0].paths), 2)
        with Image.open(BytesIO(artwork.preview_png)) as preview:
            self.assertEqual(preview.getpixel((500, 500))[3], 0)
            self.assertEqual(preview.getpixel((480, 500))[3], 255)

    def test_distinguishes_16_bit_gray_levels(self) -> None:
        pixels = np.full((40, 80), 8000, dtype=np.uint16)
        pixels[:, 40:] = 45000

        artwork = read_artwork(make_png(pixels))

        self.assertCountEqual(artwork.colors, ('#1f1f1f', '#afafaf'))

    def test_prepared_preview_renders_the_same_paths_as_export(self) -> None:
        pixels = np.full((300, 300, 3), (150, 30, 30), dtype=np.uint8)
        pixels[100:200, 30:90] = (30, 30, 220)

        artwork = read_artwork(make_png(pixels))

        self.assertEqual(len(artwork.regions[0].paths), 2)
        with Image.open(BytesIO(artwork.preview_png)) as preview:
            self.assertEqual(preview.getpixel((150, 150)), (150, 30, 30, 255))
            self.assertEqual(preview.getpixel((50, 150)), (30, 30, 220, 255))

    def test_checks_16_bit_transparency_before_scaling(self) -> None:
        pixels = np.array([[8000, 8001]], dtype=np.uint16)

        image = decode_image(make_png(pixels, transparency=8000))

        self.assertEqual(image.tolist(), [[[31, 31, 31, 0], [31, 31, 31, 255]]])
