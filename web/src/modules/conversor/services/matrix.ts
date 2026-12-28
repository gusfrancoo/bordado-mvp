export type ArtworkResult = {
  artwork_png_base64: string
  artwork_colors: string[]
}

export type MatrixResult = ArtworkResult & {
  matrix_base64: string
  matrix_format: string
  preview_png_base64: string
  width_mm: number
  height_mm: number
  needle_points: number
  thread_colors: string[]
  colors_from_file: boolean
}

type ArtworkRequest = { image: File, ignoreBackground: boolean }
type MatrixRequest = ArtworkRequest & { widthMm: number, format: string }

const REQUEST_TIMEOUT_MS = 120_000

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isColorList(value: unknown): value is string[] {
  return Array.isArray(value)
    && value.every((color: unknown) => typeof color === 'string' && /^#[\da-f]{6}$/i.test(color))
}

function isArtworkResult(value: unknown): value is ArtworkResult {
  return isRecord(value)
    && typeof value.artwork_png_base64 === 'string'
    && isColorList(value.artwork_colors)
}

function isMatrixResult(value: unknown): value is MatrixResult {
  return isRecord(value)
    && typeof value.matrix_base64 === 'string'
    && typeof value.matrix_format === 'string'
    && typeof value.preview_png_base64 === 'string'
    && typeof value.width_mm === 'number'
    && typeof value.height_mm === 'number'
    && typeof value.needle_points === 'number'
    && typeof value.colors_from_file === 'boolean'
    && isColorList(value.thread_colors)
    && isArtworkResult(value)
}

async function postImage(route: string, image: File, ignoreBackground: boolean,
  matrix?: { widthMm: number, format: string }): Promise<unknown> {
  const body = new FormData()
  body.set('image', image)
  body.set('ignore_background', String(ignoreBackground))
  if (matrix) {
    body.set('width_mm', String(matrix.widthMm))
    body.set('matrix_format', matrix.format)
  }

  const signal = AbortSignal.timeout(REQUEST_TIMEOUT_MS)
  const response = await fetch(route, { method: 'POST', body, signal }).catch(() => {
    if (signal.aborted) throw new Error('O conversor demorou mais de 2 minutos para responder.')
    throw new Error('Não foi possível conectar ao conversor local.')
  })
  const payload: unknown = await response.json().catch(() => null)
  if (signal.aborted) throw new Error('O conversor demorou mais de 2 minutos para responder.')
  if (!response.ok) {
    const detail = isRecord(payload) && typeof payload.detail === 'string' ? payload.detail : null
    throw new Error(detail ?? 'Não foi possível processar a imagem. Confira as opções e tente novamente.')
  }
  return payload
}

export async function prepareArtwork({ image, ignoreBackground }: ArtworkRequest): Promise<ArtworkResult> {
  const payload = await postImage('/api/arte', image, ignoreBackground)
  if (!isArtworkResult(payload)) throw new Error('A API retornou uma prévia inválida.')
  return payload
}

export async function loadMatrixFormats(signal: AbortSignal): Promise<string[]> {
  const response = await fetch('/api/formatos', { signal })
  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok || !Array.isArray(payload) || !payload.includes('pes')
    || !payload.every((value: unknown): value is string => typeof value === 'string' && /^[a-z0-9]+$/.test(value))) {
    throw new Error('Não foi possível carregar os formatos de matriz.')
  }
  return payload
}

export async function generateMatrix({ image, ignoreBackground, widthMm, format }: MatrixRequest): Promise<MatrixResult> {
  const payload = await postImage('/api/matrizes', image, ignoreBackground, { widthMm, format })
  if (!isMatrixResult(payload) || payload.matrix_format !== format) {
    throw new Error('A API retornou uma matriz inválida.')
  }
  return payload
}

export async function loadExample(signal: AbortSignal): Promise<File> {
  const response = await fetch('/amostra.png', { signal })
  if (!response.ok) throw new Error('Não foi possível carregar a imagem de teste.')
  return new File([await response.blob()], 'amostra.png', { type: 'image/png' })
}

export function downloadMatrix(result: MatrixResult, source: File): void {
  const matrix = Uint8Array.from(atob(result.matrix_base64), (character) => character.charCodeAt(0))
  const url = URL.createObjectURL(new Blob([matrix], { type: 'application/octet-stream' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = source.name.replace(/\.(png|jpe?g)$/i, '') + '.' + result.matrix_format
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
