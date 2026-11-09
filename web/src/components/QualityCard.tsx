import type { RunQuality } from '../api/types'
import { pct } from '../lib/format'
import { ErrorBox } from './ErrorBox'
import { Tile } from './Tile'

interface Props {
  quality: RunQuality | null
  error?: string | null
}

export function QualityCard({ quality, error }: Props) {
  return (
    <div className="card">
      <h2>Answer quality</h2>
      <ErrorBox message={error ?? null} />
      {!quality && !error && <p className="small muted">Scoring with the judge model…</p>}
      {quality && (
        <>
          <div className="tiles">
            <Tile
              label="Completeness"
              value={pct(quality.completeness)}
              hint={`of ${quality.n_sub_questions} sub-questions covered`}
            />
            <Tile
              label="Conciseness"
              value={pct(quality.conciseness)}
              hint={`of ${quality.n_claims} claims on topic`}
            />
            <Tile
              label="Verifiability"
              value={pct(quality.verifiability)}
              hint="of claims backed by a passage"
            />
          </div>
          <p className="small muted" style={{ margin: 0 }}>
            Q-CARE claim-level scores, judged by {quality.judge_model}.
          </p>
        </>
      )}
    </div>
  )
}
