from dataclasses import dataclass

import cv2
import numpy as np

from .normalizacao import ImageError, decode_image, normalize_colors, remove_edge_background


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


def read_artwork(content: bytes, *, target_colors: int | None = None,
                 ignore_background: bool = False) -> Artwork:
    image = decode_image(content)
    foreground = image[:, :, 3] >= 128
    rgb = np.ascontiguousarray(image[:, :, :3])
    if ignore_background:
        foreground = remove_edge_background(rgb, foreground)
    if not foreground.any():
        raise ImageError('Nenhuma arte foi encontrada. Experimente manter o fundo ou enviar uma foto com mais contraste.')

    normalized, colors, counts, reduced = normalize_colors(rgb, foreground, target_colors)
    min_area = max(3, int(foreground.sum() * 0.00010)) if reduced else 1

    regions: list[Region] = []
    preview = np.zeros(image.shape, dtype=np.uint8)
    bounds: list[tuple[int, int, int, int]] = []
    for color_index in np.argsort(-counts, kind='stable'):
        red, green, blue = colors[color_index]
        mask = np.uint8(foreground & np.all(normalized == colors[color_index], axis=2))
        contours, hierarchy = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if hierarchy is None:
            continue

        parents = hierarchy[0, :, 3]
        rendered = np.zeros(mask.shape, dtype=np.uint8)
        for index in np.flatnonzero(parents == -1):
            outer = contours[index]
            if cv2.contourArea(outer) < min_area:
                continue
            holes = [contours[child] for child in np.flatnonzero(parents == index)
                     if cv2.contourArea(contours[child]) >= min_area]
            paths = (outer, *holes)
            if reduced:
                simplified_outer = cv2.approxPolyDP(outer, 0.65, True)
                if len(simplified_outer) < 3:
                    continue
                simplified_holes = [cv2.approxPolyDP(hole, 0.65, True) for hole in holes]
                paths = (simplified_outer, *(hole for hole in simplified_holes if len(hole) >= 3))
            regions.append(Region(
                f'#{red:02x}{green:02x}{blue:02x}',
                tuple(tuple((int(x), int(y)) for x, y in path.reshape(-1, 2)) for path in paths),
            ))
            bounds.append(cv2.boundingRect(paths[0]))
            cv2.fillPoly(rendered, paths, 1)

        # A máscara original protege regiões vizinhas nas bordas simplificadas dos polígonos.
        preview[(rendered != 0) & (mask != 0)] = (blue, green, red, 255)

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
