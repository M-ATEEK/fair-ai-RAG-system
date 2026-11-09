# Fair-RAG web

React front end for the Fair-RAG API. It is served by nginx from the `web` service in the root
`docker-compose.yml`, which also proxies `/api/` (including the WebSocket) to the API container.

Pages

- Ask: the course chat body through the fair layer, streamed, every source labelled cited / in
  context / cut, timing of each stage, and the exposure so far for this question and configuration.
- Ranking: baseline against Plackett-Luce on the same pool, inclusion rate per paper, EE-D / EE-R /
  Gini, and an alpha sweep.
- Exposure: per-provider exposure and attributed exposure from the run ledger.
- Experiments: start a repeated-query experiment, follow progress, read the gates, the paired
  statistics and the recommended alpha.
- Runs: audit trail of one answer.
- Evidence: where every requirement can be checked, metric definitions, backend status.

Development outside Docker needs Node 20:

```
npm install
npm run dev          # http://localhost:3000, proxies /api to http://localhost:8000
npm run lint
npm run build
```
