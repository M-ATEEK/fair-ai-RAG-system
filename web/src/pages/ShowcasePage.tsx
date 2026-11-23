import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../api'
import type { AskResponse, ConfigOverride, RankPreview, RankedRow, RunQuality } from '../api/types'
import { tooltipStyle } from '../charts/theme'
import {
  ConfigForm,
  defaultSettings,
  toOverride,
  type RankSettings,
} from '../components/ConfigForm'
import { ErrorBox } from '../components/ErrorBox'
import '../showcase.css'

const DEFAULT_ROUNDS = 30
const TICK_MS = 650
const EXTRA_ROWS = 3
const EXAMPLES = [
  'social media and mental health',
  'What is ADHD?',
  'effects of sleep on memory',
  'misinformation and public health',
]

interface Round {
  n: number
  seed: number
  base: RankPreview
  fair: RankPreview
}

const used = (p: RankPreview) => p.ranked.filter((r) => r.in_context).map((r) => r.id)

function title(r: { title: string; document_id: number }) {
  const t = r.title?.trim() ?? ''
  if (!t || /\.(txt|pdf)$/i.test(t) || /^\d+$/.test(t)) return `Research paper #${r.document_id}`
  return t.replace(/^RETRACTED:\s*/i, '')
}

/* ---------- animated ranked list (FLIP) ---------- */

function RankList({
  rows,
  k,
  showMoves,
  rankOf,
}: {
  rows: RankedRow[]
  k: number
  showMoves: boolean
  rankOf: (id: string, fallback: number) => number
}) {
  const refs = useRef(new Map<string, HTMLLIElement>())
  const last = useRef(new Map<string, number>())

  useLayoutEffect(() => {
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const next = new Map<string, number>()
    refs.current.forEach((el, id) => {
      const top = el.offsetTop
      next.set(id, top)
      const prev = last.current.get(id)
      if (still) return
      if (prev === undefined) {
        el.animate(
          [
            { opacity: 0, transform: 'translateX(-12px)' },
            { opacity: 1, transform: 'none' },
          ],
          {
            duration: 380,
            easing: 'ease-out',
          },
        )
      } else if (prev !== top) {
        el.animate([{ transform: `translateY(${prev - top}px)` }, { transform: 'none' }], {
          duration: 420,
          easing: 'cubic-bezier(.2,.8,.2,1)',
        })
      }
    })
    last.current = next
  }, [rows])

  return (
    <ol className="sc-list">
      {rows.map((r, i) => (
        <li
          key={r.id}
          ref={(el) => {
            if (el) refs.current.set(r.id, el)
            else refs.current.delete(r.id)
          }}
          className={`sc-row${i < k ? ' is-read' : ''}${i === k - 1 ? ' is-last-read' : ''}`}
        >
          <span className="sc-pos">{i + 1}</span>
          <span className="sc-title" title={title(r)}>
            {title(r)}
          </span>
          {showMoves && rankOf(r.id, r.original_rank) > k && i < k ? (
            <span className="sc-move">up from #{rankOf(r.id, r.original_rank)}</span>
          ) : (
            <span className="sc-rel">#{rankOf(r.id, r.original_rank)} in relevance</span>
          )}
          {i === k - 1 && <span className="sc-cut">Reads the sources above this line</span>}
        </li>
      ))}
    </ol>
  )
}

/* ---------- heat grid of the whole pool ---------- */

function Heat({
  pool,
  counts,
  rounds,
}: {
  pool: RankedRow[]
  counts: Map<string, number>
  rounds: number
}) {
  return (
    <div className="sc-heat" role="img" aria-label="How often each source was used">
      {pool.map((r) => {
        const c = counts.get(r.id) ?? 0
        const v = rounds ? c / rounds : 0
        return (
          <span
            key={r.id}
            className="sc-cell"
            style={{ opacity: c ? 0.25 + 0.75 * v : 1, background: c ? 'var(--sc-c)' : undefined }}
            title={`${title(r)}: used in ${c} of ${rounds} answers`}
          />
        )
      })}
    </div>
  )
}

/* ---------- page ---------- */

export function ShowcasePage() {
  const [question, setQuestion] = useState(EXAMPLES[0])
  const [rounds, setRounds] = useState<Round[]>([])
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const baseSeed = useRef(Math.floor(Math.random() * 1e6))
  const asked = useRef(question)

  // settings: applied to the Fair-RAG side; top k / unit / provider are shared with the baseline
  const [settings, setSettings] = useState<RankSettings>(defaultSettings)
  const [roundsWanted, setRoundsWanted] = useState(DEFAULT_ROUNDS)
  const [draft, setDraft] = useState({ settings: defaultSettings, rounds: DEFAULT_ROUNDS })
  const dialog = useRef<HTMLDialogElement>(null)
  const active = useRef({ settings: defaultSettings, rounds: DEFAULT_ROUNDS })
  const shared = (s: RankSettings): ConfigOverride => ({
    top_k: s.topK,
    candidate_unit: s.candidateUnit,
    provider_key: s.providerKey,
  })
  const openSettings = () => {
    setDraft({ settings, rounds: roundsWanted })
    dialog.current?.showModal()
  }
  const applySettings = () => {
    setSettings(draft.settings)
    setRoundsWanted(draft.rounds)
    dialog.current?.close()
  }
  const customised =
    JSON.stringify(settings) !== JSON.stringify(defaultSettings) || roundsWanted !== DEFAULT_ROUNDS

  // live loop
  useEffect(() => {
    if (!running) return
    if (rounds.length >= active.current.rounds) {
      setRunning(false)
      return
    }
    let cancelled = false
    const n = rounds.length + 1
    const seed = baseSeed.current + n
    const t = setTimeout(
      async () => {
        try {
          const [base, fair] = await Promise.all([
            api.preview({
              message: asked.current,
              preset: 'baseline',
              n_samples: 1,
              config: shared(active.current.settings),
            }),
            api.preview({
              message: asked.current,
              preset: active.current.settings.preset,
              n_samples: 1,
              config: { ...toOverride(active.current.settings), seed },
            }),
          ])
          if (!cancelled) setRounds((r) => [...r, { n, seed, base, fair }])
        } catch (e) {
          if (!cancelled) {
            setError(e instanceof Error ? e.message : String(e))
            setRunning(false)
          }
        }
      },
      rounds.length ? TICK_MS : 0,
    )
    return () => {
      cancelled = true
      clearTimeout(t)
    }
  }, [running, rounds.length])

  const start = (q = question) => {
    asked.current = q.trim()
    active.current = { settings, rounds: roundsWanted }
    const fixed = settings.seed.trim()
    baseSeed.current = fixed !== '' ? Number(fixed) : Math.floor(Math.random() * 1e6)
    setError(null)
    setRounds([])
    setAnswers(null)
    setRunning(true)
  }

  const latest = rounds[rounds.length - 1]
  const k = latest?.base.config.top_k ?? 5
  const pool = useMemo(
    () => (latest ? [...latest.base.ranked].sort((a, b) => a.original_rank - b.original_rank) : []),
    [latest],
  )

  // relevance position within the de-duplicated pool, 1..n
  const rank = useMemo(() => new Map(pool.map((r, i) => [r.id, i + 1])), [pool])
  const rankOf = (id: string, fallback: number) => rank.get(id) ?? fallback

  const stats = useMemo(() => {
    const cb = new Map<string, number>()
    const cf = new Map<string, number>()
    const series: { ask: number; standard: number; fair: number }[] = []
    for (const r of rounds) {
      used(r.base).forEach((id) => cb.set(id, (cb.get(id) ?? 0) + 1))
      used(r.fair).forEach((id) => cf.set(id, (cf.get(id) ?? 0) + 1))
      series.push({ ask: r.n, standard: cb.size, fair: cf.size })
    }
    const top5 = (m: Map<string, number>) => {
      const total = [...m.values()].reduce((a, b) => a + b, 0)
      const top = [...m.values()]
        .sort((a, b) => b - a)
        .slice(0, k)
        .reduce((a, b) => a + b, 0)
      return total ? top / total : 0
    }
    return { cb, cf, series, topBase: top5(cb), topFair: top5(cf) }
  }, [rounds, k])

  const bars = useMemo(
    () =>
      pool.slice(0, 15).map((r) => ({
        name: `#${rank.get(r.id)}`,
        full: title(r),
        standard: stats.cb.get(r.id) ?? 0,
        fair: stats.cf.get(r.id) ?? 0,
      })),
    [pool, stats, rank],
  )

  const closeness = useMemo(() => {
    if (pool.length < 15) return null
    const hi = pool[0].score
    const lo = pool[14].score
    return { n: 15, pct: ((hi - lo) / hi) * 100 }
  }, [pool])

  /* answers */
  type Side = { ask: AskResponse; quality: RunQuality | null; qError?: string }
  const [answers, setAnswers] = useState<{
    base?: Side
    fair?: Side
    busy: boolean
    error?: string
  } | null>(null)
  const generate = async () => {
    setAnswers({ busy: true })
    try {
      const body = { message: asked.current, use_rag: true, max_tokens: 1000, temperature: 0.7 }
      const [b, f] = await Promise.all([
        api.ask({ ...body, preset: 'baseline', config: shared(active.current.settings) }),
        api.ask({
          ...body,
          preset: active.current.settings.preset,
          config: {
            ...toOverride(active.current.settings),
            ...(latest ? { seed: latest.seed } : {}),
          },
        }),
      ])
      setAnswers({ base: { ask: b, quality: null }, fair: { ask: f, quality: null }, busy: true })
      const score = (id: string) =>
        api.quality(id).then(
          (q) => ({ quality: q }),
          (e: unknown) => ({ quality: null, qError: e instanceof Error ? e.message : String(e) }),
        )
      const [qb, qf] = await Promise.all([score(b.run_id), score(f.run_id)])
      setAnswers({ base: { ask: b, ...qb }, fair: { ask: f, ...qf }, busy: false })
    } catch (e) {
      setAnswers({ busy: false, error: e instanceof Error ? e.message : String(e) })
    }
  }

  const total = active.current.rounds
  const done = rounds.length >= total

  return (
    <div className="sc">
      {/* hero */}
      <section className="sc-hero">
        <p className="sc-kicker">Fair search</p>
        <h1>Every relevant source deserves a fair chance to be heard.</h1>
        <form
          className="sc-ask"
          onSubmit={(e) => {
            e.preventDefault()
            if (question.trim()) start()
          }}
        >
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Type a question…"
            aria-label="Question"
          />
          <button
            type="button"
            className={`sc-gear${customised ? ' is-on' : ''}`}
            onClick={openSettings}
            disabled={running}
            aria-label="Settings"
            title="Settings"
          >
            <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
              <path
                fill="currentColor"
                d="M19.14 12.94a7.07 7.07 0 0 0 0-1.88l2.03-1.58a.5.5 0 0 0 .12-.64l-1.92-3.32a.5.5 0 0 0-.6-.22l-2.39.96a7.03 7.03 0 0 0-1.63-.94l-.36-2.54A.5.5 0 0 0 13.9 2.4h-3.84a.5.5 0 0 0-.49.42l-.36 2.54c-.59.24-1.13.56-1.63.94l-2.39-.96a.5.5 0 0 0-.6.22L2.67 8.88a.5.5 0 0 0 .12.64l2.03 1.58a7.07 7.07 0 0 0 0 1.88l-2.03 1.58a.5.5 0 0 0-.12.64l1.92 3.32c.13.22.39.3.6.22l2.39-.96c.5.38 1.04.7 1.63.94l.36 2.54c.04.24.25.42.49.42h3.84c.24 0 .45-.18.49-.42l.36-2.54c.59-.24 1.13-.56 1.63-.94l2.39.96c.22.08.47 0 .6-.22l1.92-3.32a.5.5 0 0 0-.12-.64l-2.03-1.58ZM12 15.6a3.6 3.6 0 1 1 0-7.2 3.6 3.6 0 0 1 0 7.2Z"
              />
            </svg>
          </button>
          <button type="submit" disabled={running || !question.trim()}>
            {running ? 'Running…' : rounds.length ? 'Run again' : 'Start live demo'}
          </button>
        </form>
        <dialog ref={dialog} className="sc-dialog">
          <form
            method="dialog"
            onSubmit={(e) => {
              e.preventDefault()
              applySettings()
            }}
          >
            <h2>Settings</h2>
            <ConfigForm
              value={draft.settings}
              onChange={(next) => setDraft((d) => ({ ...d, settings: next }))}
            />
            <div className="row">
              <label className="field">
                Rounds
                <input
                  type="number"
                  min={5}
                  max={100}
                  value={draft.rounds}
                  onChange={(e) =>
                    setDraft((d) => ({
                      ...d,
                      rounds: Math.min(100, Math.max(5, Number(e.target.value) || DEFAULT_ROUNDS)),
                    }))
                  }
                />
              </label>
            </div>
            <div className="sc-dialog-actions">
              <button
                type="button"
                onClick={() => setDraft({ settings: defaultSettings, rounds: DEFAULT_ROUNDS })}
              >
                Reset
              </button>
              <span />
              <button type="button" onClick={() => dialog.current?.close()}>
                Cancel
              </button>
              <button type="submit" className="sc-primary">
                Apply
              </button>
            </div>
          </form>
        </dialog>
        <div className="sc-chips">
          {EXAMPLES.map((q) => (
            <button
              key={q}
              type="button"
              disabled={running}
              onClick={() => {
                setQuestion(q)
                start(q)
              }}
            >
              {q}
            </button>
          ))}
        </div>
        <ErrorBox message={error} />
      </section>

      {!latest && !running && (
        <section className="sc-how">
          <div>
            <b>1</b>
            <h3>Ask once, repeat {roundsWanted} times</h3>
            <p>We ask the same question again and again, the way many users would.</p>
          </div>
          <div>
            <b>2</b>
            <h3>Watch who gets heard</h3>
            <p>See which sources each approach uses, side by side, live.</p>
          </div>
          <div>
            <b>3</b>
            <h3>Compare and verify</h3>
            <p>Compare real answers and check every source behind them.</p>
          </div>
        </section>
      )}

      {running && !latest && (
        <p className="sc-loading">Searching the library of research papers…</p>
      )}

      {latest && (
        <>
          {/* progress */}
          <div className="sc-progress">
            <span>
              Question asked <b>{rounds.length}</b> of {total} times
            </span>
            <div className="sc-bar">
              <i style={{ width: `${(rounds.length / total) * 100}%` }} />
            </div>
            {running ? (
              <button type="button" onClick={() => setRunning(false)}>
                Pause
              </button>
            ) : (
              !done && (
                <button type="button" onClick={() => setRunning(true)}>
                  Resume
                </button>
              )
            )}
          </div>

          {closeness && (
            <p className="sc-callout">
              The top {closeness.n} sources for this question are within{' '}
              <b>{closeness.pct.toFixed(1)}%</b> of each other in relevance. They are almost equally
              good, so they should all get a turn.
            </p>
          )}

          {/* side by side */}
          <section className="sc-vs">
            <article className="sc-side sc-std">
              <header>
                <span className="sc-tag">Standard search</span>
                <h2>Same sources, every time</h2>
              </header>
              <div className="sc-nums">
                <div>
                  <strong>{stats.cb.size}</strong>
                  <span>different sources used</span>
                </div>
                <div>
                  <strong>{Math.round(stats.topBase * 100)}%</strong>
                  <span>of attention on just {k} sources</span>
                </div>
              </div>
              <RankList
                rows={latest.base.ranked.slice(0, k + EXTRA_ROWS)}
                k={k}
                showMoves={false}
                rankOf={rankOf}
              />
              <h3 className="sc-sub">Who got used, across the whole library</h3>
              <Heat pool={pool} counts={stats.cb} rounds={rounds.length} />
            </article>

            <article className="sc-side sc-fair">
              <header>
                <span className="sc-tag">Fair-RAG</span>
                <h2>Every relevant source gets a turn</h2>
              </header>
              <div className="sc-nums">
                <div>
                  <strong>{stats.cf.size}</strong>
                  <span>different sources used</span>
                </div>
                <div>
                  <strong>{Math.round(stats.topFair * 100)}%</strong>
                  <span>of attention on its {k} most-used sources</span>
                </div>
              </div>
              <RankList
                rows={latest.fair.ranked.slice(0, k + EXTRA_ROWS)}
                k={k}
                showMoves
                rankOf={rankOf}
              />
              <h3 className="sc-sub">Who got used, across the whole library</h3>
              <Heat pool={pool} counts={stats.cf} rounds={rounds.length} />
            </article>
          </section>
          <p className="sc-foot">
            Squares are sources ordered from most to least relevant. Darker means used in more
            answers.
          </p>

          {/* charts */}
          <section className="sc-charts">
            <div className="sc-card">
              <h2>More voices with every question</h2>
              <p>Number of different sources used so far.</p>
              <ResponsiveContainer width="100%" height={240}>
                <LineChart data={stats.series} margin={{ top: 8, right: 12, bottom: 0, left: -16 }}>
                  <CartesianGrid stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="ask" tick={tooltipStyle.tick} />
                  <YAxis allowDecimals={false} tick={tooltipStyle.tick} />
                  <Tooltip
                    contentStyle={tooltipStyle.content}
                    labelStyle={tooltipStyle.label}
                    labelFormatter={(v) => `After ${v} questions`}
                  />
                  <Legend />
                  <Line
                    dataKey="standard"
                    name="Standard search"
                    stroke="var(--sc-std)"
                    strokeWidth={2.5}
                    dot={false}
                    isAnimationActive={false}
                  />
                  <Line
                    dataKey="fair"
                    name="Fair-RAG"
                    stroke="var(--sc-fair)"
                    strokeWidth={2.5}
                    dot={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
            <div className="sc-card">
              <h2>Attention shared, not hoarded</h2>
              <p>How many answers used each of the 15 most relevant sources.</p>
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={bars} margin={{ top: 8, right: 12, bottom: 0, left: -16 }}>
                  <CartesianGrid stroke="var(--border)" vertical={false} />
                  <XAxis dataKey="name" tick={tooltipStyle.tick} interval={0} />
                  <YAxis allowDecimals={false} tick={tooltipStyle.tick} />
                  <Tooltip
                    contentStyle={tooltipStyle.content}
                    labelStyle={tooltipStyle.label}
                    labelFormatter={(_, p) => (p?.[0]?.payload?.full as string) ?? ''}
                  />
                  <Legend />
                  <Bar
                    dataKey="standard"
                    name="Standard search"
                    fill="var(--sc-std)"
                    isAnimationActive={false}
                  />
                  <Bar
                    dataKey="fair"
                    name="Fair-RAG"
                    fill="var(--sc-fair)"
                    isAnimationActive={false}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>

          {/* answers */}
          <section className="sc-card sc-answers">
            <h2>Does fairness cost quality? See for yourself.</h2>
            <p>
              Both approaches write a real answer to “{asked.current}”. An independent reviewer then
              scores each one.
            </p>
            {!answers && (
              <button type="button" className="sc-primary" onClick={generate} disabled={running}>
                Write both answers
              </button>
            )}
            {answers?.busy && !answers.base && <p className="sc-loading">Writing both answers…</p>}
            <ErrorBox message={answers?.error ?? null} />
            {answers?.base && answers.fair && (
              <div className="sc-vs">
                {(
                  [
                    ['Standard search', answers.base, 'sc-std'],
                    ['Fair-RAG', answers.fair, 'sc-fair'],
                  ] as const
                ).map(([name, side, cls]) => (
                  <article key={name} className={`sc-side ${cls}`}>
                    <header>
                      <span className="sc-tag">{name}</span>
                    </header>
                    <p className="sc-answer">{side.ask.answer}</p>
                    <div className="sc-q">
                      {side.quality ? (
                        <>
                          <Score label="Answers the question" v={side.quality.completeness} />
                          <Score label="Stays on topic" v={side.quality.conciseness} />
                          <Score label="Backed by sources" v={side.quality.verifiability} />
                        </>
                      ) : side.qError ? (
                        <span className="sc-muted">Review unavailable: {side.qError}</span>
                      ) : (
                        <span className="sc-muted">Reviewing…</span>
                      )}
                    </div>
                    <details>
                      <summary>Sources used ({side.ask.context_ids.length})</summary>
                      <ul>
                        {side.ask.sources
                          .filter((s) => s.status !== 'cut')
                          .sort((a, b) => (a.context_index ?? 0) - (b.context_index ?? 0))
                          .map((s) => (
                            <li key={s.id}>
                              [{s.context_index}] {title(s)}{' '}
                              <span className="sc-muted">
                                (#{rankOf(s.id, s.original_rank)} in relevance)
                              </span>
                            </li>
                          ))}
                      </ul>
                    </details>
                    <Link className="sc-link" to={`/runs/${side.ask.run_id}`}>
                      Full audit trail →
                    </Link>
                  </article>
                ))}
              </div>
            )}
            {answers?.base && (
              <p className="sc-foot">
                One example answer each. Run more questions to see the pattern hold.
              </p>
            )}
          </section>
        </>
      )}

      {/* value */}
      <section className="sc-why">
        <div>
          <h3>Fair to every source</h3>
          <p>Sources that are about equally relevant get about equal attention.</p>
        </div>
        <div>
          <h3>Quality kept</h3>
          <p>More relevant sources still appear more often.</p>
        </div>
      </section>
    </div>
  )
}

function Score({ label, v }: { label: string; v: number }) {
  return (
    <div className="sc-score">
      <span>{label}</span>
      <div className="sc-bar">
        <i style={{ width: `${Math.round(v * 100)}%` }} />
      </div>
      <b>{Math.round(v * 100)}%</b>
    </div>
  )
}
