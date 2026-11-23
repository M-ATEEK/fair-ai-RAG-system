import { NavLink, Outlet } from 'react-router-dom'
import { api } from '../api'
import { useAsync } from '../lib/useAsync'

const pages = [
  ['/why', 'Why Fair-RAG'],
  ['/', 'Ask'],
  // Technical pages stay reachable by URL (/ranking, /exposure, /experiments, /runs, /evidence)
  // but are hidden from the customer-facing menu.
]

export function Layout() {
  const health = useAsync(() => api.health(), [])
  const h = health.data
  const status = health.error
    ? 'api unreachable'
    : h
      ? `${h.llm === 'ready' ? h.generator_model : 'no api key'} · upstream ${h.upstream}${h.nli_enabled ? ' · nli' : ''}`
      : '…'

  return (
    <>
      <header className="topbar">
        <NavLink to="/" className="brand">
          Fair-RAG
        </NavLink>
        <nav>
          {pages.map(([to, name]) => (
            <NavLink key={to} to={to} end={to === '/'}>
              {name}
            </NavLink>
          ))}
        </nav>
        <span className="status" title={h ? `commit ${h.git_commit}` : undefined}>
          {status}
        </span>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
