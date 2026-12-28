import math
import unittest
from xml.etree import ElementTree

from app.conversao.converter import DesignDimensions
from app.conversao.imagem import Artwork, Region
from app.conversao.normalizacao import ImageError
from app.conversao.svg import build_svg


class MatrixOptionsTests(unittest.TestCase):
    def test_rectangular_area_uses_the_smaller_scale(self) -> None:
        artwork = Artwork(200, 100, (), b'')

        self.assertEqual(DesignDimensions(80, 30).fit_width_mm(artwork), 60)
        self.assertEqual(DesignDimensions(80, 50).fit_width_mm(artwork), 80)

    def test_circular_area_fits_the_corners_of_a_square(self) -> None:
        square = Region('#000000', (((0, 0), (100, 0), (100, 100), (0, 100)),))
        artwork = Artwork(100, 100, (square,), b'')

        self.assertAlmostEqual(DesignDimensions(diameter_mm=60).fit_width_mm(artwork), 60 / math.sqrt(2))

    def test_circular_area_uses_the_outline_instead_of_the_bounding_box_corners(self) -> None:
        diamond = Region('#000000', (((50, 0), (100, 50), (50, 100), (0, 50)),))
        artwork = Artwork(100, 100, (diamond,), b'')

        self.assertEqual(DesignDimensions(diameter_mm=60).fit_width_mm(artwork), 60)

    def test_rejects_missing_conflicting_or_invalid_measures(self) -> None:
        invalid_dimensions = ({}, {'height_mm': 30}, {'width_mm': 50, 'diameter_mm': 80},
                              {'width_mm': 80, 'height_mm': math.nan}, {'diameter_mm': 201})
        for dimensions in invalid_dimensions:
            with self.subTest(dimensions=dimensions), self.assertRaises(ImageError):
                DesignDimensions(**dimensions)

    def test_only_custom_fill_spacing_adds_versioned_inkstitch_attributes(self) -> None:
        triangle = Region('#000000', (((0, 0), (100, 0), (50, 100)),))
        artwork = Artwork(100, 100, (triangle,), b'')
        namespaces = {'svg': 'http://www.w3.org/2000/svg', 'inkstitch': 'http://inkstitch.org/namespace'}
        spacing = '{http://inkstitch.org/namespace}row_spacing_mm'

        default_svg = ElementTree.fromstring(build_svg(artwork, 60))
        dense_svg = ElementTree.fromstring(build_svg(artwork, 60, row_spacing_mm=0.20))

        self.assertIsNone(default_svg.find('svg:metadata', namespaces))
        self.assertIsNone(default_svg.findall('svg:path', namespaces)[0].get(spacing))
        self.assertEqual(dense_svg.findtext('svg:metadata/inkstitch:inkstitch_svg_version', namespaces=namespaces), '4')
        self.assertEqual(dense_svg.findall('svg:path', namespaces)[0].get(spacing), '0.2')
