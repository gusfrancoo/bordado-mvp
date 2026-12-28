from xml.etree import ElementTree

from .imagem import Artwork


def build_svg(artwork: Artwork, width_mm: float, *, row_spacing_mm: float | None = None) -> bytes:
    height_mm = width_mm * artwork.height / artwork.width
    root = ElementTree.Element('svg', {
        'xmlns': 'http://www.w3.org/2000/svg',
        'width': f'{width_mm:g}mm',
        'height': f'{height_mm:g}mm',
        'viewBox': f'0 0 {artwork.width} {artwork.height}',
    })
    if row_spacing_mm is not None:
        root.set('xmlns:inkstitch', 'http://inkstitch.org/namespace')
        metadata = ElementTree.SubElement(root, 'metadata')
        # Ink/Stitch 3.3.0 prompts to migrate tagged SVGs without this version.
        ElementTree.SubElement(metadata, 'inkstitch:inkstitch_svg_version').text = '4'

    for index, region in enumerate(artwork.regions, start=1):
        paths = ('M ' + ' L '.join(f'{x} {y}' for x, y in path) + ' Z'
                 for path in region.paths)
        element = ElementTree.SubElement(root, 'path', {
            'id': f'region-{index}',
            'fill': region.color,
            'fill-rule': 'evenodd',
            'd': ' '.join(paths),
        })
        if row_spacing_mm is not None:
            element.set('inkstitch:row_spacing_mm', f'{row_spacing_mm:g}')
    return ElementTree.tostring(root, encoding='utf-8', xml_declaration=True)
