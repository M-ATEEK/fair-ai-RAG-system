import { useState } from 'react'
import { api } from '../api'
import type { ConfigOverride, RankPreview } from '../api/types'
import { LineChart } from '../charts/LineChart'
import { BarList } from '../components/BarList'
import { defaultSettings, toOverride, type RankSettings } from '../components/ConfigForm'
import { ErrorBox } from '../components/ErrorBox'
import { FairnessPanel } from '../components/FairnessPanel'
import { answerDefaults } from '../lib/defaults'
import { Tile } from '../components/Tile'
import { ms, num, pct } from '../lib/format'

const SWEEP = [0, 0.5, 1, 2, 4, 8, 16]

interface Sweep {
  labels: string[]
  eeD: number[]
  eeR: (number | null)[]
  gini: number[]
  distinct: number[]
}

export function RankingPage() {
  const [question, setQuestion] = useState('social media and mental health')
  const [settings, setSettings] = useState<RankSettings>(defaultSettings)
  const [samples, setSamples] = useState(200)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [baseline, setBaseline] = useState<RankPreview | null>(null)
  const [fair, setFair] = useState<RankPreview | null>(null)
  const [sweep, setSweep] = useState<Sweep | null>(null)

  const shared = (): ConfigOverride => {
    const o = toOverride(settings)
    return {
      top_k: o.top_k,
      candidate_unit: o.candidate_unit,
      provider_key: o.provider_key,
      seed: o.seed,
    }
  }

  const compare = async () => {
    setBusy(true)
    setError(null)
    try {
      const a = await api.preview({
        message: question,
        preset: 'baseline',
        config: shared(),
        n_samples: samples,
      })
      const b = await api.preview({
        message: question,
        preset: settings.preset,
        config: toOverride(settings),
        n_samples: samples,
      })
      setBaseline(a)
      setFair(b)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const runSweep = async () => {
    setBusy(true)
    setError(null)
    try {
      const out: Sweep = { labels: [], eeD: [], eeR: [], gini: [], distinct: [] }
      const configs: [string, ConfigOverride, 'baseline' | 'fair'][] = SWEEP.map((a) => [
        `α=${a}`,
        { ...shared(), alpha: a },
        'fair',
      ])
      configs.push(['top-k', shared(), 'baseline'])
      for (const [label, config, preset] of configs) {
        const r = await api.preview({ message: question, preset, config, n_samples: samples })
        out.labels.push(label)
        out.eeD.push(r.metrics.ee_d_norm)
        out.eeR.push(r.metrics.ee_r_norm)
        out.gini.push(r.metrics.gini)
        out.distinct.push(r.metrics.distinct_providers_exposed / r.metrics.n)
      }
      setSweep(out)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  const rows =
    baseline && fair
      ? baseline.ranked
          .slice()
          .sort((x, y) => x.original_rank - y.original_rank)
          .map((r) => {
            const other = fair.ranked.find((f) => f.id === r.id)
            return {
              key: r.id,
              name: `${r.original_rank}. ${r.title}`,
              a: r.inclusion_rate,
              b: other?.inclusion_rate ?? 0,
            }
          })
      : []

  const hasLabels = sweep?.eeR.some((v) => v != null)
  const fairName =
    fair?.config.strategy === 'deterministic' ? 'deterministic' : `alpha ${fair?.config.alpha}`

  return (
    <>
      <div className="page-head">
        <h1>Ranking</h1>
        <p>
          Rank without generating. The same pool from the search API is ranked by the deterministic
          top-k baseline and by the Plackett-Luce sampler, then {samples} rankings are drawn from
          each to estimate how often every paper reaches the context.
        </p>
      </div>

      <div className="card">
        <div className="row">
          <label className="field grow">
            Query
            <input type="text" value={question} onChange={(e) => setQuestion(e.target.value)} />
          </label>
          <label className="field">
            Samples
            <input
              type="number"
              min={10}
              max={1000}
              value={samples}
              onChange={(e) => setSamples(Number(e.target.value))}
            />
          </label>
        </div>
        <FairnessPanel
          question={question}
          value={settings}
          onChange={setSettings}
          extra={answerDefaults}
        />
        <div className="row" style={{ marginTop: '0.75rem' }}>
          <div className="fixed">
            <button className="primary" onClick={compare} disabled={busy || !question.trim()}>
              Compare with baseline
            </button>
          </div>
          <div className="fixed">
            <button onClick={runSweep} disabled={busy || !question.trim()}>
              Sweep alpha
            </button>
          </div>
          {busy && <span className="muted small">working…</span>}
        </div>
      </div>

      <ErrorBox message={error} />

      {baseline && fair && (
        <>
          <div className="grid two">
            <Metrics title="Baseline: deterministic top-k" r={baseline} />
            <Metrics
              title={
                fair.config.strategy === 'deterministic'
                  ? 'Deterministic'
                  : `Plackett-Luce, alpha ${fair.config.alpha}`
              }
              r={fair}
            />
          </div>

          <div className="card">
            <h2>Inclusion rate per paper, in search order</h2>
            <p className="small muted">
              Share of the {samples} sampled rankings in which the paper landed in the top{' '}
              {fair.config.top_k}. The baseline gives the first {fair.config.top_k} papers 100% and
              the rest nothing; the sampler keeps the order on average but lets lower-ranked papers
              in.
            </p>
            <div className="legend">
              <span>
                <span className="swatch" style={{ background: 'var(--series-1)' }} />
                baseline
              </span>
              <span>
                <span className="swatch" style={{ background: 'var(--series-2)' }} />
                {fairName}
              </span>
            </div>
            <BarList rows={rows} names={['baseline', fairName]} />
          </div>
        </>
      )}

      {sweep && (
        <div className="card">
          <h2>Alpha sweep</h2>
          <p className="small muted">
            Alpha 0 ranks uniformly at random; large alpha approaches the deterministic top-k on the
            right. EE-D is the exposure disparity (lower is fairer); the share of papers exposed
            shows how far the context reaches into the pool.
            {hasLabels
              ? ' EE-R uses the judge labels stored for this query: it should stay high while EE-D falls.'
              : ' EE-R appears once usefulness labels exist for this query (run an experiment).'}
          </p>
          <LineChart
            labels={sweep.labels}
            yLabel="normalised"
            series={[
              { name: 'EE-D (disparity)', color: 'var(--series-1)', values: sweep.eeD },
              { name: 'papers exposed / pool', color: 'var(--series-3)', values: sweep.distinct },
              ...(hasLabels
                ? [{ name: 'EE-R (relevance)', color: 'var(--series-2)', values: sweep.eeR }]
                : []),
            ]}
          />
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>config</th>
                  <th className="num">EE-D norm</th>
                  <th className="num">EE-R norm</th>
                  <th className="num">Gini over providers</th>
                  <th className="num">papers exposed</th>
                </tr>
              </thead>
              <tbody>
                {sweep.labels.map((l, i) => (
                  <tr key={l}>
                    <td>{l}</td>
                    <td className="num">{num(sweep.eeD[i])}</td>
                    <td className="num">{num(sweep.eeR[i])}</td>
                    <td className="num">{num(sweep.gini[i])}</td>
                    <td className="num">{pct(sweep.distinct[i])}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </>
  )
}

function Metrics({ title, r }: { title: string; r: RankPreview }) {
  const m = r.metrics
  return (
    <div className="card">
      <h3>{title}</h3>
      <div className="tiles" style={{ marginBottom: '0.5rem' }}>
        <Tile
          label="EE-D"
          value={num(m.ee_d, 2)}
          hint={`bounds ${num(m.ee_d_bounds[0], 2)} – ${num(m.ee_d_bounds[1], 2)}`}
        />
        <Tile label="EE-D normalised" value={num(m.ee_d_norm)} hint="0 even, 1 winner-takes-all" />
        <Tile
          label="EE-R normalised"
          value={m.ee_r_norm == null ? 'no labels' : num(m.ee_r_norm)}
          hint="exposure on useful papers"
        />
        <Tile
          label="Providers exposed"
          value={m.distinct_providers_exposed}
          hint={`of ${m.n}, Gini ${num(m.gini, 2)}`}
        />
        <Tile
          label="Rank time"
          value={ms(r.rank_ms)}
          hint={r.seed != null ? `seed ${r.seed}` : 'no seed'}
        />
      </div>
      <div className="small muted">
        config <span className="mono">{r.config_hash}</span>
        {r.from_snapshot ? ' · pool from snapshot' : ' · pool from search API'}
      </div>
    </div>
  )
}
