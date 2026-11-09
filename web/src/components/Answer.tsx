import { splitAnswer } from '../lib/citations'

interface Props {
  text: string
  streaming?: boolean
  onCite?: (index: number) => void
}

export function Answer({ text, streaming, onCite }: Props) {
  const parts = splitAnswer(text)
  return (
    <p className={'answer' + (streaming ? ' cursor' : '')}>
      {parts.map((part, i) =>
        part.kind === 'text' ? (
          <span key={i}>{part.value}</span>
        ) : (
          <span key={i}>
            {part.indices.map((n) => (
              <span key={n} className="cite" onClick={() => onCite?.(n)}>
                {n}
              </span>
            ))}
          </span>
        ),
      )}
    </p>
  )
}
