import { useEffect, useState } from 'react'
import { api } from '../api'
import type { ExperimentCreate, ExperimentStatus, ExperimentSummary, GateName } from '../api/types'
import { LineChart } from '../charts/LineChart'
import { ErrorBox } from '../components/ErrorBox'
import { Gate } from '../components/Gate'
import { Tile } from '../components/Tile'
import { num, shortDate, signed } from '../lib/format'
import { useAsync } from '../lib/useAsync'

const GATES: [GateName, string][] = [
  ['ee_d_lower', 'EE-D lower than baseline (Holm p < 0.05)'],
  ['ee_r_retained', 'EE-R retained (CI lower bound > −0.05)'],
  ['eu_non_inferior', 'EU non-inferior within margin'],
  ['eae_d_lower', 'EAE-D lower than baseline (Holm p < 0.05)'],
]

const MEANS = [
  'ee_d_norm',
  'ee_r_norm',
  'gini',
  'distinct_providers',
  'eu',
  'ear',
  'eae_d_norm',
  'nli_faithfulness',
  'completeness',
  'conciseness',
  'verifiability',
]

export function ExperimentsPage() {
  const list = useAsync(() => api.experiments(), [])
  const [selected, setSelected] = useState<string | null>(null)
  const active = list.data?.some((e) => e.status === 'running' || e.status === 'pending')

  useEffect(() => {
    if (!active) return
    const t = setInterval(list.reload, 3000)
    return () => clearInterval(t)
  }, [active, list.reload])

  return (
    <>
      <div className="page-head">
        <h1>Experiments</h1>
        <p>
          Repeated-query experiments over the evaluation query set. Each configuration is scored on
          every query, then compared with the baseline using paired Wilcoxon tests, bootstrap
          confidence intervals and the four validation gates. The recommended alpha is the smallest
          one that passes every applicable gate.
        </p>
      </div>

      <div className="grid two" style={{ gridTemplateColumns: 'minmax(300px, 1fr) 2fr' }}>
        <div>
          <CreateForm onCreated={list.reload} />
          <div className="card">
            <h3>Experiments</h3>
            <ErrorBox message={list.error} />
            {list.data?.length === 0 && <p className="small muted">None yet.</p>}
            <table>
              <tbody>
                {list.data?.map((e) => (
                  <tr key={e.id}>
                    <td>
                      <a
                        href="#"
                        onClick={(ev) => {
                          ev.preventDefault()
                          setSelected(e.id)
                        }}
                      >
                        {e.name}
                      </a>
                      <div className="small muted">{shortDate(e.created_at)}</div>
                    </td>
                    <td className="num">
                      <span className={'badge ' + e.status}>{e.status}</span>
                      <div className="small muted">
                        {e.done_queries}/{e.total_queries}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div>{selected && <Summary id={selected} />}</div>
      </div>
    </>
  )
}

function CreateForm({ onCreated }: { onCreated: () => void }) {
  const [form, setForm] = useState<ExperimentCreate>({
    name: 'alpha sweep',
    config_file: 'alpha_sweep',
    n_rank_samples: 100,
    n_gen: 0,
    generate: false,
  })
  const [queries, setQueries] = useState('')
  const [token, setToken] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const set = <K extends keyof ExperimentCreate>(k: K, v: ExperimentCreate[K]) =>
    setForm({ ...form, [k]: v })

  const submit = async () => {
    setBusy(true)
    setError(null)
    const lines = queries
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)
    try {
      await api.createExperiment({ ...form, queries: lines.length ? lines : undefined }, token)
      onCreated()
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card">
      <h3>Start an experiment</h3>
      <ErrorBox message={error} />
      <label className="field">
        Name
        <input type="text" value={form.name} onChange={(e) => set('name', e.target.value)} />
      </label>
      <div className="row" style={{ marginTop: '0.5rem' }}>
        <label className="field">
          Grid
          <select value={form.config_file} onChange={(e) => set('config_file', e.target.value)}>
            <option value="alpha_sweep">alpha_sweep (baseline + alpha 0,1,2,4,8)</option>
            <option value="full">full (sensitivity grid)</option>
          </select>
        </label>
        <label className="field">
          Rank samples
          <input
            type="number"
            min={10}
            max={1000}
            value={form.n_rank_samples}
            onChange={(e) => set('n_rank_samples', Number(e.target.value))}
          />
        </label>
      </div>
      <div className="row" style={{ marginTop: '0.5rem' }}>
        <label className="field inline fixed">
          <input
            type="checkbox"
            checked={form.generate}
            onChange={(e) => set('generate', e.target.checked)}
          />
          generate answers (EU, EAR, EAE-D)
        </label>
        <label className="field">
          Answers per config and query
          <input
            type="number"
            min={0}
            max={20}
            value={form.n_gen}
            disabled={!form.generate}
            onChange={(e) => set('n_gen', Number(e.target.value))}
          />
        </label>
      </div>
      <label className="field" style={{ marginTop: '0.5rem' }}>
        Queries, one per line (empty = the 30 default queries)
        <textarea value={queries} onChange={(e) => setQueries(e.target.value)} />
      </label>
      <label className="field" style={{ marginTop: '0.5rem' }}>
        Admin token (if the API requires one)
        <input type="text" value={token} onChange={(e) => setToken(e.target.value)} />
      </label>
      <button
        className="primary"
        style={{ marginTop: '0.75rem' }}
        onClick={submit}
        disabled={busy || !form.name.trim()}
      >
        Start
      </button>
    </div>
  )
}

function Summary({ id }: { id: string }) {
  const [margin, setMargin] = useState(0.3)
  const status = useAsync(() => api.experiment(id), [id])
  const summary = useAsync(() => api.summary(id, margin), [id, margin])
  const running = status.data?.status === 'running' || status.data?.status === 'pending'
  const reloadStatus = status.reload
  const reloadSummary = summary.reload

  useEffect(() => {
    if (!running) return
    const t = setInterval(() => {
      reloadStatus()
      reloadSummary()
    }, 3000)
    return () => clearInterval(t)
  }, [running, reloadStatus, reloadSummary])

  const s = summary.data
  return (
    <>
      {status.data && <StatusCard e={status.data} />}
      <ErrorBox message={summary.error} />
      {s && <SummaryCards s={s} margin={margin} setMargin={setMargin} />}
    </>
  )
}

function StatusCard({ e }: { e: ExperimentStatus }) {
  return (
    <div className="card">
      <h2>
        {e.name} <span className={'badge ' + e.status}>{e.status}</span>
      </h2>
      <dl className="kv">
        <dt>progress</dt>
        <dd>
          {e.done_queries} of {e.total_queries} queries
        </dd>
        <dt>rank samples</dt>
        <dd>{e.n_rank_samples}</dd>
        <dt>generation</dt>
        <dd>
          {e.generate ? `${e.n_gen} answers per config and query` : 'off (ranking metrics only)'}
        </dd>
        <dt>commit</dt>
        <dd className="mono">{e.git_commit}</dd>
        <dt>raw rows</dt>
        <dd>
          <a href={`/api/experiments/${e.id}/results`} target="_blank" rel="noreferrer">
            json
          </a>
        </dd>
      </dl>
      {e.error && <ErrorBox message={e.error} />}
    </div>
  )
}

function SummaryCards({
  s,
  margin,
  setMargin,
}: {
  s: ExperimentSummary
  margin: number
  setMargin: (m: number) => void
}) {
  const labels = Object.keys(s.configs)
  const metrics = MEANS.filter((m) => labels.some((l) => m in s.configs[l].means))
  const compared = labels.filter((l) => l in s.comparisons)
  const byAlpha = labels
    .filter((l) => s.configs[l].alpha != null)
    .sort((a, b) => (s.configs[a].alpha ?? 0) - (s.configs[b].alpha ?? 0))
  const ordered = [...byAlpha, ...('baseline' in s.configs ? ['baseline'] : [])]
  const chartLabels = ordered.map((l) =>
    l === 'baseline' ? 'baseline' : `α=${s.configs[l].alpha}`,
  )
  const line = (metric: string) => ordered.map((l) => s.configs[l].means[metric] ?? null)

  return (
    <>
      <div className="tiles">
        <Tile
          label="Recommended alpha"
          value={s.recommended_alpha == null ? 'none' : s.recommended_alpha}
          hint={s.reason}
        />
        <Tile
          label="Queries"
          value={Math.max(...labels.map((l) => s.configs[l].n_queries))}
          hint="paired per config"
        />
        <Tile
          label="EU margin"
          value={
            <input
              type="number"
              min={0}
              max={4}
              step={0.1}
              value={margin}
              onChange={(e) => setMargin(Number(e.target.value))}
              style={{ width: '5rem', fontSize: '1rem' }}
            />
          }
          hint="non-inferiority on the 1–5 scale"
        />
      </div>

      {byAlpha.length > 0 && (
        <div className="card">
          <h3>Means by configuration</h3>
          <LineChart
            labels={chartLabels}
            yLabel="mean over queries"
            series={[
              { name: 'EE-D norm', color: 'var(--series-1)', values: line('ee_d_norm') },
              { name: 'EE-R norm', color: 'var(--series-2)', values: line('ee_r_norm') },
              ...(metrics.includes('eae_d_norm')
                ? [{ name: 'EAE-D norm', color: 'var(--series-3)', values: line('eae_d_norm') }]
                : []),
            ]}
          />
        </div>
      )}

      <div className="card">
        <h3>Gates</h3>
        <div className="table-wrap">
          <table className="gates">
            <thead>
              <tr>
                <th>config</th>
                {GATES.map(([g, title]) => (
                  <th key={g} title={title}>
                    {g.replace(/_/g, ' ')}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {compared.map((l) => (
                <tr key={l}>
                  <td>
                    {l} <span className="muted small">α={s.configs[l].alpha}</span>
                  </td>
                  {GATES.map(([g]) => (
                    <td key={g}>
                      <Gate ok={s.gates[l]?.[g]} />
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3>Mean ± std over queries</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>config</th>
                {metrics.map((m) => (
                  <th key={m} className="num">
                    {m.replace(/_/g, ' ')}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {labels.map((l) => (
                <tr key={l}>
                  <td>{l}</td>
                  {metrics.map((m) => (
                    <td key={m} className="num">
                      {m in s.configs[l].means
                        ? `${num(s.configs[l].means[m])} ± ${num(s.configs[l].stds[m], 2)}`
                        : '–'}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="card">
        <h3>Paired comparison with the baseline</h3>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>config</th>
                <th>metric</th>
                <th className="num">mean diff</th>
                <th className="num">95% CI</th>
                <th className="num">p</th>
                <th className="num">p Holm</th>
                <th className="num">n</th>
              </tr>
            </thead>
            <tbody>
              {compared.flatMap((l) =>
                Object.entries(s.comparisons[l]).map(([metric, c]) => (
                  <tr key={l + metric}>
                    <td>{l}</td>
                    <td>{metric.replace(/_/g, ' ')}</td>
                    <td className="num">{signed(c.mean_diff)}</td>
                    <td className="num">
                      [{signed(c.ci95[0])}, {signed(c.ci95[1])}]
                    </td>
                    <td className="num">{num(c.p, 4)}</td>
                    <td className="num">{c.p_holm == null ? '–' : num(c.p_holm, 4)}</td>
                    <td className="num">{c.n}</td>
                  </tr>
                )),
              )}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )
}
