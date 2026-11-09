import { get, post, query, wsUrl } from './client'
import type {
  AskBody,
  AskResponse,
  ExperimentCreate,
  ExperimentStatus,
  ExperimentSummary,
  ExposureReport,
  Health,
  PreviewBody,
  QuerySeen,
  RankPreview,
  ResultRow,
  RunConfig,
  RunQuality,
  RunTrace,
  WsMessage,
} from './types'

export const api = {
  health: () => get<Health>('/health/detailed'),
  presets: () => get<Record<string, RunConfig>>('/config/presets'),
  ask: (body: AskBody) => post<AskResponse>('/ask', body),
  preview: (body: PreviewBody) => post<RankPreview>('/rank/preview', body),
  exposure: (q: string, configHash?: string, experimentId?: string) =>
    get<ExposureReport>(
      `/exposure?${query({ query: q, config_hash: configHash, experiment_id: experimentId })}`,
    ),
  queries: () => get<QuerySeen[]>('/exposure/queries'),
  run: (id: string) => get<RunTrace>(`/runs/${id}`),
  quality: (id: string) => post<RunQuality>(`/runs/${id}/quality`, {}),
  experiments: () => get<ExperimentStatus[]>('/experiments'),
  experiment: (id: string) => get<ExperimentStatus>(`/experiments/${id}`),
  results: (id: string) => get<ResultRow[]>(`/experiments/${id}/results`),
  summary: (id: string, margin: number) =>
    get<ExperimentSummary>(`/experiments/${id}/summary?${query({ margin })}`),
  createExperiment: (body: ExperimentCreate, token: string) =>
    post<ExperimentStatus>('/experiments', body, token ? { 'X-Admin-Token': token } : {}),
}

export interface StreamHandlers {
  onMessage: (msg: WsMessage) => void
  onClose: (reason?: string) => void
}

export function streamAsk(sessionId: string, frame: AskBody, handlers: StreamHandlers) {
  const socket = new WebSocket(wsUrl(sessionId))
  let finished = false

  socket.onopen = () => socket.send(JSON.stringify({ type: 'chat_message', ...frame }))
  socket.onmessage = (event) => {
    const msg = JSON.parse(event.data) as WsMessage
    handlers.onMessage(msg)
    if (msg.type === 'done' || msg.type === 'error') {
      finished = true
      socket.close()
    }
  }
  socket.onerror = () => handlers.onClose('websocket error')
  socket.onclose = () => {
    if (!finished) handlers.onClose('connection closed before the answer finished')
    else handlers.onClose()
  }

  return () => socket.close()
}
