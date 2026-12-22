from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


MAX_FILE_BYTES = 24 * 1024 * 1024
MAX_SOURCE_PIXELS = 64_000_000
WORKING_EDGE = 1536
AUTO_PRESERVE_COLORS = 24
AUTO_PHOTO_COLORS = 8
MAX_TARGET_COLORS = 256


class ImageError(ValueError):
    pass


def decode_image(content: bytes) -> np.ndarray:
    if len(content) > MAX_FILE_BYTES:
        raise ImageError('A imagem deve ter até 24 MB.')

    try:
        with Image.open(BytesIO(content)) as source:
            if source.format not in {'PNG', 'JPEG'}:
                raise ImageError('Envie uma imagem PNG ou JPEG.')
            if source.width * source.height > MAX_SOURCE_PIXELS:
                raise ImageError('A imagem deve ter até 64 megapixels.')
            if source.format == 'JPEG':
                source.draft('RGB', (WORKING_EDGE, WORKING_EDGE))
            image = ImageOps.exif_transpose(source).convert('RGBA')
            # Redimensionar arte com transparência por vizinho mais próximo evita criar novos tons.
            has_transparency = 'A' in source.getbands() or 'transparency' in source.info
            resampling = Image.Resampling.NEAREST if has_transparency else Image.Resampling.LANCZOS
            image.thumbnail((WORKING_EDGE, WORKING_EDGE), resampling)
            return np.array(image)
    except UnidentifiedImageError as exc:
        raise ImageError('Envie uma imagem PNG ou JPEG válida.') from exc
    except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ImageError('A imagem não pôde ser lida.') from exc


def remove_edge_background(rgb: np.ndarray, foreground: np.ndarray) -> np.ndarray:
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    border = np.zeros(foreground.shape, dtype=bool)
    border[[0, -1], :] = True
    border[:, [0, -1]] = True
    edge_pixels = lab[border & foreground]
    if not len(edge_pixels):
        return foreground

    reference = np.median(edge_pixels, axis=0)
    edge_distances = np.linalg.norm(edge_pixels - reference, axis=1)
    threshold = float(np.clip(np.median(edge_distances) * 2.5, 16, 32))
    similar = np.uint8(foreground & (np.linalg.norm(lab - reference, axis=2) <= threshold))
    _, labels = cv2.connectedComponents(similar, connectivity=4)
    edge_labels = np.unique(labels[border & (similar != 0)])
    return foreground & ~np.isin(labels, edge_labels)


def normalize_colors(rgb: np.ndarray, foreground: np.ndarray,
                     target_colors: int | None) -> tuple[np.ndarray, np.ndarray, np.ndarray, bool]:
    if target_colors is not None and not 1 <= target_colors <= MAX_TARGET_COLORS:
        raise ImageError(f'Escolha uma quantidade de 1 a {MAX_TARGET_COLORS} cores.')

    pixels = rgb[foreground]
    colors, counts = np.unique(pixels, axis=0, return_counts=True)
    target = target_colors or (AUTO_PHOTO_COLORS if len(colors) > AUTO_PRESERVE_COLORS else len(colors))
    if len(colors) <= target:
        return rgb, colors, counts, False

    # A paleta vem das regiões visíveis, sem gastar cores com o tecido já removido.
    smoothed = cv2.medianBlur(rgb, 3)[foreground] if len(colors) > AUTO_PRESERVE_COLORS else pixels
    packed = Image.fromarray(smoothed.reshape(-1, 1, 3))
    quantized = packed.quantize(colors=target, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    palette = np.unique(np.asarray(quantized.convert('RGB')).reshape(-1, 3), axis=0)
    _, nearest = cv2.batchDistance(smoothed.astype(np.float32), palette.astype(np.float32),
                                   cv2.CV_32F, normType=cv2.NORM_L2, K=1)
    grouped = palette[nearest.ravel()]
    normalized = rgb.copy()
    normalized[foreground] = grouped
    colors, counts = np.unique(grouped, axis=0, return_counts=True)
    return normalized, colors, counts, True
