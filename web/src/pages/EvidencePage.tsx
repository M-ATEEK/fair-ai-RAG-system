import { Link } from 'react-router-dom'
import { api } from '../api'
import { ErrorBox } from '../components/ErrorBox'
import { ms } from '../lib/format'
import { useAsync } from '../lib/useAsync'

const requirements = [
  {
    id: 'R1',
    text: 'Exposure disparity (EE-D) is lower than the deterministic top-k baseline, significant in a paired test.',
    where: <Link to="/ranking">Ranking</Link>,
    how: 'Compare with baseline shows EE-D for both rankers on the same pool; the alpha sweep shows it falling as alpha decreases. Experiments give the paired Wilcoxon p-value with Holm correction and the bootstrap CI over the query set.',
  },
  {
    id: 'R2',
    text: 'Expected utility (EU) of the answers is non-inferior within a preset margin.',
    where: <Link to="/experiments">Experiments</Link>,
    how: 'Run with generation on. The judge model scores every answer 1–5; the summary tests the mean difference against the margin (default 0.3).',
  },
  {
    id: 'R3',
    text: 'Exposure on useful papers (EE-R) is retained.',
    where: <Link to="/experiments">Experiments</Link>,
    how: 'Usefulness labels from the judge define the target exposure. The gate passes when the CI lower bound of the EE-R difference is above −0.05.',
  },
  {
    id: 'R4',
    text: 'Every answer shows which sources were cited, in context but unused, and cut.',
    where: <Link to="/">Ask</Link>,
    how: 'Each source carries a status badge, the context index and, with NLI enabled, whether the answer is entailed by the passage. Citation markers in the answer jump to the source.',
  },
  {
    id: 'R5',
    text: 'Same configuration and seed reproduce the same ranking.',
    where: <Link to="/runs">Runs</Link>,
    how: 'Every run stores its config hash and seed. Enter the same seed twice on the Ranking page: the fair ranks and inclusion rates are identical.',
  },
  {
    id: 'R6',
    text: 'The fair layer adds under 50 ms at p95 and answers stream token by token.',
    where: <Link to="/">Ask</Link>,
    how: 'The timing tiles show the rank step separately. The health line below reports the p95 over the last 200 runs. Streaming uses the WebSocket route.',
  },
  {
    id: 'R7',
    text: 'Only two read endpoints of the course search API are ever called.',
    where: 'backend tests',
    how: 'The upstream client has exactly two methods, semantic search and document fetch, and a transport test fails on any other path. Pools are snapshotted so repeated experiments do not hit the API again.',
  },
]

const metrics = [
  [
    'EE-D',
    'Σ ε²: sum of squared expected exposure over candidates. Bounds k²/n (even) to k (winner takes all). Normalised to 0–1.',
  ],
  [
    'EE-R',
    '⟨ε, ε*⟩: expected exposure weighted by the target exposure, which is uniform over useful papers. Normalised by the k smallest and largest targets.',
  ],
  ['EU', 'Judge score 1–5 of the generated answer, averaged over answers.'],
  ['EAR', 'Share of context slots whose passage the answer actually cited.'],
  ['EAE-D', 'EE-D computed on attributed (cited) exposure instead of context exposure.'],
  [
    'Gini',
    'Gini coefficient of exposure over providers; 0 means every provider gets the same exposure.',
  ],
  [
    'α',
    'Plackett-Luce dial. Scores are normalised to [1, 2] and raised to α; sampling uses the Gumbel-max trick. α = 0 is uniform, large α approaches deterministic top-k.',
  ],
]

export function EvidencePage() {
  const health = useAsync(() => api.health(), [])
  const h = health.data
  const docs = `${location.protocol}//${location.hostname}:8000/docs`

  return (
    <>
      <div className="page-head">
        <h1>Evidence</h1>
        <p>
          Where each project requirement can be checked in this interface, and what the numbers
          mean. The metrics follow Kim and Diaz, ICTIR 2025, under the machine-user model: the LLM
          reads the top k passages and nothing else, so exposure is the probability of being in the
          top k.
        </p>
      </div>

      <div className="card">
        <h2>Requirements</h2>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>id</th>
                <th>requirement</th>
                <th>where</th>
                <th>how to verify</th>
              </tr>
            </thead>
            <tbody>
              {requirements.map((r) => (
                <tr key={r.id}>
                  <td>{r.id}</td>
                  <td>{r.text}</td>
                  <td>{r.where}</td>
                  <td>{r.how}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="grid two">
        <div className="card">
          <h2>Metrics</h2>
          <dl className="kv">
            {metrics.map(([name, text]) => (
              <div key={name} style={{ display: 'contents' }}>
                <dt>{name}</dt>
                <dd>{text}</dd>
              </div>
            ))}
          </dl>
        </div>

        <div className="card">
          <h2>Suggested walkthrough</h2>
          <ol className="steps">
            <li>
              Ask the course question with the baseline preset, then five more times: the same
              papers reach the context every time.
            </li>
            <li>
              Switch to fair, alpha 2, and repeat: the context changes between runs and the exposure
              bars spread over more papers.
            </li>
            <li>
              On Ranking, compare with baseline and sweep alpha to see EE-D fall while the papers
              exposed rise.
            </li>
            <li>
              Start an alpha sweep experiment over the 30 queries; the gates and the recommended
              alpha summarise the trade-off with statistics.
            </li>
            <li>
              Open any run id to see the seed and config hash, and reproduce the ranking with the
              same seed.
            </li>
          </ol>
        </div>
      </div>

      <div className="card">
        <h2>Backend</h2>
        <ErrorBox message={health.error} />
        {h && (
          <dl className="kv">
            <dt>version</dt>
            <dd>
              {h.version} <span className="mono muted">{h.git_commit}</span>
            </dd>
            <dt>search API</dt>
            <dd>{h.upstream}</dd>
            <dt>generator</dt>
            <dd>{h.llm === 'ready' ? `${h.generator_model}, judge ${h.judge_model}` : h.llm}</dd>
            <dt>NLI attribution</dt>
            <dd>{h.nli_enabled ? 'enabled' : 'disabled'}</dd>
            <dt>database</dt>
            <dd>{h.database}</dd>
            <dt>rank p95</dt>
            <dd>{h.rank_ms_p95 == null ? 'no runs yet' : ms(h.rank_ms_p95)}</dd>
            <dt>swagger</dt>
            <dd>
              <a href={docs} target="_blank" rel="noreferrer">
                {docs}
              </a>
            </dd>
          </dl>
        )}
      </div>
    </>
  )
}
