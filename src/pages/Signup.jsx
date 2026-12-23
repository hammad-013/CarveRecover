import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'

export default function Signup() {
  const { signup } = useAuth()
  const navigate = useNavigate()

  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [showPw, setShowPw] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState(null)

  const hasLen = password.length >= 8
  const hasLetter = /[a-zA-Z]/.test(password)
  const hasDigit = /\d/.test(password)
  const passwordsMatch = confirm.length === 0 || password === confirm

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    if (!hasLen || !hasLetter || !hasDigit) {
      setError('Password must be at least 8 characters and include a letter and a digit.')
      return
    }
    if (password !== confirm) {
      setError('Passwords do not match.')
      return
    }
    setSubmitting(true)
    try {
      await signup(username.trim().toLowerCase(), email.trim().toLowerCase(), password)
      navigate('/scan', { replace: true })
    } catch (err) {
      setError(err?.detail ?? 'Unable to create account')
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
        maxWidth: '420px',
        background: 'var(--color-surface)',
        border: '1px solid var(--color-line)',
        borderRadius: '8px',
        padding: '28px 28px 24px',
      }}>
        <h1 className="page-title" style={{ marginBottom: '4px' }}>Create account</h1>
        <p style={{ margin: '0 0 20px', fontSize: '13px', color: 'var(--color-muted)' }}>
          Passwords are hashed with scrypt; sessions use HttpOnly cookies.
        </p>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
          <label style={labelStyle}>
            Username
            <input
              type="text"
              autoComplete="username"
              required
              minLength={3}
              maxLength={32}
              value={username}
              onChange={e => setUsername(e.target.value)}
              placeholder="analyst_01"
              style={inputStyle}
            />
          </label>

          <label style={labelStyle}>
            Email
            <input
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={e => setEmail(e.target.value)}
              placeholder="analyst@namal.edu.pk"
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
              autoComplete="new-password"
              required
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="Min 8 chars, letter + number"
              style={inputStyle}
            />
            <span style={{ display: 'flex', gap: '10px', flexWrap: 'wrap', fontSize: '11.5px', marginTop: '2px' }}>
              <Rule ok={hasLen} label="8+ chars" />
              <Rule ok={hasLetter} label="1 letter" />
              <Rule ok={hasDigit} label="1 digit" />
            </span>
          </label>

          <label style={labelStyle}>
            Confirm password
            <input
              type={showPw ? 'text' : 'password'}
              autoComplete="new-password"
              required
              value={confirm}
              onChange={e => setConfirm(e.target.value)}
              placeholder="Re-enter password"
              style={{
                ...inputStyle,
                borderColor: passwordsMatch ? 'var(--color-line)' : 'var(--color-corrupt)',
              }}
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
            {submitting ? 'Creating account…' : 'Create account'}
          </button>
        </form>

        <p style={{ margin: '18px 0 0', fontSize: '13px', color: 'var(--color-muted)', textAlign: 'center' }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: 'var(--color-ink)', fontWeight: 500 }}>
            Sign in
          </Link>
        </p>
      </div>
    </div>
  )
}

function Rule({ ok, label }) {
  return (
    <span style={{ color: ok ? 'var(--color-valid)' : 'var(--color-muted)' }}>
      {ok ? '✓' : '·'} {label}
    </span>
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
