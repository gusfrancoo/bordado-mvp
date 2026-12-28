const steps = [
  { id: 'image', label: 'Imagem' },
  { id: 'artwork', label: 'Preparação' },
  { id: 'matrix', label: 'Matriz' },
] as const

export type ConverterStep = (typeof steps)[number]['id']

export function ConverterSteps({ step }: { step: ConverterStep }) {
  const currentIndex = steps.findIndex(({ id }) => id === step)

  return (
    <ol className="mb-3.5 grid list-none grid-cols-3 gap-2" aria-label="Etapas da conversão">
      {steps.map(({ id, label }, index) => (
        <li key={id} aria-current={id === step ? 'step' : undefined} data-complete={index < currentIndex}
          className="group flex min-h-11 items-center gap-2 rounded-[10px] border border-divider px-3 py-2
            text-[.88rem] text-muted data-[complete=true]:text-accent aria-[current=step]:border-accent
            aria-[current=step]:bg-white aria-[current=step]:font-[650] aria-[current=step]:text-accent
            max-[721px]:flex-col max-[721px]:justify-center max-[721px]:gap-1 max-[721px]:p-1.5">
          <span className="grid size-6 shrink-0 place-items-center rounded-full bg-[#e5ece7] text-[.76rem] font-[650]
            text-accent group-aria-[current=step]:bg-accent group-aria-[current=step]:text-white">{index + 1}</span>
          {label}
        </li>
      ))}
    </ol>
  )
}
