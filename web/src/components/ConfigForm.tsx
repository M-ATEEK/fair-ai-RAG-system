import type { ConfigOverride, Preset } from '../api/types'

export interface RankSettings {
  preset: Preset
  alpha: number
  topK: number
  seed: string
  candidateUnit: 'chunk' | 'document'
  providerKey: 'document' | 'first_author' | 'venue'
}

export const defaultSettings: RankSettings = {
  preset: 'fair',
  alpha: 2,
  topK: 5,
  seed: '',
  candidateUnit: 'document',
  providerKey: 'document',
}

export function toOverride(s: RankSettings): ConfigOverride {
  const override: ConfigOverride = {
    top_k: s.topK,
    candidate_unit: s.candidateUnit,
    provider_key: s.providerKey,
  }
  // uniform means alpha 0 by definition; sending the slider value would turn it back into 'fair'
  if (s.preset === 'uniform') override.alpha = 0
  else if (s.preset !== 'baseline') override.alpha = s.alpha
  if (s.seed.trim() !== '') override.seed = Number(s.seed)
  return override
}

interface Props {
  value: RankSettings
  onChange: (next: RankSettings) => void
  compact?: boolean
}

export function ConfigForm({ value, onChange, compact }: Props) {
  const set = <K extends keyof RankSettings>(key: K, v: RankSettings[K]) =>
    onChange({ ...value, [key]: v })
  const stochastic = value.preset !== 'baseline'
  const alphaEditable = value.preset === 'fair'

  return (
    <div className="row">
      <label className="field">
        Strategy
        <select value={value.preset} onChange={(e) => set('preset', e.target.value as Preset)}>
          <option value="baseline">baseline (deterministic top-k)</option>
          <option value="fair">fair (Plackett-Luce)</option>
          <option value="uniform">uniform (alpha 0)</option>
        </select>
      </label>
      <label className="field">
        Alpha {value.preset === 'uniform' ? 0 : stochastic ? value.alpha : '–'}
        <input
          type="range"
          min={0}
          max={16}
          step={0.5}
          disabled={!alphaEditable}
          value={value.preset === 'uniform' ? 0 : value.alpha}
          onChange={(e) => set('alpha', Number(e.target.value))}
        />
        <span className="dial">
          <span>stochastic</span>
          <span>deterministic</span>
        </span>
      </label>
      <label className="field">
        Top k
        <input
          type="number"
          min={1}
          max={20}
          value={value.topK}
          onChange={(e) => set('topK', Number(e.target.value))}
        />
      </label>
      <label className="field">
        Seed
        <input
          type="text"
          placeholder="random"
          value={value.seed}
          onChange={(e) => set('seed', e.target.value)}
        />
      </label>
      {!compact && (
        <>
          <label className="field">
            Candidate unit
            <select
              value={value.candidateUnit}
              onChange={(e) =>
                set('candidateUnit', e.target.value as RankSettings['candidateUnit'])
              }
            >
              <option value="document">document</option>
              <option value="chunk">chunk</option>
            </select>
          </label>
          <label className="field">
            Provider
            <select
              value={value.providerKey}
              onChange={(e) => set('providerKey', e.target.value as RankSettings['providerKey'])}
            >
              <option value="document">paper</option>
              <option value="first_author">first author</option>
              <option value="venue">venue</option>
            </select>
          </label>
        </>
      )}
    </div>
  )
}
