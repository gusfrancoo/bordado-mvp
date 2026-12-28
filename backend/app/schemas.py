from pydantic import BaseModel

from .conversao.converter import FillDensity


class ArtworkResponse(BaseModel):
    artwork_png_base64: str
    artwork_colors: tuple[str, ...]


class MatrixResponse(ArtworkResponse):
    matrix_base64: str
    matrix_format: str
    fill_density: FillDensity
    pes_base64: str | None = None
    preview_png_base64: str
    width_mm: float
    height_mm: float
    needle_points: int
    thread_colors: tuple[str, ...]
    colors_from_file: bool
