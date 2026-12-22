from base64 import b64encode
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .conversao.converter import convert_image
from .conversao.imagem import read_artwork
from .conversao.inkstitch import DEFAULT_MATRIX_FORMAT, MATRIX_FORMATS, EngineError
from .conversao.normalizacao import ImageError, MAX_FILE_BYTES


class ArtworkResponse(BaseModel):
    artwork_png_base64: str
    artwork_colors: tuple[str, ...]


class MatrixResponse(ArtworkResponse):
    matrix_base64: str
    matrix_format: str
    pes_base64: str | None = None
    preview_png_base64: str
    width_mm: float
    height_mm: float
    needle_points: int
    thread_colors: tuple[str, ...]
    colors_from_file: bool


app = FastAPI(title='Conversor de bordado')


@app.get('/api/health')
def health() -> dict[str, str]:
    return {'status': 'ok'}


@app.get('/api/formatos')
def list_formats() -> tuple[str, ...]:
    return MATRIX_FORMATS


@app.post('/api/arte', response_model=ArtworkResponse)
def prepare_artwork(image: Annotated[UploadFile, File()],
                    target_colors: Annotated[int | None, Form()] = None,
                    ignore_background: Annotated[bool, Form()] = False) -> ArtworkResponse:
    try:
        artwork = read_artwork(image.file.read(MAX_FILE_BYTES + 1),
                               target_colors=target_colors, ignore_background=ignore_background)
    except ImageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return ArtworkResponse(
        artwork_png_base64=b64encode(artwork.preview_png).decode('ascii'),
        artwork_colors=artwork.colors,
    )


@app.post('/api/matrizes', response_model=MatrixResponse, response_model_exclude_none=True)
def create_matrix(image: Annotated[UploadFile, File()],
                  width_mm: Annotated[float, Form()],
                  target_colors: Annotated[int | None, Form()] = None,
                  ignore_background: Annotated[bool, Form()] = False,
                  matrix_format: Annotated[str, Form()] = DEFAULT_MATRIX_FORMAT) -> MatrixResponse:
    try:
        result = convert_image(image.file.read(MAX_FILE_BYTES + 1), width_mm,
                               matrix_format=matrix_format,
                               target_colors=target_colors, ignore_background=ignore_background)
    except ImageError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except EngineError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    matrix_base64 = b64encode(result.matrix).decode('ascii')
    return MatrixResponse(
        matrix_base64=matrix_base64,
        matrix_format=result.matrix_format,
        pes_base64=matrix_base64 if result.matrix_format == 'pes' else None,
        preview_png_base64=b64encode(result.preview_png).decode('ascii'),
        artwork_png_base64=b64encode(result.artwork.preview_png).decode('ascii'),
        artwork_colors=result.artwork.colors,
        width_mm=result.width_mm,
        height_mm=result.height_mm,
        needle_points=result.needle_points,
        thread_colors=result.thread_colors,
        colors_from_file=result.colors_from_file,
    )


web_dist = Path(__file__).resolve().parents[2] / 'web' / 'dist'
if web_dist.is_dir():
    app.mount('/', StaticFiles(directory=web_dist, html=True), name='web')
