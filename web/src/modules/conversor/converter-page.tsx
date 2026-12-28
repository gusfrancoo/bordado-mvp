import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef, useState, type FormEvent } from 'react'

import { ConverterPreview, type PreviewView } from './partials/converter-preview'
import { ConverterSteps, type ConverterStep } from './partials/converter-steps'
import { downloadMatrix, generateMatrix, loadExample, loadMatrixFormats, prepareArtwork } from './services/matrix'
import type { MatrixResult } from './services/matrix'

const stepHeadings: Record<ConverterStep, string> = {
  image: 'Escolher imagem',
  artwork: 'Conferir a arte',
  matrix: 'Configurar a matriz',
}

const action = 'inline-flex min-h-11 items-center justify-center rounded-[9px] border px-4 py-2.5 font-[650]'
const primaryAction = `${action} border-transparent bg-accent text-white hover:bg-[#194b39]
  disabled:bg-[#e5ece7] disabled:text-[#4f655a] aria-disabled:bg-[#e5ece7] aria-disabled:text-[#4f655a]`
const secondaryAction = `${action} border-[#cbdcd2] bg-[#ecf3ee] text-[#164533] hover:bg-[#deeae2]
  disabled:bg-[#f0f3ef] disabled:text-[#52685d] aria-disabled:bg-[#f0f3ef] aria-disabled:text-[#52685d]`
const exampleQueryKey = ['converter', 'example'] as const

export function ConverterPage() {
  const [step, setStep] = useState<ConverterStep>('image')
  const [image, setImage] = useState<File | null>(null)
  const [imageUrl, setImageUrl] = useState('')
  const [widthCm, setWidthCm] = useState('6')
  const [format, setFormat] = useState('pes')
  const [ignoreBackground, setIgnoreBackground] = useState(false)
  const [result, setResult] = useState<MatrixResult | null>(null)
  const [currentView, setCurrentView] = useState<PreviewView>('original')
  const stepHeading = useRef<HTMLHeadingElement>(null)
  const previousStep = useRef(step)

  const queryClient = useQueryClient()
  const formatsQuery = useQuery({
    queryKey: ['converter', 'matrix-configuration'],
    queryFn: ({ signal }) => loadMatrixFormats(signal),
  })
  const exampleQuery = useQuery({
    queryKey: exampleQueryKey,
    queryFn: ({ signal }) => loadExample(signal),
    enabled: false,
  })
  const artworkMutation = useMutation({
    mutationFn: prepareArtwork,
    onSuccess: () => setCurrentView('artwork'),
  })
  const matrixMutation = useMutation({
    mutationFn: generateMatrix,
    onSuccess: (generated) => {
      setResult(generated)
      setCurrentView('stitches')
    },
  })

  const artwork = result ?? artworkMutation.data ?? null
  const busy = exampleQuery.isFetching || artworkMutation.isPending || matrixMutation.isPending
  const stepError = step === 'image' ? exampleQuery.error : step === 'artwork' ? artworkMutation.error : matrixMutation.error

  useEffect(() => {
    if (!image) return
    const url = URL.createObjectURL(image)
    setImageUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [image])

  useEffect(() => {
    if (step === previousStep.current) return
    previousStep.current = step
    stepHeading.current?.focus()
  }, [step])

  function goToStep(nextStep: ConverterStep) {
    setStep(nextStep)
    clearExampleError()
    if (artworkMutation.isError) artworkMutation.reset()
    if (matrixMutation.isError) matrixMutation.reset()
    if (nextStep === 'matrix' && result) {
      setCurrentView('stitches')
    } else {
      setCurrentView(nextStep !== 'image' && artwork ? 'artwork' : 'original')
    }
  }

  function clearExampleError() {
    if (exampleQuery.isError) void queryClient.resetQueries({ queryKey: exampleQueryKey })
  }

  function resetArtwork() {
    artworkMutation.reset()
    matrixMutation.reset()
    setResult(null)
    setCurrentView('original')
  }

  function resetMatrix() {
    matrixMutation.reset()
    setResult(null)
    setCurrentView('artwork')
  }

  function selectImage(file: File) {
    setImage(file)
    setIgnoreBackground(file.type === 'image/jpeg' || /\.jpe?g$/i.test(file.name))
    resetArtwork()
  }

  async function useExample() {
    if (busy) return
    const sample = await exampleQuery.refetch()
    if (sample.isSuccess) selectImage(sample.data)
  }

  function showArtwork() {
    if (image && !busy) artworkMutation.mutate({ image, ignoreBackground })
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (step !== 'matrix' || !image || !artwork || busy) return
    matrixMutation.mutate({ image, ignoreBackground, widthMm: Number(widthCm) * 10, format })
  }

  return (
    <main className="mx-auto max-w-[1112px] px-7 pt-14 pb-16 max-[721px]:px-4 max-[721px]:py-8
      desktop:grid desktop:h-dvh desktop:grid-rows-[auto_auto_minmax(0,1fr)_auto]
      desktop:py-[clamp(20px,5vh,56px)_clamp(16px,4vh,64px)] desktop-short:py-4">
      <header className="mb-[18px] max-[721px]:mb-5 desktop-short:mb-3">
        <h1 className="mt-2 mb-[11px] text-[clamp(2rem,5vw,3.35rem)] leading-[1.1] font-bold tracking-[-.055em]
          desktop-short:mt-1 desktop-short:mb-[7px] desktop-short:text-[clamp(2rem,4vw,2.5rem)]">
          Conversor de bordado
        </h1>
        <p className="leading-[1.55] text-muted">
          Envie uma arte ou foto, escolha o tamanho e confira os pontos antes de baixar a matriz.
        </p>
      </header>
      <ConverterSteps step={step} />
      <div className="grid grid-cols-[minmax(270px,335px)_minmax(0,1fr)] items-start gap-[22px]
        max-[721px]:grid-cols-1 max-[721px]:gap-3.5 desktop:grid-rows-[minmax(0,1fr)] desktop:items-stretch">
        <form id="converter-options" className="min-w-0 overflow-clip rounded-[18px] border border-divider bg-white
          desktop:flex desktop:min-h-0 desktop:flex-col" onSubmit={submit} aria-busy={busy}
          aria-labelledby="converter-step-heading">
          <div className="flex min-h-16 items-center border-b border-divider px-5 py-4 max-[721px]:px-4
            desktop:shrink-0 desktop-short:min-h-[54px] desktop-short:py-3">
            <h2 id="converter-step-heading" ref={stepHeading} tabIndex={-1} className="text-[1.12rem] font-bold tracking-[-.02em]">
              {stepHeadings[step]}
            </h2>
          </div>
          <div className="grid gap-[23px] p-5 max-[721px]:px-4 desktop:min-h-0 desktop:flex-1 desktop:content-start
            desktop:overflow-y-auto desktop:overscroll-y-contain desktop:[scrollbar-gutter:stable] desktop-short:py-3" key={step}>
            {step === 'image' && (
              <div className="relative grid min-w-0 gap-2">
                <label htmlFor="artwork" className="text-[.91rem] font-[650]">Imagem</label>
                <label className="flex min-h-[137px] cursor-pointer flex-col items-center justify-center gap-[7px]
                  rounded-xl border border-dashed border-[#9bb4a7] bg-[#f6f8f4] px-3 py-[17px] text-center hover:bg-[#edf4ee]
                  has-[+input:focus-visible]:outline-3 has-[+input:focus-visible]:outline-offset-3 has-[+input:focus-visible]:outline-focus"
                  htmlFor="artwork">
                  <span className="grid size-8 place-items-center rounded-full border border-[#ceded3] text-[1.2rem] text-accent"
                    aria-hidden="true">↑</span>
                  <span className="font-[650] wrap-anywhere">{image?.name ?? 'Selecionar imagem'}</span>
                  <span className="text-[.82rem] leading-[1.4] text-muted">Arte ou foto em PNG ou JPEG</span>
                </label>
                <input id="artwork" className="absolute size-px opacity-0" type="file" accept=".png,.jpg,.jpeg,image/png,image/jpeg"
                  disabled={busy}
                  onChange={(event) => {
                    const file = event.currentTarget.files?.[0]
                    if (file) {
                      clearExampleError()
                      selectImage(file)
                    }
                    event.currentTarget.value = ''
                  }} />
                <button type="button" className="justify-self-start px-px py-1 text-[.86rem] text-accent underline underline-offset-3"
                  onClick={useExample} aria-disabled={busy}>
                  {exampleQuery.isFetching ? 'Carregando amostra…' : 'Usar imagem de teste'}
                </button>
              </div>
            )}
            {step === 'artwork' && (
              <div className="grid min-w-0 gap-2">
                <label className="flex min-h-8 items-center gap-2 text-[.91rem] font-[650]">
                  <input type="checkbox" className="size-[17px] accent-accent" checked={ignoreBackground} disabled={busy}
                    aria-describedby="background-hint"
                    onChange={(event) => { setIgnoreBackground(event.target.checked); resetArtwork() }} />
                  Ignorar fundo da borda
                </label>
                <p className="text-[.82rem] leading-[1.4] text-muted" id="background-hint">
                  Útil quando o tecido ao redor do desenho tem cor uniforme.
                </p>
                <p>Confira na prévia se o desenho ficou inteiro e se o fundo está como você quer.</p>
              </div>
            )}
            {step === 'matrix' && (
              <>
                <div className="grid min-w-0 gap-2">
                  <label htmlFor="width" className="text-[.91rem] font-[650]">Largura do bordado</label>
                  <div className="flex items-center rounded-lg border border-[#aabcb0] pr-3
                    focus-within:outline-2 focus-within:outline-offset-1 focus-within:outline-focus">
                    <input id="width" type="number" min="1" max="20" step="0.1" required value={widthCm}
                      className="w-full min-w-0 border-0 bg-transparent px-[11px] py-2.5 outline-none focus-visible:outline-none"
                      aria-describedby="width-hint" disabled={busy} onChange={(event) => {
                        setWidthCm(event.target.value)
                        resetMatrix()
                      }} />
                    <span className="text-[.88rem] text-muted" aria-hidden="true">cm</span>
                  </div>
                  <p id="width-hint" className="text-[.82rem] leading-[1.4] text-muted">A altura segue a proporção da arte.</p>
                </div>
                <div className="grid min-w-0 gap-2">
                  <label htmlFor="matrix-format" className="text-[.91rem] font-[650]">Formato da matriz</label>
                  <select id="matrix-format" className="min-w-0 rounded-lg border border-[#aabcb0] bg-white px-[11px] py-2.5"
                    value={format} disabled={busy || !formatsQuery.data} aria-describedby="matrix-format-hint"
                    onChange={(event) => {
                      setFormat(event.target.value)
                      resetMatrix()
                    }}>
                    {(formatsQuery.data ?? ['pes']).map((extension) => (
                      <option key={extension} value={extension}>.{extension.toUpperCase()}</option>
                    ))}
                  </select>
                  <p id="matrix-format-hint" className="text-[.82rem] leading-[1.4] text-muted">
                    {formatsQuery.isError
                      ? 'A lista de formatos está indisponível. Você ainda pode gerar em PES.'
                      : 'Escolha a extensão do arquivo que sua máquina aceita.'}
                  </p>
                </div>
              </>
            )}
          </div>
        </form>

        <ConverterPreview imageUrl={imageUrl} artwork={step === 'image' ? null : artwork}
          result={step === 'matrix' ? result : null} view={currentView} onViewChange={setCurrentView} busy={busy} />
      </div>
      <footer className="mt-3.5 grid gap-2.5">
        {matrixMutation.isPending && (
          <p className="text-[.82rem] leading-[1.4] text-muted" role="status">
            Aguardando o cálculo dos pontos. Fotos com muitas regiões podem demorar mais.
          </p>
        )}
        {!busy && stepError && <p className="rounded-lg bg-[#fef2ef] px-3 py-2.5 text-[.88rem] leading-[1.4] wrap-anywhere text-[#873b2f]"
          role="alert">{stepError.message}</p>}
        <div className="flex flex-wrap justify-end gap-2" aria-label="Navegação das etapas" role="group">
          {step !== 'image' && (
            <button type="button" className={`${secondaryAction} mr-auto`} disabled={busy}
              onClick={() => goToStep(step === 'matrix' ? 'artwork' : 'image')}>Voltar</button>
          )}
          {step === 'image' && (
            <button type="button" className={primaryAction} disabled={busy || !image}
              onClick={() => goToStep('artwork')}>Continuar</button>
          )}
          {step === 'artwork' && (artwork ? (
            <button type="button" className={primaryAction} disabled={busy}
              onClick={() => goToStep('matrix')}>Usar esta arte</button>
          ) : (
            <button type="button" className={primaryAction} onClick={showArtwork} disabled={!image} aria-disabled={busy}>
              {artworkMutation.isPending ? 'Preparando…' : 'Ver arte preparada'}
            </button>
          ))}
          {step === 'matrix' && (
            <>
              <button type="submit" form="converter-options" className={result ? secondaryAction : primaryAction}
                disabled={!image || !artwork} aria-disabled={busy}>
                {matrixMutation.isPending ? 'Gerando…' : 'Gerar matriz'}
              </button>
              {image && result && (
                <button type="button" className={primaryAction} disabled={busy}
                  onClick={() => downloadMatrix(result, image)}>
                  Baixar matriz .{result.matrix_format.toUpperCase()}
                </button>
              )}
            </>
          )}
        </div>
      </footer>
    </main>
  )
}
