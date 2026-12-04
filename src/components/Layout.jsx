import { NavLink, Outlet } from 'react-router-dom'

const topBarStyle = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  height: '44px',
  borderBottom: '1px solid var(--color-line)',
  backgroundColor: 'var(--color-surface)',
}

const innerStyle = {
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'space-between',
  width: '100%',
  maxWidth: '1120px',
  margin: '0 auto',
  padding: '0 24px',
}

const brandStyle = {
  fontSize: '18px',
  fontWeight: 600,
  color: 'var(--color-ink)',
  textDecoration: 'none',
  letterSpacing: '-0.01em',
}

const navStyle = {
  display: 'flex',
  alignItems: 'center',
  gap: '24px',
}

function navLinkStyle({ isActive }) {
  return {
    fontSize: '14px',
    color: isActive ? 'var(--color-ink)' : 'var(--color-muted)',
    textDecoration: isActive ? 'underline' : 'none',
    textUnderlineOffset: '3px',
  }
}

const pageWrapStyle = {
  maxWidth: '1120px',
  margin: '0 auto',
  padding: '0 24px',
}

export default function Layout() {
  return (
    <>
      <header style={topBarStyle}>
        <div style={innerStyle}>
          <NavLink to="/" style={brandStyle}>
            CarveRecover
          </NavLink>

          <nav aria-label="Main navigation" style={navStyle}>
            <NavLink to="/" end style={navLinkStyle}>
              Scan
            </NavLink>
            <NavLink to="/diagrams" style={navLinkStyle}>
              Diagrams
            </NavLink>
            <NavLink to="/tests" style={navLinkStyle}>
              Tests
            </NavLink>
          </nav>
        </div>
      </header>
      <div style={pageWrapStyle}>
        <Outlet />
      </div>
    </>
  )
}
