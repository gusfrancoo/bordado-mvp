import { useEffect, useState, type FormEvent } from 'react'

import { downloadMatrix, generateMatrix, loadExample, loadMatrixFormats, prepareArtwork } from './services/matrix'
import type { ArtworkOptions, ArtworkResult, MatrixResult } from './services/matrix'

const measures = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })
const counts = new Intl.NumberFormat('pt-BR')
const PNG_PREVIEW_PREFIX = 'data:image/png;base64,'

export function ConverterPage() {
  const [image, setImage] = useState<File | null>(null)
  const [imageUrl, setImageUrl] = useState('')
  const [widthCm, setWidthCm] = useState('6')
  const [matrixFormat, setMatrixFormat] = useState('pes')
  const [formats, setFormats] = useState<string[] | null>(null)
  const [formatsError, setFormatsError] = useState(false)
  const [targetColors, setTargetColors] = useState('')
  const [ignoreBackground, setIgnoreBackground] = useState(false)
  const [artwork, setArtwork] = useState<ArtworkResult | null>(null)
  const [result, setResult] = useState<MatrixResult | null>(null)
  const [currentView, setCurrentView] = useState<'original' | 'artwork' | 'stitches'>('original')
  const [pending, setPending] = useState<'sample' | 'artwork' | 'matrix' | null>(null)
  const [error, setError] = useState('')
  const busy = pending !== null

  useEffect(() => {
    const controller = new AbortController()
    void loadMatrixFormats(controller.signal).then(setFormats).catch(() => {
      if (!controller.signal.aborted) setFormatsError(true)
    })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (!image) return
    const url = URL.createObjectURL(image)
    setImageUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [image])

  function resetArtwork() {
    setArtwork(null)
    setResult(null)
    setCurrentView('original')
    setError('')
  }

  function selectImage(file: File) {
    setImage(file)
    setIgnoreBackground(file.type === 'image/jpeg' || /\.jpe?g$/i.test(file.name))
    resetArtwork()
  }

  function getOptions(): ArtworkOptions | null {
    if (targetColors) {
      const amount = Number(targetColors)
      if (!Number.isInteger(amount) || amount < 1 || amount > 256) {
        setError('Informe uma quantidade de 1 a 256 cores ou deixe o campo vazio.')
        return null
      }
    }
    return { ignoreBackground, targetColors: targetColors ? Number(targetColors) : undefined }
  }

  async function useExample() {
    setPending('sample')
    setError('')
    try {
      selectImage(await loadExample())
      setTargetColors('')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Não foi possível abrir a amostra.')
    } finally {
      setPending(null)
    }
  }

  async function showArtwork() {
    if (!image || busy) return
    const options = getOptions()
    if (!options) return
    setPending('artwork')
    setError('')
    try {
      setArtwork(await prepareArtwork(image, options))
      setCurrentView('artwork')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Não foi possível preparar a arte.')
    } finally {
      setPending(null)
    }
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!image || busy) return
    const options = getOptions()
    if (!options) return
    setPending('matrix')
    setError('')
    try {
      const generated = await generateMatrix(image, Number(widthCm) * 10, options, matrixFormat)
      setArtwork(generated)
      setResult(generated)
      setCurrentView('stitches')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'A geração da matriz falhou.')
    } finally {
      setPending(null)
    }
  }

  const previewByView = {
    original: { src: imageUrl, alt: 'Arte original' },
    artwork: { src: artwork ? PNG_PREVIEW_PREFIX + artwork.artwork_png_base64 : '', alt: 'Arte preparada' },
    stitches: { src: result ? PNG_PREVIEW_PREFIX + result.preview_png_base64 : '', alt: 'Prévia dos pontos da matriz' },
  }
  const preview = previewByView[currentView]

  return (
    <main className="workspace">
      <header className="page-header">
        <h1>Conversor de bordado</h1>
        <p>Envie uma arte ou foto, ajuste as cores e confira os pontos antes de baixar a matriz.</p>
      </header>
      <div className="workflow">
        <form className="panel setup" onSubmit={submit} aria-busy={busy}>
          <div className="panel-heading">
            <h2>Preparar arte</h2>
          </div>
          <div className="panel-content fields">
            <div className="field">
              <label htmlFor="artwork">Imagem</label>
              <label className="upload" htmlFor="artwork">
                <span className="upload-symbol" aria-hidden="true">↑</span>
                <span className="file-label">{image?.name ?? 'Selecionar imagem'}</span>
                <span className="hint">Arte ou foto em PNG ou JPEG</span>
              </label>
              <input id="artwork" className="file-input" type="file" accept=".png,.jpg,.jpeg,image/png,image/jpeg"
                disabled={busy}
                onChange={(event) => {
                  const file = event.currentTarget.files?.[0]
                  if (file) selectImage(file)
                  event.currentTarget.value = ''
                }} />
              <button type="button" className="text-button" onClick={useExample} disabled={busy}>
                Usar imagem de teste
              </button>
            </div>
            <div className="field">
              <label htmlFor="width">Largura do bordado</label>
              <div className="measure-input">
                <input id="width" type="number" min="1" max="20" step="0.1" required value={widthCm}
                  aria-describedby="width-hint" disabled={busy} onChange={(event) => {
                    setWidthCm(event.target.value)
                    setResult(null)
                    setCurrentView(artwork ? 'artwork' : 'original')
                    setError('')
                  }} />
                <span aria-hidden="true">cm</span>
              </div>
              <p className="hint" id="width-hint">Largura em centímetros. A altura segue a proporção da arte.</p>
            </div>
            <div className="field">
              <label htmlFor="target-colors">Quantidade de cores</label>
              <input className="plain-input" id="target-colors" type="number" min="1" max="256" step="1"
                value={targetColors} placeholder="Automática" disabled={busy}
                onChange={(event) => { setTargetColors(event.target.value); resetArtwork() }} />
              <label className="check-option">
                <input type="checkbox" checked={ignoreBackground} disabled={busy}
                  aria-describedby="background-hint"
                  onChange={(event) => { setIgnoreBackground(event.target.checked); resetArtwork() }} />
                Ignorar fundo da borda
              </label>
              <p className="hint" id="background-hint">Útil quando o tecido ao redor do desenho tem cor uniforme.</p>
            </div>
            <div className="field">
              <label htmlFor="matrix-format">Formato da matriz</label>
              <select id="matrix-format" className="plain-input" value={matrixFormat}
                disabled={busy || !formats} aria-describedby="matrix-format-hint"
                onChange={(event) => {
                  setMatrixFormat(event.target.value)
                  setResult(null)
                  setCurrentView(artwork ? 'artwork' : 'original')
                  setError('')
                }}>
                {(formats ?? ['pes']).map((format) => <option key={format} value={format}>.{format.toUpperCase()}</option>)}
              </select>
              <p id="matrix-format-hint" className="hint">
                {formatsError
                  ? 'A lista de formatos está indisponível. Você ainda pode gerar em PES.'
                  : 'Escolha a extensão do arquivo que sua máquina aceita.'}
              </p>
            </div>
            <div className="form-actions">
              <button className="button secondary" type="button" onClick={showArtwork} disabled={busy || !image}>
                {pending === 'artwork' ? 'Preparando…' : 'Ver arte preparada'}
              </button>
              <button className="button primary" type="submit" disabled={busy || !image}>
                {pending === 'matrix' ? 'Gerando…' : 'Gerar matriz'}
              </button>
            </div>
            {error && <p className="error" role="alert">{error}</p>}
          </div>
        </form>

        <section className="panel result" aria-busy={busy}>
          <div className="panel-heading preview-heading">
            <h2>Prévia</h2>
            <div className="view-options" role="group" aria-label="Tipo de prévia">
              <button type="button" onClick={() => setCurrentView('original')}
                aria-pressed={currentView === 'original'} disabled={!image}>Original</button>
              <button type="button" onClick={() => setCurrentView('artwork')}
                aria-pressed={currentView === 'artwork'} disabled={!artwork}>Arte preparada</button>
              <button type="button" onClick={() => setCurrentView('stitches')}
                aria-pressed={currentView === 'stitches'} disabled={!result}>Pontos</button>
            </div>
          </div>
          <div className="panel-content preview-content">
            <div className="canvas">
              {preview.src
                ? <img src={preview.src} alt={preview.alt} />
                : <p>Selecione uma imagem para ver a arte.</p>}
            </div>
            <div aria-live="polite">
              {currentView === 'artwork' && artwork && (
                <div className="summary">
                  <p className="hint">{counts.format(artwork.artwork_colors.length)} {artwork.artwork_colors.length === 1 ? 'cor' : 'cores'} na arte preparada</p>
                  <ColorSwatches colors={artwork.artwork_colors} />
                </div>
              )}
              {result && (
                <div className="summary">
                  <dl>
                    <div><dt>Tamanho</dt><dd>{measures.format(result.width_mm / 10)} × {measures.format(result.height_mm / 10)} cm</dd></div>
                    <div><dt>Pontos</dt><dd>{counts.format(result.needle_points)}</dd></div>
                    <div>
                      <dt>{result.colors_from_file ? 'Sequência das linhas' : 'Cores de referência'}</dt>
                      <dd><ColorSwatches colors={result.thread_colors} /></dd>
                    </div>
                  </dl>
                  <button type="button" className="button secondary"
                    onClick={() => { if (image) downloadMatrix(result, image) }}>
                    Baixar matriz .{result.matrix_format.toUpperCase()}
                  </button>
                </div>
              )}
            </div>
          </div>
        </section>
      </div>
    </main>
  )
}

function ColorSwatches({ colors }: { colors: string[] }) {
  return (
    <span className="swatches">
      {colors.map((color, index) => (
        <span key={index} className="swatch" style={{ backgroundColor: color }}
          title={'Cor ' + (index + 1) + ' · ' + color}
          aria-label={'Cor ' + (index + 1) + ' · ' + color}
          role="img" />
      ))}
    </span>
  )
}
