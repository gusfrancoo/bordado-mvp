import type { FillDensity } from '../services/matrix'

type SizeMode = 'width' | 'rectangle' | 'circle'

export type MatrixSettingsValues = {
  sizeMode: SizeMode
  widthCm: string
  heightCm: string
  diameterCm: string
  fillDensity: FillDensity
  format: string
}

const sizeHints: Record<SizeMode, string> = {
  width: 'A altura segue a proporção da arte.',
  rectangle: 'Informe a largura e a altura disponíveis. O desenho cabe nessa área mantendo a proporção.',
  circle: 'Informe a medida de um lado ao outro do círculo. O desenho cabe dentro dele mantendo a proporção.',
}

const densityHints: Record<FillDensity, string> = {
  open: 'Carreiras mais espaçadas, com menos pontos.',
  standard: 'Espaçamento padrão entre as carreiras.',
  dense: 'Carreiras mais próximas, com mais pontos.',
}

const fieldClass = 'grid min-w-0 gap-2'
const labelClass = 'text-[.91rem] font-[650]'
const hintClass = 'text-[.82rem] leading-[1.4] text-muted'
const selectClass = 'min-w-0 rounded-lg border border-[#aabcb0] bg-white px-[11px] py-2.5'

type MatrixSettingsProps = {
  values: MatrixSettingsValues
  onChange: (values: MatrixSettingsValues) => void
  formats: string[] | null
  formatsError: boolean
  busy: boolean
}

export function MatrixSettings({ values, onChange, formats, formatsError, busy }: MatrixSettingsProps) {
  const { sizeMode, widthCm, heightCm, diameterCm, fillDensity, format } = values

  return (
    <>
      <div className={fieldClass}>
        <label htmlFor="size-mode" className={labelClass}>Tamanho do bordado</label>
        <select id="size-mode" className={selectClass} value={sizeMode} disabled={busy} aria-describedby="size-hint"
          onChange={(event) => onChange({ ...values, sizeMode: event.target.value as SizeMode })}>
          <option value="width">Largura do desenho</option>
          <option value="rectangle">Área retangular</option>
          <option value="circle">Área circular (diâmetro)</option>
        </select>
        <p id="size-hint" className={hintClass}>{sizeHints[sizeMode]}</p>
        {sizeMode === 'circle' ? (
          <MeasureField id="diameter" label="Diâmetro" value={diameterCm} busy={busy}
            onChange={(value) => onChange({ ...values, diameterCm: value })} />
        ) : (
          <div className={sizeMode === 'rectangle' ? 'grid grid-cols-2 gap-2.5' : undefined}>
            <MeasureField id="width" label={sizeMode === 'width' ? 'Largura do bordado' : 'Largura'}
              value={widthCm} busy={busy} onChange={(value) => onChange({ ...values, widthCm: value })} />
            {sizeMode === 'rectangle' && (
              <MeasureField id="height" label="Altura" value={heightCm} busy={busy}
                onChange={(value) => onChange({ ...values, heightCm: value })} />
            )}
          </div>
        )}
      </div>
      <div className={fieldClass}>
        <label htmlFor="fill-density" className={labelClass}>Densidade do preenchimento</label>
        <select id="fill-density" className={selectClass} value={fillDensity} disabled={busy}
          aria-describedby="density-hint"
          onChange={(event) => onChange({ ...values, fillDensity: event.target.value as FillDensity })}>
          <option value="open">Aberto</option>
          <option value="standard">Padrão</option>
          <option value="dense">Mais fechado</option>
        </select>
        <p id="density-hint" className={hintClass}>{densityHints[fillDensity]}</p>
      </div>
      <div className={fieldClass}>
        <label htmlFor="matrix-format" className={labelClass}>Formato da matriz</label>
        <select id="matrix-format" className={selectClass} value={format} disabled={busy || !formats}
          aria-describedby="matrix-format-hint"
          onChange={(event) => onChange({ ...values, format: event.target.value })}>
          {(formats ?? ['pes']).map((extension) => <option key={extension} value={extension}>.{extension.toUpperCase()}</option>)}
        </select>
        <p id="matrix-format-hint" className={hintClass}>
          {formatsError
            ? 'A lista de formatos está indisponível. Você ainda pode gerar em PES.'
            : 'Escolha a extensão do arquivo que sua máquina aceita.'}
        </p>
      </div>
    </>
  )
}

type MeasureFieldProps = {
  id: string
  label: string
  value: string
  busy: boolean
  onChange: (value: string) => void
}

function MeasureField({ id, label, value, busy, onChange }: MeasureFieldProps) {
  return (
    <div className={fieldClass}>
      <label htmlFor={id} className={labelClass}>{label}</label>
      <div className="flex items-center rounded-lg border border-[#aabcb0] pr-3
        focus-within:outline-2 focus-within:outline-offset-1 focus-within:outline-focus">
        <input id={id} type="number" min="1" max="20" step="0.1" required value={value}
          className="w-full min-w-0 border-0 bg-transparent px-[11px] py-2.5 outline-none focus-visible:outline-none"
          aria-describedby="size-hint" aria-label={`${label} em centímetros`} disabled={busy}
          onChange={(event) => onChange(event.target.value)} />
        <span className="text-[.88rem] text-muted" aria-hidden="true">cm</span>
      </div>
    </div>
  )
}
