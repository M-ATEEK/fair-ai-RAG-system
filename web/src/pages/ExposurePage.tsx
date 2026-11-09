import { useState } from 'react'
import { api } from '../api'
import { BarList } from '../components/BarList'
import { ErrorBox } from '../components/ErrorBox'
import { Tile } from '../components/Tile'
import { pct } from '../lib/format'
import { useAsync } from '../lib/useAsync'

export function ExposurePage() {
  const seen = useAsync(() => api.queries(), [])
  const [query, setQuery] = useState('')
  const [hash, setHash] = useState('')
  const report = useAsync(
    () => (query ? api.exposure(query, hash || undefined) : Promise.resolve(null)),
    [query, hash],
  )
  const r = report.data

  return (
    <>
      <div className="page-head">
        <h1>Exposure</h1>
        <p>
          Everything here comes from the run ledger: real answers, not simulated rankings. For a
          question, exposure is the share of runs in which a paper reached the context and
          attributed exposure the share in which the answer cited it.
        </p>
      </div>

      <div className="grid two" style={{ gridTemplateColumns: 'minmax(260px, 1fr) 2fr' }}>
        <div className="card">
          <h3>Questions in the ledger</h3>
          <ErrorBox message={seen.error} />
          {seen.data?.length === 0 && <p className="small muted">Nothing asked yet.</p>}
          <table>
            <tbody>
              {seen.data?.map((q) => (
                <tr key={q.query}>
                  <td>
                    <a
                      href="#"
                      onClick={(e) => {
                        e.preventDefault()
                        setQuery(q.query)
                      }}
                    >
                      {q.query}
                    </a>
                  </td>
                  <td className="num">{q.runs}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <button className="small" style={{ marginTop: '0.5rem' }} onClick={seen.reload}>
            refresh
          </button>
        </div>

        <div className="card">
          <div className="row">
            <label className="field grow">
              Question
              <input type="text" value={query} onChange={(e) => setQuery(e.target.value)} />
            </label>
            <label className="field">
              Config hash (optional)
              <input
                type="text"
                value={hash}
                onChange={(e) => setHash(e.target.value.trim())}
                placeholder="all configs"
              />
            </label>
          </div>
          <ErrorBox message={report.error} />
          {r && r.n_runs === 0 && (
            <p className="small muted" style={{ marginTop: '0.75rem' }}>
              No runs stored for this question.
            </p>
          )}
          {r && r.n_runs > 0 && (
            <>
              <div className="tiles" style={{ marginTop: '1rem' }}>
                <Tile label="Runs" value={r.n_runs} hint={`${r.n} candidates, k = ${r.k}`} />
                <Tile
                  label="EE-D normalised"
                  value={pct(r.ee_d_norm, 1)}
                  hint="context exposure disparity"
                />
                <Tile
                  label="EAE-D normalised"
                  value={pct(r.eae_d_norm, 1)}
                  hint="citation exposure disparity"
                />
                <Tile label="EAR" value={pct(r.ear, 1)} hint="context slots actually cited" />
              </div>
              <div className="legend">
                <span>
                  <span className="swatch" style={{ background: 'var(--series-1)' }} />
                  reached context
                </span>
                <span>
                  <span className="swatch" style={{ background: 'var(--series-2)' }} />
                  cited
                </span>
              </div>
              <BarList
                rows={r.providers.map((p) => ({
                  key: p.provider,
                  name: p.provider,
                  a: p.exposure,
                  b: p.attributed_exposure,
                }))}
                names={['reached context', 'cited']}
              />
            </>
          )}
        </div>
      </div>
    </>
  )
}
