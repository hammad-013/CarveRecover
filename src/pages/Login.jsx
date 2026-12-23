import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = location.state?.from?.pathname || '/scan'

  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await login(identifier.trim(), password)
      navigate(from, { replace: true })
    } catch (err) {
      setError(err?.detail ?? 'Unable to sign in')
      setSubmitting(false)
    }
  }

  return (
    <div style={{
      minHeight: 'calc(100vh - 100px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '32px 0',
    }}>
      <div style={{
        width: '100%',
        maxWidth: '400px',
        background: 'var(--color-surface)',
        border: '1px solid var(--color-line)',
        borderRadius: '8px',
        padding: '28px 28px 24px',
      }}>
        <h1 className="page-title" style={{ marginBottom: '4px' }}>Sign in</h1>
        <p style={{ margin: '0 0 20px', fontSize: '13px', color: 'var(--color-muted)' }}>
          Access your forensic workspace and saved scans.
        </p>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <label style={labelStyle}>
            Username or email
            <input
              type="text"
              autoComplete="username"
              required
              value={identifier}
              onChange={e => setIdentifier(e.target.value)}
              placeholder="analyst or analyst@namal.edu.pk"
              style={inputStyle}
            />
          </label>

          <label style={labelStyle}>
            <span style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span>Password</span>
              <button
                type="button"
                className="btn-plain"
                onClick={() => setShowPw(v => !v)}
                style={{ fontSize: '11.5px' }}
              >
                {showPw ? 'Hide' : 'Show'}
              </button>
            </span>
            <input
              type={showPw ? 'text' : 'password'}
              autoComplete="current-password"
              required
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="Enter your password"
              style={inputStyle}
            />
          </label>

          {error && (
            <p role="alert" style={{
              margin: 0,
              padding: '8px 10px',
              fontSize: '12.5px',
              color: 'var(--color-corrupt)',
              background: 'rgba(163, 58, 47, 0.08)',
              border: '1px solid rgba(163, 58, 47, 0.25)',
              borderRadius: '4px',
            }}>
              {String(error)}
            </p>
          )}

          <button
            type="submit"
            className="btn-primary"
            disabled={submitting}
            style={{ width: '100%', justifyContent: 'center', padding: '8px 14px', marginTop: '4px' }}
          >
            {submitting ? 'Signing in…' : 'Sign in'}
          </button>
        </form>

        <p style={{ margin: '18px 0 0', fontSize: '13px', color: 'var(--color-muted)', textAlign: 'center' }}>
          Need an account?{' '}
          <Link to="/signup" style={{ color: 'var(--color-ink)', fontWeight: 500 }}>
            Create one
          </Link>
        </p>
      </div>
    </div>
  )
}

const labelStyle = {
  display: 'flex',
  flexDirection: 'column',
  gap: '5px',
  fontSize: '13px',
  color: 'var(--color-ink)',
}

const inputStyle = {
  width: '100%',
  padding: '8px 10px',
  fontSize: '14px',
  color: 'var(--color-ink)',
  background: 'var(--color-surface)',
  border: '1px solid var(--color-line)',
  borderRadius: '4px',
  fontFamily: 'inherit',
}
