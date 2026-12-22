from xml.etree import ElementTree

from .imagem import Artwork


def build_svg(artwork: Artwork, width_mm: float) -> bytes:
    height_mm = width_mm * artwork.height / artwork.width
    root = ElementTree.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': f'{width_mm:g}mm',
        'height': f'{height_mm:g}mm',
        'viewBox': f'0 0 {artwork.width} {artwork.height}',
    })
    for index, region in enumerate(artwork.regions, start=1):
        paths = ('M ' + ' L '.join(f'{x} {y}' for x, y in path) + ' Z'
                 for path in region.paths)
        ElementTree.SubElement(root, 'path', {
            'id': f'region-{index}',
            'fill': region.color,
            'fill-rule': 'evenodd',
            'd': ' '.join(paths),
        })
    return ElementTree.tostring(root, encoding='utf-8', xml_declaration=True)
