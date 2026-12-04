import { NavLink, Outlet } from 'react-router-dom'

function navLinkStyle({ isActive }) {
  return {
    fontSize: '14px',
    color: isActive ? 'var(--color-ink)' : 'var(--color-muted)',
    textDecoration: isActive ? 'underline' : 'none',
    textUnderlineOffset: '3px',
  }
}

export default function Layout() {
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
        }}>
          <NavLink
            to="/"
            style={{
              fontSize: '18px',
              fontWeight: 600,
              color: 'var(--color-ink)',
              textDecoration: 'none',
            }}
          >
            CarveRecover
          </NavLink>

          <nav aria-label="Main navigation" style={{ display: 'flex', gap: '24px' }}>
            <NavLink to="/" end style={navLinkStyle}>Scan</NavLink>
            <NavLink to="/diagrams" style={navLinkStyle}>Diagrams</NavLink>
            <NavLink to="/tests"    style={navLinkStyle}>Tests</NavLink>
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
