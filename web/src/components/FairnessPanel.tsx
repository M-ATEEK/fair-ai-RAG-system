import { useEffect, useState } from 'react'
import { api } from '../api'
import type { ConfigOverride, ExposureReport, RankPreview } from '../api/types'
import { num, signed } from '../lib/format'
import { ConfigForm, toOverride, type RankSettings } from './ConfigForm'
import { Tile } from './Tile'

interface Props {
  question: string
  value: RankSettings
  onChange: (next: RankSettings) => void
  extra?: ConfigOverride
  refreshKey?: number
  compact?: boolean
}

export function FairnessPanel({ question, value, onChange, extra, refreshKey, compact }: Props) {
  const [preview, setPreview] = useState<RankPreview | null>(null)
  const [exposure, setExposure] = useState<ExposureReport | null>(null)
  const config = { ...toOverride(value), ...extra }
  const configKey = JSON.stringify([question, value.preset, config])

  useEffect(() => {
    if (!question.trim()) return
    const timer = setTimeout(() => {
      api
        .preview({ message: question, preset: value.preset, config, n_samples: 200 })
        .then(setPreview, () => setPreview(null))
    }, 400)
    return () => clearTimeout(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [configKey])

  const hash = preview?.config_hash
  useEffect(() => {
    if (!hash) return
    api.exposure(question, hash).then(setExposure, () => setExposure(null))
  }, [question, hash, refreshKey])

  const m = preview?.metrics
  const answered = exposure && exposure.n_runs > 0 ? exposure : null

  return (
    <div className="fairness-panel">
      <div>
        <h3>Fairness controls</h3>
        <ConfigForm value={value} onChange={onChange} compact={compact} />
      </div>
      <div className="fairness-metrics">
        <Tile
          label="Ranking fairness (EE-D)"
          value={m ? num(m.ee_d_norm) : '…'}
          hint={
            m
              ? `${m.distinct_providers_exposed} of ${m.n} papers reach the top ${m.k}`
              : '200 sampled rankings'
          }
        />
        <Tile
          label="Response fairness (EAE-D)"
          value={answered ? num(answered.eae_d_norm) : '–'}
          hint={
            answered
              ? `${answered.n_runs} answers, gap ${signed(answered.fairness_gap ?? 0)}`
              : 'ask to measure'
          }
        />
        <p className="small muted">
          0 means exposure is shared evenly, 1 means the same papers win every time. The gap is
          response minus retrieval disparity over the same answers.
        </p>
      </div>
    </div>
  )
}
