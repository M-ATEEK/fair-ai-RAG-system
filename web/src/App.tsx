import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { AskPage } from './pages/AskPage'
import { EvidencePage } from './pages/EvidencePage'
import { ExperimentsPage } from './pages/ExperimentsPage'
import { ExposurePage } from './pages/ExposurePage'
import { RankingPage } from './pages/RankingPage'
import { RunsPage } from './pages/RunsPage'
import { ShowcasePage } from './pages/ShowcasePage'

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<AskPage />} />
          <Route path="why" element={<ShowcasePage />} />
          <Route path="ranking" element={<RankingPage />} />
          <Route path="exposure" element={<ExposurePage />} />
          <Route path="experiments" element={<ExperimentsPage />} />
          <Route path="runs" element={<RunsPage />} />
          <Route path="runs/:id" element={<RunsPage />} />
          <Route path="evidence" element={<EvidencePage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
