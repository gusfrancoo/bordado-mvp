from base64 import b64encode
import logging
from pathlib import Path
from time import monotonic
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .conversao.converter import FillDensity, convert_image
from .conversao.imagem import read_artwork
from .conversao.inkstitch import DEFAULT_MATRIX_FORMAT, ENGINE_TIMEOUT_SECONDS, MATRIX_FORMATS, EngineError
from .conversao.normalizacao import ImageError, MAX_FILE_BYTES


logger = logging.getLogger(__name__)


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


app = FastAPI(title='Conversor de bordado')


@app.get('/api/health')
def health() -> dict[str, str]:
    return {'status': 'ok'}


@app.get('/api/formatos')
def list_formats(response: Response) -> tuple[str, ...]:
    response.headers['X-InkStitch-Timeout-Seconds'] = str(ENGINE_TIMEOUT_SECONDS)
    return MATRIX_FORMATS


@app.post('/api/arte', response_model=ArtworkResponse)
def prepare_artwork(image: Annotated[UploadFile, File()],
                    ignore_background: Annotated[bool, Form()] = False) -> ArtworkResponse:
    start = monotonic()
    logger.info('POST /api/arte: preparando arte (ignorar fundo=%s).', ignore_background)
    try:
        artwork = read_artwork(image.file.read(MAX_FILE_BYTES + 1), ignore_background=ignore_background)
    except ImageError as exc:
        logger.info('POST /api/arte: %s', exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    colors = artwork.colors
    logger.info('Arte preparada em %.1fs: %d regiões, %d cores.',
                monotonic() - start, len(artwork.regions), len(colors))
    return ArtworkResponse(
        artwork_png_base64=b64encode(artwork.preview_png).decode('ascii'),
        artwork_colors=colors,
    )


@app.post('/api/matrizes', response_model=MatrixResponse, response_model_exclude_none=True)
def create_matrix(image: Annotated[UploadFile, File()],
                  width_mm: Annotated[float | None, Form()] = None,
                  ignore_background: Annotated[bool, Form()] = False,
                  matrix_format: Annotated[str, Form()] = DEFAULT_MATRIX_FORMAT,
                  height_mm: Annotated[float | None, Form()] = None,
                  diameter_mm: Annotated[float | None, Form()] = None,
                  fill_density: Annotated[FillDensity, Form()] = FillDensity.STANDARD) -> MatrixResponse:
    start = monotonic()
    logger.info('POST /api/matrizes: formato=%r, largura=%s mm, altura=%s mm, diâmetro=%s mm, densidade=%s, ignorar fundo=%s.',
                matrix_format[:16], width_mm, height_mm, diameter_mm, fill_density, ignore_background)
    try:
        result = convert_image(image.file.read(MAX_FILE_BYTES + 1), width_mm,
                               height_mm=height_mm, diameter_mm=diameter_mm, fill_density=fill_density,
                               matrix_format=matrix_format, ignore_background=ignore_background)
    except ImageError as exc:
        logger.info('POST /api/matrizes: %s', exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except EngineError as exc:
        logger.warning('POST /api/matrizes: falha após %.1fs. %s', monotonic() - start, exc)
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    logger.info('Matriz .%s concluída em %.1fs: %d pontos.', result.matrix_format,
                monotonic() - start, result.needle_points)
    matrix_base64 = b64encode(result.matrix).decode('ascii')
    return MatrixResponse(
        matrix_base64=matrix_base64,
        matrix_format=result.matrix_format,
        fill_density=fill_density,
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
