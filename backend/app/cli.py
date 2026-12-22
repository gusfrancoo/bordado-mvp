from argparse import ArgumentParser
from pathlib import Path

from .conversao.converter import convert_image
from .conversao.normalizacao import ImageError, MAX_FILE_BYTES
from .conversao.inkstitch import MATRIX_FORMATS, EngineError


def main() -> None:
    parser = ArgumentParser(description='Gera uma matriz de bordado a partir de um PNG ou JPEG.')
    parser.add_argument('image', type=Path)
    parser.add_argument('--width-mm', type=float, required=True)
    parser.add_argument('--colors', type=int, help='Quantidade desejada de cores na arte.')
    parser.add_argument('--ignore-background', action='store_true',
                        help='Ignora o fundo de cor próxima à borda.')
    extensions = ', '.join(f'.{matrix_format}' for matrix_format in MATRIX_FORMATS)
    parser.add_argument('--output', type=Path, required=True, help=f'Extensões aceitas: {extensions}.')
    options = parser.parse_args()
    matrix_format = options.output.suffix.lower().removeprefix('.')
    if matrix_format not in MATRIX_FORMATS:
        parser.error(f'Escolha uma extensão de saída disponível: {extensions}.')
    try:
        with options.image.open('rb') as image_file:
            result = convert_image(image_file.read(MAX_FILE_BYTES + 1), options.width_mm,
                                   matrix_format=matrix_format,
                                   target_colors=options.colors, ignore_background=options.ignore_background)
        with options.output.open('xb') as output:
            output.write(result.matrix)
    except (OSError, ImageError, EngineError) as exc:
        parser.exit(1, f'Erro: {exc}\n')
    print(f'{options.output}: {result.width_mm:g} x {result.height_mm:g} mm, '
          f'{len(result.thread_colors)} blocos de linha, {result.needle_points} pontos.')


if __name__ == '__main__':
    main()
