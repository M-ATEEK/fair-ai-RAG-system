export type Preset = 'baseline' | 'fair' | 'uniform' | 'demo'

export interface RunConfig {
  pool_size: number
  dedup: 'off' | 'exact'
  candidate_unit: 'chunk' | 'document'
  provider_key: 'document' | 'first_author' | 'venue'
  strategy: 'deterministic' | 'plackett_luce'
  alpha: number
  score_norm: 'minmax_1_2' | 'minmax_0_1' | 'zscore'
  seed: number | null
  top_k: number
  model: string
  temperature: number
  max_tokens: number
  prompt_variant: 'teacher' | 'cite_if_used'
  attribution: 'citations' | 'nli'
}

export type ConfigOverride = Partial<RunConfig>

export type SourceStatus = 'cited' | 'in_context' | 'cut'

export interface Source {
  id: string
  document_id: number
  title: string
  authors: string[]
  year: number | null
  venue: string | null
  provider: string
  score: number
  original_rank: number
  fair_rank: number
  context_index: number | null
  status: SourceStatus
  entailed: boolean | null
  text: string | null
  snippet: string
}

export interface Sentence {
  text: string
  citations: number[]
}

export interface Timings {
  retrieve_ms: number
  rank_ms: number
  attribute_ms: number
  total_ms: number
}

export interface AskBody {
  message: string
  use_rag: boolean
  max_tokens: number
  temperature: number
  session_id?: string
  preset?: Preset
  config?: ConfigOverride
}

export interface AskResponse {
  run_id: string
  answer: string
  citations: number[]
  sentences: Sentence[]
  sources: Source[]
  context_ids: string[]
  config: RunConfig
  config_hash: string
  seed: number | null
  from_snapshot: boolean
  timings: Timings
}

export interface PreviewBody {
  message: string
  preset?: Preset
  config?: ConfigOverride
  n_samples: number
}

export interface RankedRow {
  id: string
  document_id: number
  title: string
  provider: string
  score: number
  original_rank: number
  fair_rank: number
  in_context: boolean
  inclusion_rate: number
}

export interface RankMetrics {
  n: number
  k: number
  n_samples: number
  ee_d: number
  ee_d_norm: number
  ee_d_bounds: [number, number]
  ee_r: number | null
  ee_r_norm: number | null
  distinct_providers_exposed: number
  gini: number
  top_providers: { provider: string; exposure: number }[]
}

export interface RankPreview {
  query: string
  config: RunConfig
  config_hash: string
  seed: number | null
  rank_ms: number
  from_snapshot: boolean
  ranked: RankedRow[]
  metrics: RankMetrics
}

export interface ProviderExposure {
  provider: string
  runs_in_context: number
  runs_cited: number
  exposure: number
  attributed_exposure: number
}

export interface ExposureReport {
  query: string
  n_runs: number
  n?: number
  k?: number
  ee_d?: number
  ee_d_norm?: number
  ear?: number
  eae_d?: number
  eae_d_norm?: number
  fairness_gap?: number
  providers: ProviderExposure[]
}

export interface QuerySeen {
  query: string
  runs: number
}

export interface RunItem {
  candidate_id: string
  document_id: number
  chunk_id: string
  provider: string
  score: number
  original_rank: number
  fair_rank: number
  in_context: boolean
  cited: boolean
  entailed: boolean | null
}

export interface RunTrace {
  run_id: string
  created_at: string
  query: string
  session_id: string | null
  preset: string | null
  config: RunConfig
  config_hash: string
  seed: number | null
  answer: string
  model: string
  rank_ms: number
  total_ms: number
  from_snapshot: boolean
  source: string
  experiment_id: string | null
  items: RunItem[]
  quality: RunQuality | null
}

export interface ExperimentCreate {
  name: string
  queries?: string[]
  config_file: string
  n_rank_samples: number
  n_gen: number
  generate: boolean
}

export interface ExperimentStatus {
  id: string
  name: string
  status: 'pending' | 'running' | 'done' | 'partial' | 'failed'
  created_at: string
  finished_at: string | null
  done_queries: number
  total_queries: number
  n_rank_samples: number
  n_gen: number
  generate: boolean
  git_commit: string
  error: string | null
}

export interface ResultRow {
  query: string
  config_label: string
  config_hash: string
  metric: string
  value: number
}

export interface Comparison {
  mean_diff: number
  ci95: [number, number]
  p: number
  n: number
  p_holm?: number
}

export type GateName = 'ee_d_lower' | 'ee_r_retained' | 'eu_non_inferior' | 'eae_d_lower'

export interface ExperimentSummary {
  experiment_id: string
  name: string
  status: string
  margin: number
  git_commit: string
  configs: Record<
    string,
    {
      alpha: number | null
      n_queries: number
      means: Record<string, number>
      stds: Record<string, number>
    }
  >
  comparisons: Record<string, Record<string, Comparison>>
  gates: Record<string, Record<GateName, boolean | null>>
  recommended_alpha: number | null
  reason: string
}

export interface Health {
  status: string
  version: string
  git_commit: string
  upstream: string
  llm: string
  generator_model: string
  judge_model: string
  nli_enabled: boolean
  database: string
  rank_ms_p95: number | null
}

export type WsMessage =
  | { type: 'sources'; run_id: string; context_ids: string[]; sources: Source[] }
  | { type: 'token'; content: string }
  | ({ type: 'done' } & AskResponse)
  | { type: 'error'; detail: string }

export interface RunQuality {
  completeness: number
  conciseness: number
  verifiability: number
  n_sub_questions: number
  n_claims: number
  judge_model: string
}
