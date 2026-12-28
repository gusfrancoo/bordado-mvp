from io import BytesIO
import logging
from pathlib import Path
import os
import subprocess
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile


MATRIX_FORMATS = ('pes', 'pec', 'dst', 'exp', 'jef', 'sew', 'vp3', 'xxx', 'u01', 'tbf', 'gcode')
DEFAULT_MATRIX_FORMAT = MATRIX_FORMATS[0]
logger = logging.getLogger(__name__)


def _read_engine_timeout_seconds() -> int:
    try:
        seconds = int(os.environ.get('INKSTITCH_TIMEOUT_SECONDS', '300'))
    except ValueError as exc:
        raise ValueError('INKSTITCH_TIMEOUT_SECONDS deve ser um número inteiro positivo.') from exc
    if seconds < 1:
        raise ValueError('INKSTITCH_TIMEOUT_SECONDS deve ser um número inteiro positivo.')
    return seconds


ENGINE_TIMEOUT_SECONDS = _read_engine_timeout_seconds()


class EngineError(RuntimeError):
    pass


def export_matrices(svg: bytes, matrix_formats: tuple[str, ...]) -> dict[str, bytes]:
    default_engine = Path(__file__).resolve().parents[3] / '.tools' / 'inkstitch' / 'bin' / 'inkstitch.exe'
    executable = Path(os.environ.get('INKSTITCH_EXECUTABLE') or default_engine).expanduser().resolve()
    if not executable.is_file():
        raise EngineError('O Ink/Stitch não foi encontrado. Confira a instalação no README.')

    with TemporaryDirectory(prefix='bordado-') as temporary:
        source = Path(temporary) / 'matriz.svg'
        source.write_bytes(svg)
        export_pes_v6 = matrix_formats == ('pes',)
        if export_pes_v6:
            # The ZIP extension uses PES v1, which maps colors to the fixed PEC palette.
            format_options = ['--extension=output', '--format=pes', '--version=6']
        else:
            format_options = ['--extension=zip', *(f'--format-{matrix_format}=True' for matrix_format in matrix_formats)]
        try:
            result = subprocess.run(
                [str(executable), *format_options, str(source)],
                cwd=temporary,
                capture_output=True,
                timeout=ENGINE_TIMEOUT_SECONDS,
                check=True,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
        except subprocess.TimeoutExpired as exc:
            raise EngineError(f'O Ink/Stitch excedeu {ENGINE_TIMEOUT_SECONDS} segundos ao gerar os pontos.') from exc
        except subprocess.CalledProcessError as exc:
            stderr = exc.stderr.decode('utf-8', errors='replace').strip()
            logger.warning('Ink/Stitch saiu com código %d. %s', exc.returncode, stderr[-1500:])
            if '#too-many-color-changes' in stderr:
                raise EngineError('A matriz tem trocas de cor demais para o formato selecionado. Simplifique a arte e tente novamente.') from exc
            raise EngineError('O Ink/Stitch falhou ao gerar a matriz.') from exc
        except OSError as exc:
            raise EngineError('O Ink/Stitch falhou ao gerar a matriz.') from exc

        if export_pes_v6:
            if not result.stdout.startswith(b'#PES0060'):
                raise EngineError('O Ink/Stitch não retornou uma matriz PES versão 6 válida.')
            return {'pes': result.stdout}

        try:
            with ZipFile(BytesIO(result.stdout)) as archive:
                matrices: dict[str, bytes] = {}
                for matrix_format in matrix_formats:
                    entries = [entry for entry in archive.infolist()
                               if not entry.is_dir() and Path(entry.filename).suffix.lower() == f'.{matrix_format}']
                    if len(entries) != 1 or not entries[0].file_size:
                        raise EngineError(f'O Ink/Stitch não retornou uma matriz .{matrix_format}.')
                    matrices[matrix_format] = archive.read(entries[0])
                return matrices
        except BadZipFile as exc:
            raise EngineError('O Ink/Stitch retornou um arquivo inválido.') from exc
