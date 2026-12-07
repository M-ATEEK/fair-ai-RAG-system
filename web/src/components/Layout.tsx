import { NavLink, Outlet } from 'react-router-dom'

const pages = [
  ['/why', 'Fair-RAG'],
  ['/', 'Ask'],
  // Technical pages stay reachable by URL (/ranking, /exposure, /experiments, /runs, /evidence)
  // but are hidden from the customer-facing menu.
]

export function Layout() {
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
        <div id="topbar-progress" className="topbar-progress" />
        <div id="topbar-actions" className="topbar-actions" />
      </header>
      <main>
        <Outlet />
      </main>
    </>
  )
}
