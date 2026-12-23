import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { changePassword, getActivity } from '../api.js'
import { useAuth } from '../context/useAuth.js'

function formatDate(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  const pad = n => String(n).padStart(2, '0')
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())}`
}

export default function Account() {
  const { user, logoutAll } = useAuth()
  const navigate = useNavigate()

  const [activity, setActivity] = useState([])
  const [actLoading, setActLoading] = useState(true)

  const [currentPw, setCurrentPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')
  const [pwBusy, setPwBusy] = useState(false)
  const [pwMsg, setPwMsg] = useState(null)
  const [pwErr, setPwErr] = useState(null)

  const [confirmLogoutAll, setConfirmLogoutAll] = useState(false)
  const [logoutAllBusy, setLogoutAllBusy] = useState(false)
  const [logoutAllErr, setLogoutAllErr] = useState(null)

  useEffect(() => {
    let active = true
    getActivity()
      .then(rows => { if (active) { setActivity(rows); setActLoading(false) } })
      .catch(() => { if (active) setActLoading(false) })
    return () => { active = false }
  }, [])

  const hasLen = newPw.length >= 8
  const hasLetter = /[a-zA-Z]/.test(newPw)
  const hasDigit = /\d/.test(newPw)

  async function handleChangePassword(e) {
    e.preventDefault()
    setPwMsg(null)
    setPwErr(null)
    if (!hasLen || !hasLetter || !hasDigit) {
      setPwErr('New password must be 8+ characters with at least one letter and one digit.')
      return
    }
    if (newPw !== confirmPw) {
      setPwErr('New passwords do not match.')
      return
    }
    setPwBusy(true)
    try {
      const res = await changePassword(currentPw, newPw)
      setPwMsg(`Password updated. Revoked ${res.revoked_other_sessions} other active session(s).`)
      setCurrentPw('')
      setNewPw('')
      setConfirmPw('')
      setActivity(await getActivity())
    } catch (err) {
      setPwErr(err?.detail ?? 'Could not change password')
    } finally {
      setPwBusy(false)
    }
  }

  async function handleLogoutAll() {
    setLogoutAllBusy(true)
    setLogoutAllErr(null)
    try {
      await logoutAll()
      navigate('/login')
    } catch (err) {
      setLogoutAllErr(err?.detail ?? 'Could not sign out all devices')
      setLogoutAllBusy(false)
    }
  }

  return (
    <div style={{ paddingTop: '32px', paddingBottom: '56px' }}>
      <div style={{ marginBottom: '24px' }}>
        <h1 className="page-title">Account &amp; activity</h1>
        <p style={{ margin: '4px 0 0', fontSize: '13px', color: 'var(--color-muted)' }}>
          Manage your password, active sessions, and personal audit trail.
        </p>
      </div>

      {/* Top row: profile + security */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
        gap: '16px',
        marginBottom: '28px',
      }}>
        <section style={card}>
          <p className="section-heading" style={{ marginBottom: '12px' }}>Profile</p>
          <table className="kv-table">
            <tbody>
              <tr><td>Username</td><td className="mono">{user?.username}</td></tr>
              <tr><td>Email</td><td>{user?.email}</td></tr>
              <tr><td>Role</td><td className="mono">{user?.role}</td></tr>
              <tr><td>Created (UTC)</td><td className="mono" style={{ fontSize: '12px' }}>{formatDate(user?.created_at)}</td></tr>
            </tbody>
          </table>

          <div style={{ marginTop: '20px', paddingTop: '14px', borderTop: '1px solid var(--color-line)' }}>
            <p style={{ margin: '0 0 8px', fontSize: '13px', fontWeight: 600, color: 'var(--color-ink)' }}>
              Active sessions
            </p>
            <p style={{ margin: '0 0 10px', fontSize: '12.5px', color: 'var(--color-muted)' }}>
              Revoke every login session on all browsers and devices.
            </p>
            {confirmLogoutAll ? (
              <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
                <button
                  type="button"
                  className="btn-ghost"
                  disabled={logoutAllBusy}
                  onClick={handleLogoutAll}
                  style={{ color: 'var(--color-corrupt)', borderColor: 'var(--color-corrupt)', fontSize: '12.5px' }}
                >
                  {logoutAllBusy ? 'Signing out…' : 'Confirm sign out all'}
                </button>
                <button
                  type="button"
                  className="btn-plain"
                  disabled={logoutAllBusy}
                  onClick={() => { setConfirmLogoutAll(false); setLogoutAllErr(null) }}
                >
                  Cancel
                </button>
              </div>
            ) : (
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setConfirmLogoutAll(true)}
                style={{ fontSize: '12.5px' }}
              >
                Sign out all devices
              </button>
            )}
            {logoutAllErr && (
              <p role="alert" style={{ margin: '8px 0 0', fontSize: '12.5px', color: 'var(--color-corrupt)' }}>
                {logoutAllErr}
              </p>
            )}
          </div>
        </section>

        <section style={card}>
          <p className="section-heading" style={{ marginBottom: '12px' }}>Change password</p>
          <form onSubmit={handleChangePassword} style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            <label style={labelStyle}>
              Current password
              <input
                type="password"
                autoComplete="current-password"
                required
                value={currentPw}
                onChange={e => setCurrentPw(e.target.value)}
                style={inputStyle}
              />
            </label>
            <label style={labelStyle}>
              New password
              <input
                type="password"
                autoComplete="new-password"
                required
                value={newPw}
                onChange={e => setNewPw(e.target.value)}
                style={inputStyle}
              />
              <span style={{ display: 'flex', gap: '10px', fontSize: '11.5px', color: 'var(--color-muted)' }}>
                <span style={{ color: hasLen ? 'var(--color-valid)' : undefined }}>{hasLen ? '✓' : '·'} 8+ chars</span>
                <span style={{ color: hasLetter ? 'var(--color-valid)' : undefined }}>{hasLetter ? '✓' : '·'} 1 letter</span>
                <span style={{ color: hasDigit ? 'var(--color-valid)' : undefined }}>{hasDigit ? '✓' : '·'} 1 digit</span>
              </span>
            </label>
            <label style={labelStyle}>
              Confirm new password
              <input
                type="password"
                autoComplete="new-password"
                required
                value={confirmPw}
                onChange={e => setConfirmPw(e.target.value)}
                style={inputStyle}
              />
            </label>

            {pwErr && <p role="alert" style={{ margin: 0, fontSize: '12.5px', color: 'var(--color-corrupt)' }}>{pwErr}</p>}
            {pwMsg && <p role="status" style={{ margin: 0, fontSize: '12.5px', color: 'var(--color-valid)' }}>{pwMsg}</p>}

            <button type="submit" className="btn-primary" disabled={pwBusy} style={{ alignSelf: 'flex-start', marginTop: '4px' }}>
              {pwBusy ? 'Updating…' : 'Update password'}
            </button>
          </form>
        </section>
      </div>

      {/* Personal audit log */}
      <section>
        <p className="section-heading" style={{ marginBottom: '10px' }}>My activity log</p>
        {actLoading ? (
          <p style={{ fontSize: '13px', color: 'var(--color-muted)' }}>Loading activity…</p>
        ) : activity.length === 0 ? (
          <p style={{ fontSize: '13px', color: 'var(--color-muted)' }}>No recorded events yet.</p>
        ) : (
          <div style={{ overflowX: 'auto' }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Event</th>
                  <th>Entity</th>
                  <th>Detail</th>
                  <th>Timestamp (UTC)</th>
                </tr>
              </thead>
              <tbody>
                {activity.map(ev => (
                  <tr key={ev.id}>
                    <td className="mono" style={{ fontSize: '12px' }}>{ev.event}</td>
                    <td className="mono" style={{ fontSize: '12px', color: 'var(--color-muted)' }}>
                      {ev.entity}{ev.entity_id != null ? ` #${ev.entity_id}` : ''}
                    </td>
                    <td style={{ fontSize: '12.5px' }}>{ev.detail}</td>
                    <td className="mono" style={{ fontSize: '12px', color: 'var(--color-muted)', whiteSpace: 'nowrap' }}>
                      {formatDate(ev.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}

const card = {
  background: 'var(--color-surface)',
  border: '1px solid var(--color-line)',
  borderRadius: '8px',
  padding: '20px',
}

const labelStyle = {
  display: 'flex',
  flexDirection: 'column',
  gap: '4px',
  fontSize: '12.5px',
  color: 'var(--color-ink)',
}

const inputStyle = {
  width: '100%',
  padding: '6px 9px',
  fontSize: '13.5px',
  color: 'var(--color-ink)',
  background: 'var(--color-surface)',
  border: '1px solid var(--color-line)',
  borderRadius: '4px',
  fontFamily: 'inherit',
}
