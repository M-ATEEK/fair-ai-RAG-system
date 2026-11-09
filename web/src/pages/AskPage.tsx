import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, streamAsk } from '../api'
import type { AskBody, AskResponse, ExposureReport, RunQuality, Source } from '../api/types'
import { Answer } from '../components/Answer'
import { BarList } from '../components/BarList'
import { defaultSettings, toOverride, type RankSettings } from '../components/ConfigForm'
import { ErrorBox } from '../components/ErrorBox'
import { FairnessPanel } from '../components/FairnessPanel'
import { QualityCard } from '../components/QualityCard'
import { SourceList } from '../components/SourceList'
import { Tile } from '../components/Tile'
import { ms, pct } from '../lib/format'
import { answerDefaults } from '../lib/defaults'
import { sessionId } from '../lib/session'

const COURSE_QUERY = 'social media and mental health'

export function AskPage() {
  const [question, setQuestion] = useState(COURSE_QUERY)
  const [useRag, setUseRag] = useState(true)
  const [maxTokens, setMaxTokens] = useState(answerDefaults.max_tokens)
  const [temperature, setTemperature] = useState(answerDefaults.temperature)
  const [stream, setStream] = useState(true)
  const [settings, setSettings] = useState<RankSettings>(defaultSettings)

  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [partial, setPartial] = useState('')
  const [sources, setSources] = useState<Source[]>([])
  const [result, setResult] = useState<AskResponse | null>(null)
  const [highlight, setHighlight] = useState<number | null>(null)
  const [exposure, setExposure] = useState<ExposureReport | null>(null)
  const [repeating, setRepeating] = useState(0)
  const [answers, setAnswers] = useState(0)
  const [quality, setQuality] = useState<RunQuality | null>(null)
  const [qualityError, setQualityError] = useState<string | null>(null)
  const cancel = useRef<(() => void) | null>(null)

  useEffect(() => () => cancel.current?.(), [])

  const body = (): AskBody => ({
    message: question,
    use_rag: useRag,
    max_tokens: maxTokens,
    temperature,
    session_id: sessionId(),
    preset: settings.preset,
    config: toOverride(settings),
  })

  const loadExposure = (q: string, hash: string) =>
    api.exposure(q, hash).then(setExposure, () => setExposure(null))

  const finish = (r: AskResponse) => {
    setResult(r)
    setSources(r.sources)
    setPartial(r.answer)
    setBusy(false)
    setAnswers((n) => n + 1)
    loadExposure(question, r.config_hash)
    if (r.sources.length > 0) {
      api.quality(r.run_id).then(setQuality, (e: Error) => setQualityError(e.message))
    }
  }

  const submit = () => {
    if (!question.trim() || busy) return
    setBusy(true)
    setError(null)
    setResult(null)
    setQuality(null)
    setQualityError(null)
    setPartial('')
    setSources([])
    setHighlight(null)
    if (!stream) {
      api.ask(body()).then(finish, (e: Error) => {
        setError(e.message)
        setBusy(false)
      })
      return
    }
    cancel.current = streamAsk(sessionId(), body(), {
      onMessage: (msg) => {
        if (msg.type === 'sources') setSources(msg.sources)
        else if (msg.type === 'token') setPartial((p) => p + msg.content)
        else if (msg.type === 'done') finish(msg)
        else setError(msg.detail)
      },
      onClose: (reason) => {
        if (reason) setError(reason)
        setBusy(false)
      },
    })
  }

  const repeat = async (times: number) => {
    if (!result) return
    setRepeating(times)
    setError(null)
    try {
      for (let i = 0; i < times; i++) {
        await api.ask(body())
        setRepeating(times - i - 1)
        setAnswers((n) => n + 1)
      }
      await loadExposure(question, result.config_hash)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setRepeating(0)
    }
  }

  const jump = (n: number) => {
    setHighlight(n)
    document.getElementById('source-' + n)?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }

  return (
    <>
      <div className="page-head">
        <h1>Ask</h1>
        <p>
          Same request body as the course chat API, answered through the fair ranking layer. Every
          retrieved paper comes back labelled cited, in context or cut, so you can see exactly what
          the model saw and what it used.
        </p>
      </div>

      <div className="card">
        <div className="row">
          <label className="field grow">
            Question
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault()
                  submit()
                }
              }}
            />
          </label>
        </div>
        <FairnessPanel
          question={question}
          value={settings}
          onChange={setSettings}
          extra={{ max_tokens: maxTokens, temperature }}
          refreshKey={answers}
          compact
        />
        <div className="row" style={{ marginTop: '0.75rem' }}>
          <label className="field">
            max_tokens
            <input
              type="number"
              min={50}
              max={4000}
              value={maxTokens}
              onChange={(e) => setMaxTokens(Number(e.target.value))}
            />
          </label>
          <label className="field">
            temperature
            <input
              type="number"
              min={0}
              max={2}
              step={0.1}
              value={temperature}
              onChange={(e) => setTemperature(Number(e.target.value))}
            />
          </label>
          <label className="field inline fixed">
            <input type="checkbox" checked={useRag} onChange={(e) => setUseRag(e.target.checked)} />
            use_rag
          </label>
          <label className="field inline fixed">
            <input type="checkbox" checked={stream} onChange={(e) => setStream(e.target.checked)} />
            stream tokens
          </label>
          <div className="fixed">
            <button className="primary" onClick={submit} disabled={busy || !question.trim()}>
              {busy ? 'Asking…' : 'Ask'}
            </button>
          </div>
        </div>
        <details style={{ marginTop: '0.5rem' }}>
          <summary>Request body</summary>
          <pre className="mono small">{JSON.stringify(body(), null, 2)}</pre>
        </details>
      </div>

      <ErrorBox message={error} />

      {(partial || busy) && (
        <div className="card">
          <h2>Answer</h2>
          <Answer text={partial} streaming={busy && stream} onCite={jump} />
          {result && (
            <div className="small muted">
              {result.citations.length} citations · {result.sentences.length} sentences · run{' '}
              <Link to={'/runs/' + result.run_id} className="mono">
                {result.run_id.slice(0, 8)}
              </Link>{' '}
              · config <span className="mono">{result.config_hash}</span>
              {result.seed != null && (
                <>
                  {' '}
                  · seed <span className="mono">{result.seed}</span>
                </>
              )}
              {result.from_snapshot && ' · pool from snapshot'}
            </div>
          )}
        </div>
      )}

      {result && (
        <div className="tiles">
          <Tile
            label="Retrieve"
            value={ms(result.timings.retrieve_ms)}
            hint="search API or snapshot"
          />
          <Tile
            label="Fair ranking"
            value={ms(result.timings.rank_ms)}
            hint="target p95 under 50 ms"
          />
          <Tile
            label="Attribution"
            value={ms(result.timings.attribute_ms)}
            hint={result.config.attribution}
          />
          <Tile label="Total" value={ms(result.timings.total_ms)} hint="including generation" />
          <Tile
            label="Candidates"
            value={result.sources.length}
            hint={`top k = ${result.config.top_k}`}
          />
        </div>
      )}

      {result && result.sources.length > 0 && (
        <QualityCard quality={quality} error={qualityError} />
      )}

      {sources.length > 0 && (
        <div className="card">
          <h2>Sources</h2>
          <SourceList sources={sources} highlight={highlight} />
        </div>
      )}

      {result && (
        <div className="card">
          <h2>Exposure for this question and configuration</h2>
          {exposure && exposure.n_runs > 0 ? (
            <>
              <p className="small muted">
                {exposure.n_runs} stored run{exposure.n_runs === 1 ? '' : 's'} with config{' '}
                <span className="mono">{result.config_hash}</span>. Exposure is the share of runs in
                which a paper reached the context; attributed exposure the share in which it was
                cited.
              </p>
              <div className="tiles">
                <Tile
                  label="EE-D (normalised)"
                  value={pct(exposure.ee_d_norm, 1)}
                  hint="0 = exposure spread evenly"
                />
                <Tile
                  label="EAE-D (normalised)"
                  value={pct(exposure.eae_d_norm, 1)}
                  hint="disparity of citations"
                />
                <Tile
                  label="EAR"
                  value={pct(exposure.ear, 1)}
                  hint="context slots that were cited"
                />
                <Tile
                  label="Papers seen"
                  value={exposure.providers.filter((p) => p.exposure > 0).length}
                  hint={`of ${exposure.n}`}
                />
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
                rows={exposure.providers
                  .filter((p) => p.exposure > 0)
                  .map((p) => ({
                    key: p.provider,
                    name: p.provider,
                    a: p.exposure,
                    b: p.attributed_exposure,
                  }))}
                names={['reached context', 'cited']}
              />
            </>
          ) : (
            <p className="small muted">No stored runs yet.</p>
          )}
          <div className="row" style={{ marginTop: '0.75rem' }}>
            <div className="fixed">
              <button onClick={() => repeat(5)} disabled={busy || repeating > 0}>
                {repeating > 0 ? `${repeating} left…` : 'Ask 5 more times'}
              </button>
            </div>
            <p className="small muted" style={{ margin: 0, alignSelf: 'center' }}>
              With the baseline the same k papers win every time. With Plackett-Luce the context
              changes between runs, and exposure spreads over more papers while the top ones stay
              most likely.
            </p>
          </div>
        </div>
      )}
    </>
  )
}
