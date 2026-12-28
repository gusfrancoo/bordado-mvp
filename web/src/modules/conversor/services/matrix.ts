export type ArtworkResult = {
  artwork_png_base64: string
  artwork_colors: string[]
}

export type MatrixResult = ArtworkResult & {
  matrix_base64: string
  matrix_format: string
  fill_density: FillDensity
  preview_png_base64: string
  width_mm: number
  height_mm: number
  needle_points: number
  thread_colors: string[]
  colors_from_file: boolean
}

export type FillDensity = 'open' | 'standard' | 'dense'

export type MatrixSize =
  | { widthMm: number, heightMm?: number, diameterMm?: never }
  | { widthMm?: never, heightMm?: never, diameterMm: number }

type MatrixOptions = { size: MatrixSize, format: string, fillDensity: FillDensity }
type ArtworkRequest = { image: File, ignoreBackground: boolean }
type MatrixRequest = ArtworkRequest & MatrixOptions & { timeoutMs?: number }

export type MatrixConfiguration = { formats: string[], timeoutMs: number }

const ARTWORK_TIMEOUT_MS = 120_000
const DEFAULT_MATRIX_TIMEOUT_MS = 330_000
const MATRIX_RESPONSE_MARGIN_MS = 30_000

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
    && (value.fill_density === 'open' || value.fill_density === 'standard' || value.fill_density === 'dense')
    && typeof value.preview_png_base64 === 'string'
    && typeof value.width_mm === 'number'
    && typeof value.height_mm === 'number'
    && typeof value.needle_points === 'number'
    && typeof value.colors_from_file === 'boolean'
    && isColorList(value.thread_colors)
    && isArtworkResult(value)
}

async function postImage(route: string, image: File, ignoreBackground: boolean,
  matrix?: MatrixOptions, timeoutMs = ARTWORK_TIMEOUT_MS): Promise<unknown> {
  const body = new FormData()
  body.set('image', image)
  body.set('ignore_background', String(ignoreBackground))
  if (matrix) {
    const { widthMm, heightMm, diameterMm } = matrix.size
    if (widthMm !== undefined) body.set('width_mm', String(widthMm))
    if (heightMm !== undefined) body.set('height_mm', String(heightMm))
    if (diameterMm !== undefined) body.set('diameter_mm', String(diameterMm))
    body.set('matrix_format', matrix.format)
    body.set('fill_density', matrix.fillDensity)
  }

  const signal = AbortSignal.timeout(timeoutMs)
  const timeoutMessage = `O conversor demorou mais de ${timeoutMs / 1000} segundos para responder.`
  const response = await fetch(route, { method: 'POST', body, signal }).catch(() => {
    if (signal.aborted) throw new Error(timeoutMessage)
    throw new Error('Não foi possível conectar ao conversor local.')
  })
  const payload: unknown = await response.json().catch(() => null)
  if (signal.aborted) throw new Error(timeoutMessage)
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

export async function loadMatrixConfiguration(signal: AbortSignal): Promise<MatrixConfiguration> {
  const response = await fetch('/api/formatos', { signal, cache: 'no-store' })
  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok || !Array.isArray(payload) || !payload.includes('pes')
    || !payload.every((value: unknown): value is string => typeof value === 'string' && /^[a-z0-9]+$/.test(value))) {
    throw new Error('Não foi possível carregar os formatos de matriz.')
  }
  const engineTimeoutSeconds = Number(response.headers.get('X-InkStitch-Timeout-Seconds'))
  const waitMs = engineTimeoutSeconds * 1000 + MATRIX_RESPONSE_MARGIN_MS
  const timeoutMs = Number.isSafeInteger(engineTimeoutSeconds) && engineTimeoutSeconds > 0 && Number.isSafeInteger(waitMs)
    ? waitMs : DEFAULT_MATRIX_TIMEOUT_MS
  return { formats: payload, timeoutMs }
}

export async function generateMatrix({ image, ignoreBackground, timeoutMs = DEFAULT_MATRIX_TIMEOUT_MS,
  ...options }: MatrixRequest): Promise<MatrixResult> {
  const payload = await postImage('/api/matrizes', image, ignoreBackground, options, timeoutMs)
  if (!isMatrixResult(payload) || payload.matrix_format !== options.format || payload.fill_density !== options.fillDensity) {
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
