import { Routes, Route } from 'react-router-dom'
import Layout   from './components/Layout.jsx'
import Scan     from './pages/Scan.jsx'
import Results  from './pages/Results.jsx'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/"               element={<Scan />}    />
        <Route path="/scans/:scanId"  element={<Results />} />
      </Route>
    </Routes>
  )
}
