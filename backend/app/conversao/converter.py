from dataclasses import dataclass
from enum import StrEnum
from io import BytesIO
import logging
from math import hypot, isfinite
from struct import error as StructError

from PIL import Image, ImageDraw
import pyembroidery as embroidery

from .imagem import Artwork, read_artwork
from .normalizacao import ImageError
from .inkstitch import DEFAULT_MATRIX_FORMAT, MATRIX_FORMATS, EngineError, export_matrices
from .svg import build_svg


logger = logging.getLogger(__name__)
MAX_DESIGN_MM = 200
# These formats require a separate color reference for the preview.
REFERENCE_COLOR_FORMATS = frozenset(('dst', 'exp', 'gcode', 'sew', 'u01'))
MATRIX_READERS = {item['extension']: item['reader'] for item in embroidery.supported_formats()
                  if item['extension'] in MATRIX_FORMATS}


class FillDensity(StrEnum):
    OPEN = 'open'
    STANDARD = 'standard'
    DENSE = 'dense'


FILL_ROW_SPACING_MM = {
    FillDensity.OPEN: 0.35,
    FillDensity.STANDARD: None,
    FillDensity.DENSE: 0.20,
}


@dataclass(frozen=True)
class DesignDimensions:
    width_mm: float | None = None
    height_mm: float | None = None
    diameter_mm: float | None = None

    def __post_init__(self) -> None:
        if self.diameter_mm is not None and (self.width_mm is not None or self.height_mm is not None):
            raise ImageError('Informe o diâmetro ou as medidas retangulares do bordado.')
        if self.width_mm is None and self.diameter_mm is None:
            raise ImageError('Informe a largura ou o diâmetro do bordado.')

        for label, value in (('uma largura', self.width_mm), ('uma altura', self.height_mm),
                             ('um diâmetro', self.diameter_mm)):
            if value is not None and (not isfinite(value) or not 10 <= value <= MAX_DESIGN_MM):
                raise ImageError(f'Escolha {label} de 1 a 20 cm.')

    def fit_width_mm(self, artwork: Artwork) -> float:
        if self.diameter_mm is not None:
            center_x = artwork.width / 2
            center_y = artwork.height / 2
            # Use the outlines relative to the design center, so a circular drawing uses the diameter.
            radius = max(hypot(x - center_x, y - center_y)
                         for region in artwork.regions for x, y in region.paths[0])
            return self.diameter_mm * artwork.width / (2 * radius)

        assert self.width_mm is not None
        if self.height_mm is not None:
            return min(self.width_mm, self.height_mm * artwork.width / artwork.height)
        if self.width_mm * artwork.height / artwork.width > MAX_DESIGN_MM:
            raise ImageError('O bordado ficaria com mais de 20 cm de altura. Reduza a largura.')
        return self.width_mm


@dataclass(frozen=True)
class ConversionResult:
    matrix: bytes
    matrix_format: str
    preview_png: bytes
    width_mm: float
    height_mm: float
    needle_points: int
    thread_colors: tuple[str, ...]
    colors_from_file: bool
    artwork: Artwork


def read_matrix(matrix: bytes, matrix_format: str) -> embroidery.EmbPattern:
    try:
        pattern = embroidery.EmbPattern.read_embroidery(MATRIX_READERS[matrix_format], BytesIO(matrix))
    except (EOFError, IndexError, OSError, StructError, ValueError) as exc:
        raise EngineError(f'Não foi possível ler a matriz .{matrix_format} gerada.') from exc
    if pattern is None:
        raise EngineError(f'Não foi possível ler a matriz .{matrix_format} gerada.')
    return pattern


def convert_image(content: bytes, width_mm: float | None = None, *,
                  height_mm: float | None = None, diameter_mm: float | None = None,
                  fill_density: FillDensity = FillDensity.STANDARD,
                  matrix_format: str = DEFAULT_MATRIX_FORMAT,
                  ignore_background: bool = False) -> ConversionResult:
    if matrix_format not in MATRIX_FORMATS:
        raise ImageError('Escolha um formato de matriz disponível.')
    dimensions = DesignDimensions(width_mm, height_mm, diameter_mm)
    artwork = read_artwork(content, ignore_background=ignore_background)
    fitted_width_mm = dimensions.fit_width_mm(artwork)

    colors_from_file = matrix_format not in REFERENCE_COLOR_FORMATS
    matrix_formats = (matrix_format,) if colors_from_file else (matrix_format, 'vp3')
    logger.info('Arte preparada: %d regiões, %d cores. Ink/Stitch gerando .%s.',
                len(artwork.regions), len(artwork.colors), matrix_format)
    svg = build_svg(artwork, fitted_width_mm, row_spacing_mm=FILL_ROW_SPACING_MM[fill_density])
    matrices = export_matrices(svg, matrix_formats)
    matrix = matrices[matrix_format]
    pattern = read_matrix(matrix, matrix_format)
    needle_points = [(x, y) for x, y, command in pattern.stitches
                     if command & embroidery.COMMAND_MASK == embroidery.STITCH]
    if not needle_points:
        raise EngineError('A matriz gerada ficou sem pontos de bordado.')

    blocks = [block for block, _ in pattern.get_as_colorblocks()
              if any(command & embroidery.COMMAND_MASK == embroidery.STITCH for _, _, command in block)]
    palette_pattern = pattern if colors_from_file else read_matrix(matrices['vp3'], 'vp3')
    thread_colors = tuple(thread.hex_color() for thread in palette_pattern.threadlist)
    if len(blocks) != len(thread_colors):
        raise EngineError('A matriz retornou uma sequência de cores inválida.')

    xs, ys = zip(*needle_points)
    x_min, y_min = min(xs), min(ys)
    width, height = max(xs) - x_min, max(ys) - y_min
    scale = 720 / max(width, height, 1)
    preview = Image.new('RGBA', (round(width * scale) + 40, round(height * scale) + 40))
    draw = ImageDraw.Draw(preview)
    for block, color in zip(blocks, thread_colors, strict=True):
        previous = None
        for x, y, command in block:
            kind = command & embroidery.COMMAND_MASK
            point = ((x - x_min) * scale + 20, (y - y_min) * scale + 20)
            if kind == embroidery.STITCH and previous is not None:
                draw.line((previous, point), fill=color, width=2)
            previous = point if kind in (embroidery.STITCH, embroidery.JUMP) else None

    png = BytesIO()
    preview.save(png, format='PNG')
    return ConversionResult(matrix, matrix_format, png.getvalue(), width / 10, height / 10,
                            len(needle_points), thread_colors, colors_from_file, artwork)
