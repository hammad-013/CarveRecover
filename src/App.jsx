import { Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext.jsx'
import { useAuth } from './context/useAuth.js'
import Layout  from './components/Layout.jsx'
import Landing from './pages/Landing.jsx'
import Learn   from './pages/Learn.jsx'
import Scan    from './pages/Scan.jsx'
import Results from './pages/Results.jsx'
import History from './pages/History.jsx'
import Account from './pages/Account.jsx'
import Login   from './pages/Login.jsx'
import Signup  from './pages/Signup.jsx'

function HomeRoute() {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div style={{ paddingTop: '48px', fontSize: '13px', color: 'var(--color-muted)' }}>
        Loading…
      </div>
    )
  }

  return user ? <Navigate to="/scan" replace /> : <Landing />
}

function RequireAuth({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div style={{ paddingTop: '48px', fontSize: '13px', color: 'var(--color-muted)' }}>
        Checking session…
      </div>
    )
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  return children
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/"               element={<HomeRoute />} />
          <Route path="/login"          element={<Login />} />
          <Route path="/signup"         element={<Signup />} />
          <Route path="/learn"          element={<Learn />} />
          <Route path="/diagrams"       element={<Navigate to="/learn?tab=diagrams" replace />} />
          <Route path="/test-cases"     element={<Navigate to="/learn?tab=test-cases" replace />} />
          <Route path="/scan"           element={<RequireAuth><Scan /></RequireAuth>} />
          <Route path="/history"        element={<RequireAuth><History /></RequireAuth>} />
          <Route path="/account"        element={<RequireAuth><Account /></RequireAuth>} />
          <Route path="/scans/:scanId"  element={<RequireAuth><Results /></RequireAuth>} />
        </Route>
      </Routes>
    </AuthProvider>
  )
}
