import { Routes, Route } from 'react-router-dom'
import Layout   from './components/Layout.jsx'
import Scan     from './pages/Scan.jsx'
import Results  from './pages/Results.jsx'
import Diagrams from './pages/Diagrams.jsx'
import Tests    from './pages/Tests.jsx'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/"               element={<Scan />}    />
        <Route path="/scans/:scanId"  element={<Results />} />
        <Route path="/diagrams"       element={<Diagrams />} />
        <Route path="/tests"          element={<Tests />}   />
      </Route>
    </Routes>
  )
}
