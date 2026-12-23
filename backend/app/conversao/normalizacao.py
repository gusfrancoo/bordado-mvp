from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError


MAX_FILE_BYTES = 24 * 1024 * 1024
MAX_SOURCE_PIXELS = 64_000_000
WORKING_EDGE = 1536


class ImageError(ValueError):
    pass


def to_rgba(image: Image.Image) -> Image.Image:
    if not image.mode.startswith('I;16'):
        return image.convert('RGBA')

    # Preserve the range of 16-bit gray levels and compare transparency before reducing precision.
    samples = np.asarray(image, dtype=np.uint16)
    gray = cv2.convertScaleAbs(samples, alpha=1 / 257)
    rgba = Image.fromarray(gray).convert('RGBA')
    transparent = image.info.get('transparency')
    if isinstance(transparent, int):
        alpha = np.uint8(samples != transparent) * 255
        rgba.putalpha(Image.fromarray(alpha))
    return rgba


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
            image = to_rgba(ImageOps.exif_transpose(source))
            # Keep the original palette when resizing PNG artwork to the working dimensions.
            resampling = Image.Resampling.NEAREST if source.format == 'PNG' else Image.Resampling.LANCZOS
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
