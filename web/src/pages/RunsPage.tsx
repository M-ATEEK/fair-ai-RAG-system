import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { api } from '../api'
import { Answer } from '../components/Answer'
import { ErrorBox } from '../components/ErrorBox'
import { QualityCard } from '../components/QualityCard'
import { ms, shortDate } from '../lib/format'
import { useAsync } from '../lib/useAsync'

export function RunsPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [input, setInput] = useState(id ?? '')
  const run = useAsync(() => (id ? api.run(id) : Promise.resolve(null)), [id])
  const r = run.data

  return (
    <>
      <div className="page-head">
        <h1>Runs</h1>
        <p>
          Audit trail of one answer: the configuration and seed that produced the ranking, and every
          candidate with its search rank, fair rank, and whether it reached the context and was
          cited. The same configuration hash and seed reproduce the same ranking.
        </p>
      </div>

      <div className="card">
        <div className="row">
          <label className="field grow">
            Run id
            <input type="text" value={input} onChange={(e) => setInput(e.target.value.trim())} />
          </label>
          <div className="fixed">
            <button
              className="primary"
              onClick={() => navigate('/runs/' + input)}
              disabled={!input}
            >
              Load
            </button>
          </div>
        </div>
      </div>

      <ErrorBox message={run.error} />

      {r && (
        <>
          <div className="card">
            <h2>{r.query}</h2>
            <dl className="kv">
              <dt>created</dt>
              <dd>{shortDate(r.created_at)}</dd>
              <dt>preset</dt>
              <dd>{r.preset ?? '–'}</dd>
              <dt>strategy</dt>
              <dd>
                {r.config.strategy}
                {r.config.strategy === 'plackett_luce' ? `, alpha ${r.config.alpha}` : ''}, top k{' '}
                {r.config.top_k}
              </dd>
              <dt>config hash</dt>
              <dd className="mono">{r.config_hash}</dd>
              <dt>seed</dt>
              <dd className="mono">{r.seed ?? '–'}</dd>
              <dt>model</dt>
              <dd>{r.model}</dd>
              <dt>timing</dt>
              <dd>
                rank {ms(r.rank_ms)}, total {ms(r.total_ms)}
              </dd>
              <dt>source</dt>
              <dd>
                {r.source}
                {r.experiment_id ? ` (experiment ${r.experiment_id.slice(0, 8)})` : ''}
                {r.from_snapshot ? ', pool from snapshot' : ''}
              </dd>
            </dl>
            <details style={{ marginTop: '0.5rem' }}>
              <summary>Full configuration</summary>
              <pre className="mono small">{JSON.stringify(r.config, null, 2)}</pre>
            </details>
          </div>

          <div className="card">
            <h3>Answer</h3>
            <Answer text={r.answer} />
          </div>

          {r.quality && <QualityCard quality={r.quality} />}

          <div className="card">
            <h3>Candidates</h3>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th className="num">search rank</th>
                    <th className="num">fair rank</th>
                    <th>candidate</th>
                    <th>provider</th>
                    <th className="num">score</th>
                    <th>context</th>
                    <th>cited</th>
                    <th>entailed</th>
                  </tr>
                </thead>
                <tbody>
                  {r.items
                    .slice()
                    .sort((a, b) => a.fair_rank - b.fair_rank)
                    .map((i) => (
                      <tr key={i.candidate_id} className={i.in_context ? '' : 'muted'}>
                        <td className="num">{i.original_rank}</td>
                        <td className="num">{i.fair_rank}</td>
                        <td className="mono">{i.candidate_id}</td>
                        <td>{i.provider}</td>
                        <td className="num">{i.score.toFixed(3)}</td>
                        <td>{i.in_context ? 'yes' : ''}</td>
                        <td>{i.cited ? 'yes' : ''}</td>
                        <td>{i.entailed == null ? '' : i.entailed ? 'yes' : 'no'}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </>
  )
}
