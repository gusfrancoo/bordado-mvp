from collections.abc import Iterator
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image

from .normalizacao import ImageError, decode_image, remove_edge_background


# OpenCV encodes Lab lightness on 0–255 and offsets the two chromatic channels.
LAB_COLOR_TOLERANCE = (14, 7, 7)
MAX_ARTWORK_COLORS = 12
ORTHOGONAL_NEIGHBORS = (
    (np.s_[:, :-1], np.s_[:, 1:]),
    (np.s_[:-1, :], np.s_[1:, :]),
)


@dataclass(frozen=True)
class Region:
    color: str
    paths: tuple[tuple[tuple[int, int], ...], ...]


@dataclass(frozen=True)
class Artwork:
    width: int
    height: int
    regions: tuple[Region, ...]
    preview_png: bytes

    @property
    def colors(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(region.color for region in self.regions))


def group_similar_colors(rgb: np.ndarray, foreground: np.ndarray) -> np.ndarray:
    original_lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)
    # Exclude masked-out colors from smoothing along transparent or removed edges.
    original_lab[~foreground] = 0
    lab = cv2.bilateralFilter(original_lab, 9, 14, 4)
    signed_lab = lab.astype(np.int16)
    candidates = np.zeros_like(foreground)
    # An isolated seed cannot begin a group. Skip it without calling floodFill.
    for first, second in ORTHOGONAL_NEIGHBORS:
        difference = np.abs(signed_lab[first] - signed_lab[second])
        similar = foreground[first] & foreground[second] & np.all(difference <= LAB_COLOR_TOLERANCE, axis=2)
        candidates[first] |= similar
        candidates[second] |= similar

    # Start in locally uniform areas so thin transitions do not set a region's reference color.
    kernel = np.ones((3, 3), dtype=np.uint8)
    variation = cv2.morphologyEx(lab, cv2.MORPH_GRADIENT, kernel).max(axis=2)
    smoothing_difference = np.abs(signed_lab - original_lab).max(axis=2)
    priority = (variation + smoothing_difference).ravel()
    seeds = np.flatnonzero(candidates)
    seeds = seeds[np.argsort(priority[seeds], stable=True)]

    height, width = foreground.shape
    mask = np.ones((height + 2, width + 2), dtype=np.uint8)
    visited = mask[1:-1, 1:-1]
    visited[foreground] = 0
    grouped = rgb.copy()
    # Fixed range compares every pixel with the seed and prevents gradual color drift.
    flags = 4 | cv2.FLOODFILL_FIXED_RANGE | cv2.FLOODFILL_MASK_ONLY | (2 << 8)
    for seed in seeds:
        y, x = divmod(int(seed), width)
        if visited[y, x]:
            continue
        area, _, _, (left, top, region_width, region_height) = cv2.floodFill(
            lab, mask, (x, y), 0, LAB_COLOR_TOLERANCE, LAB_COLOR_TOLERANCE, flags,
        )
        if area == 1:
            visited[y, x] = 1
            continue

        rows = slice(top, top + region_height)
        columns = slice(left, left + region_width)
        region_mask = visited[rows, columns]
        selected = region_mask == 2
        grouped[rows, columns][selected] = rgb[y, x]
        region_mask[selected] = 1

    return grouped


def limit_artwork_palette(rgb: np.ndarray, foreground: np.ndarray) -> np.ndarray:
    pixels = rgb[foreground]
    packed = (pixels[:, 0].astype(np.uint32) << 16) | (pixels[:, 1].astype(np.uint32) << 8) | pixels[:, 2]
    if np.unique(packed).size <= MAX_ARTWORK_COLORS:
        return rgb

    # Quantize only the foreground, in Lab so the palette groups perceptually similar colors.
    lab = cv2.cvtColor(pixels[np.newaxis], cv2.COLOR_RGB2LAB)
    quantized = Image.fromarray(lab).quantize(colors=MAX_ARTWORK_COLORS, dither=Image.Dither.NONE)
    labels = np.asarray(quantized).ravel()
    centers = np.asarray(quantized.convert('RGB'), dtype=np.int16)[0]
    difference = lab[0].astype(np.int16) - centers
    distances = np.sum(np.square(difference, dtype=np.int32), axis=1)

    # Use a color already present in each group rather than synthesizing a new RGB tone.
    palette = np.zeros((MAX_ARTWORK_COLORS, 3), dtype=np.uint8)
    for label in np.unique(labels):
        members = np.flatnonzero(labels == label)
        palette[label] = pixels[members[np.argmin(distances[members])]]

    # Remap before contour extraction so touching regions assigned the same color can merge.
    reduced = rgb.copy()
    reduced[foreground] = palette[labels]
    return reduced


def color_masks(rgb: np.ndarray, foreground: np.ndarray) -> Iterator[tuple[int, int, int, np.ndarray]]:
    color_map = ((rgb[:, :, 0].astype(np.int32) << 16)
                 | (rgb[:, :, 1].astype(np.int32) << 8) | rgb[:, :, 2])
    color_map[~foreground] = -1

    # Isolated pixels have zero contour area. Skip them before allocating masks for a large palette.
    connected = np.zeros(foreground.shape, dtype=bool)
    for left, right in (
        *ORTHOGONAL_NEIGHBORS,
        (np.s_[:-1, :-1], np.s_[1:, 1:]),
        (np.s_[:-1, 1:], np.s_[1:, :-1]),
    ):
        same_color = color_map[left] == color_map[right]
        connected[left] |= same_color
        connected[right] |= same_color

    ys, xs = np.nonzero(connected & foreground)
    if not len(xs):
        return

    pixel_colors = color_map[ys, xs]
    order = np.argsort(pixel_colors, kind='stable')
    ys, xs, pixel_colors = ys[order], xs[order], pixel_colors[order]
    starts = np.r_[0, np.flatnonzero(pixel_colors[1:] != pixel_colors[:-1]) + 1]
    ends = np.r_[starts[1:], len(xs)]
    colors, counts = np.unique(color_map[foreground], return_counts=True)
    group_counts = counts[np.searchsorted(colors, pixel_colors[starts])]

    for index in np.argsort(-group_counts, kind='stable'):
        start, end = starts[index], ends[index]
        if end - start < 3:
            continue
        rows, columns = ys[start:end], xs[start:end]
        x, y = int(columns.min()), int(rows.min())
        width, height = int(columns.max()) - x + 1, int(rows.max()) - y + 1
        mask = np.zeros((height, width), dtype=np.uint8)
        mask[rows - y, columns - x] = 1
        yield int(pixel_colors[start]), x, y, mask


def read_artwork(content: bytes, *, ignore_background: bool = False) -> Artwork:
    image = decode_image(content)
    foreground = image[:, :, 3] >= 128
    rgb = np.ascontiguousarray(image[:, :, :3])
    if ignore_background:
        foreground = remove_edge_background(rgb, foreground)
    if not foreground.any():
        raise ImageError('Nenhuma arte foi encontrada. Experimente manter o fundo ou enviar uma foto com mais contraste.')

    regions: list[Region] = []
    preview = np.zeros(image.shape, dtype=np.uint8)
    bounds: list[tuple[int, int, int, int]] = []
    grouped = group_similar_colors(rgb, foreground)
    reduced = limit_artwork_palette(grouped, foreground)
    for color, x, y, mask in color_masks(reduced, foreground):
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE, offset=(x, y))
        if hierarchy is None:
            continue

        parents = hierarchy[0, :, 3]
        rendered = np.zeros(mask.shape, dtype=np.uint8)
        for index in np.flatnonzero(parents == -1):
            outer = contours[index]
            if cv2.contourArea(outer) < 1:
                continue
            holes = [contours[child] for child in np.flatnonzero(parents == index)
                     if cv2.contourArea(contours[child]) > 0]
            paths = (outer, *holes)
            regions.append(Region(
                f'#{color:06x}',
                tuple(tuple((int(x), int(y)) for x, y in path.reshape(-1, 2)) for path in paths),
            ))
            bounds.append(cv2.boundingRect(paths[0]))
            cv2.fillPoly(rendered, paths, 1, offset=(-x, -y))

        # Render the same paths and color order that will be sent to the SVG.
        height, width = mask.shape
        color_preview = preview[y:y + height, x:x + width]
        color_preview[rendered != 0] = (color & 255, (color >> 8) & 255, color >> 16, 255)

    if not regions:
        raise ImageError('A arte precisa ter pelo menos uma área preenchida.')

    x_min = min(x for x, _, _, _ in bounds)
    y_min = min(y for _, y, _, _ in bounds)
    x_max = max(x + w for x, _, w, _ in bounds) - 1
    y_max = max(y + h for _, y, _, h in bounds) - 1
    width, height = x_max - x_min, y_max - y_min
    if not width or not height:
        raise ImageError('A arte precisa ter largura e altura visíveis.')

    translated = tuple(Region(
        region.color,
        tuple(tuple((x - x_min, y - y_min) for x, y in path) for path in region.paths),
    ) for region in regions)
    ok, encoded = cv2.imencode('.png', preview[y_min:y_max + 1, x_min:x_max + 1])
    if not ok:
        raise ImageError('Não foi possível montar a prévia da arte.')
    return Artwork(width, height, translated, encoded.tobytes())
