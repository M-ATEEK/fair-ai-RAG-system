import { useState } from 'react'
import type { Source, SourceStatus } from '../api/types'
import { authorsLine } from '../lib/format'

const order: SourceStatus[] = ['cited', 'in_context', 'cut']
const labels: Record<SourceStatus, string> = {
  cited: 'cited',
  in_context: 'in context, not cited',
  cut: 'cut',
}

interface Props {
  sources: Source[]
  highlight?: number | null
}

export function SourceList({ sources, highlight }: Props) {
  const [showCut, setShowCut] = useState(false)
  const counts = order.map((s) => [s, sources.filter((x) => x.status === s).length] as const)
  const visible = sources.filter((s) => showCut || s.status !== 'cut')

  return (
    <div>
      <div className="legend">
        {counts.map(([status, n]) => (
          <span key={status}>
            <span className={'badge ' + status}>{labels[status]}</span> {n}
          </span>
        ))}
        <button
          className="small"
          style={{ marginLeft: 'auto' }}
          onClick={() => setShowCut(!showCut)}
        >
          {showCut ? 'hide cut sources' : 'show cut sources'}
        </button>
      </div>
      {visible.map((s) => (
        <div
          key={s.id}
          id={'source-' + s.context_index}
          className={
            'source ' +
            s.status +
            (highlight != null && highlight === s.context_index ? ' highlight' : '')
          }
        >
          <div className="index">{s.context_index != null ? `[${s.context_index}]` : ''}</div>
          <div>
            <div className="title">{s.title}</div>
            <div className="meta">
              {authorsLine(s.authors, s.year)}
              {s.venue ? ` · ${s.venue}` : ''} · score {s.score.toFixed(3)} · search rank{' '}
              {s.original_rank} → fair rank {s.fair_rank}
            </div>
            {s.text && <div className="snippet">{s.text}</div>}
          </div>
          <div className="side">
            <span className={'badge ' + s.status}>{s.status.replace('_', ' ')}</span>
            {s.entailed != null && (
              <div className="small muted">{s.entailed ? 'entailed' : 'not entailed'}</div>
            )}
          </div>
        </div>
      ))}
    </div>
  )
}
