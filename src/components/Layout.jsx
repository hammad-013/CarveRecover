import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'

function navLinkStyle({ isActive }) {
  return {
    fontSize: '14px',
    color: isActive ? 'var(--color-ink)' : 'var(--color-muted)',
    textDecoration: isActive ? 'underline' : 'none',
    textUnderlineOffset: '3px',
  }
}

export default function Layout() {
  const { user, loading, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/')
  }

  return (
    <>
      <header style={{
        borderBottom: '1px solid var(--color-line)',
        backgroundColor: 'var(--color-surface)',
      }}>
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          height: '44px',
          maxWidth: '1120px',
          margin: '0 auto',
          padding: '0 24px',
          gap: '16px',
        }}>
          <NavLink
            to={user ? '/scan' : '/'}
            style={{
              fontSize: '18px',
              fontWeight: 600,
              color: 'var(--color-ink)',
              textDecoration: 'none',
            }}
          >
            CarveRecover
          </NavLink>

          <nav aria-label="Main navigation" style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
            {!loading && user && (
              <>
                <NavLink to="/scan" style={navLinkStyle}>Scan</NavLink>
                <NavLink to="/history" style={navLinkStyle}>My scans</NavLink>
                <span style={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '10px',
                  paddingLeft: '14px',
                  borderLeft: '1px solid var(--color-line)',
                }}>
                  <NavLink
                    to="/account"
                    className="mono"
                    style={({ isActive }) => ({
                      fontSize: '12px',
                      color: isActive ? 'var(--color-ink)' : 'var(--color-muted)',
                      textDecoration: isActive ? 'underline' : 'none',
                      textUnderlineOffset: '3px',
                    })}
                  >
                    {user.username}
                  </NavLink>
                  <button
                    type="button"
                    className="btn-ghost"
                    onClick={handleLogout}
                    style={{ fontSize: '12px', padding: '2px 8px' }}
                  >
                    Sign out
                  </button>
                </span>
              </>
            )}

            {!loading && !user && (
              <>
                <NavLink to="/login" style={navLinkStyle}>Sign in</NavLink>
                <NavLink
                  to="/signup"
                  className="btn-primary"
                  style={{ fontSize: '13px', padding: '4px 12px', textDecoration: 'none' }}
                >
                  Get started
                </NavLink>
              </>
            )}
          </nav>
        </div>
      </header>

      <main style={{
        maxWidth: '1120px',
        margin: '0 auto',
        padding: '0 24px',
      }}>
        <Outlet />
      </main>
    </>
  )
}
