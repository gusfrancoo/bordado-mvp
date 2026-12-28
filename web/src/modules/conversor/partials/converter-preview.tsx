import type { ArtworkResult, MatrixResult } from '../services/matrix'

const measures = new Intl.NumberFormat('pt-BR', { maximumFractionDigits: 2 })
const counts = new Intl.NumberFormat('pt-BR')
const PNG_PREVIEW_PREFIX = 'data:image/png;base64,'
const previewTab = 'rounded-md border border-transparent bg-transparent px-2 py-[5px] text-[.84rem] text-[#355045]'
  + ' aria-pressed:border-[#d8e0d8] aria-pressed:bg-white aria-pressed:font-[650] disabled:text-[#65776e]'
const summaryTerm = 'mb-1 text-[.8rem] text-muted'
const summaryValue = 'text-[.94rem] font-[650]'

export type PreviewView = 'original' | 'artwork' | 'stitches'

type ConverterPreviewProps = {
  imageUrl: string
  artwork: ArtworkResult | null
  result: MatrixResult | null
  view: PreviewView
  onViewChange: (view: PreviewView) => void
  busy: boolean
}

export function ConverterPreview({ imageUrl, artwork, result, view, onViewChange, busy }: ConverterPreviewProps) {
  const previews = {
    original: { label: 'Original', src: imageUrl, alt: 'Arte original' },
    artwork: {
      label: 'Arte preparada', src: artwork ? PNG_PREVIEW_PREFIX + artwork.artwork_png_base64 : '', alt: 'Arte preparada',
    },
    stitches: {
      label: 'Pontos', src: result ? PNG_PREVIEW_PREFIX + result.preview_png_base64 : '', alt: 'Prévia dos pontos da matriz',
    },
  }
  const preview = previews[view]

  return (
    <section className="min-w-0 overflow-clip rounded-[18px] border border-divider bg-white
      desktop:flex desktop:min-h-0 desktop:flex-col" aria-busy={busy}>
      <div className="flex min-h-16 flex-wrap items-center justify-between gap-[9px] border-b border-divider px-5 py-4
        max-[721px]:px-4 desktop:shrink-0 desktop-short:min-h-[54px] desktop-short:py-3">
        <h2 className="text-[1.12rem] font-bold tracking-[-.02em]">Prévia</h2>
        <div className="inline-flex flex-wrap gap-[3px] rounded-lg bg-[#eff2ed] p-[3px]" role="group" aria-label="Tipo de prévia">
          <button type="button" className={previewTab} onClick={() => onViewChange('original')}
            aria-pressed={view === 'original'} disabled={!imageUrl}>{previews.original.label}</button>
          <button type="button" className={previewTab} onClick={() => onViewChange('artwork')}
            aria-pressed={view === 'artwork'} disabled={!artwork}>{previews.artwork.label}</button>
          <button type="button" className={previewTab} onClick={() => onViewChange('stitches')}
            aria-pressed={view === 'stitches'} disabled={!result}>{previews.stitches.label}</button>
        </div>
      </div>
      <div className="p-5 max-[721px]:px-4 desktop:flex desktop:min-h-0 desktop:flex-1 desktop:flex-col desktop-short:py-3">
        <div className="grid min-h-[316px] place-items-center overflow-hidden rounded-xl border border-divider bg-preview p-[22px]
          bg-[radial-gradient(#d1ddd2_1px,transparent_1px)] bg-size-[15px_15px] max-[721px]:min-h-[205px]
          desktop:min-h-0 desktop:flex-1 desktop:grid-cols-1 desktop:grid-rows-[minmax(0,1fr)] desktop-short:py-3">
          {preview.src
            ? <img src={preview.src} alt={preview.alt} className="block h-[min(280px,55vw)] w-full max-w-[480px] object-contain desktop:h-full" />
            : <p className="rounded-[5px] bg-preview px-[9px] py-[5px] text-center text-[.94rem] text-muted">
              Selecione uma imagem para ver a arte.
            </p>}
        </div>
        <div className="desktop:max-h-[45%] desktop:overflow-y-auto desktop:overscroll-y-contain desktop-short:max-h-[36%]"
          aria-live="polite">
          {view === 'artwork' && artwork && (
            <div className="grid gap-3.5 pt-4">
              <p className="text-[.82rem] leading-[1.4] text-muted">
                {counts.format(artwork.artwork_colors.length)} {artwork.artwork_colors.length === 1 ? 'cor' : 'cores'} na arte preparada
              </p>
              <ColorSwatches colors={artwork.artwork_colors} />
            </div>
          )}
          {result && (
            <dl className="grid grid-cols-[repeat(auto-fit,minmax(112px,1fr))] gap-x-3.5 gap-y-2.5 pt-4">
              <div>
                <dt className={summaryTerm}>Tamanho</dt>
                <dd className={summaryValue}>{measures.format(result.width_mm / 10)} × {measures.format(result.height_mm / 10)} cm</dd>
              </div>
              <div>
                <dt className={summaryTerm}>Pontos</dt>
                <dd className={summaryValue}>{counts.format(result.needle_points)}</dd>
              </div>
              <div>
                <dt className={summaryTerm}>{result.colors_from_file ? 'Sequência das linhas' : 'Cores de referência'}</dt>
                <dd className={summaryValue}><ColorSwatches colors={result.thread_colors} /></dd>
              </div>
            </dl>
          )}
        </div>
      </div>
    </section>
  )
}

function ColorSwatches({ colors }: { colors: string[] }) {
  return (
    <span className="flex flex-wrap items-center gap-1.5">
      {colors.map((color, index) => (
        <span key={index} className="size-[17px] rounded border border-[#98a69e]" style={{ backgroundColor: color }}
          title={'Cor ' + (index + 1) + ' · ' + color}
          aria-label={'Cor ' + (index + 1) + ' · ' + color}
          role="img" />
      ))}
    </span>
  )
}
