import { Link, useSearchParams } from 'react-router-dom'
import Diagrams from './Diagrams.jsx'
import TestCases from './TestCases.jsx'
import { useAuth } from '../context/useAuth.js'

const TABS = [
  { id: 'diagrams', label: 'System diagrams' },
  { id: 'test-cases', label: 'Test cases' },
]

export default function Learn() {
  const [params, setParams] = useSearchParams()
  const { user } = useAuth()
  const raw = params.get('tab')
  const tab = raw === 'test-cases' ? 'test-cases' : 'diagrams'

  function selectTab(next) {
    setParams({ tab: next }, { replace: true })
  }

  return (
    <div style={{ paddingTop: '32px', paddingBottom: '56px' }}>
      <div style={{
        display: 'flex',
        alignItems: 'flex-end',
        justifyContent: 'space-between',
        flexWrap: 'wrap',
        gap: '16px',
        marginBottom: '24px',
        paddingBottom: '18px',
        borderBottom: '1px solid var(--color-line)',
      }}>
        <div>
          <Link
            to={user ? '/scan' : '/'}
            style={{
              display: 'inline-block',
              fontSize: '12px',
              color: 'var(--color-muted)',
              textDecoration: 'none',
              marginBottom: '6px',
            }}
          >
            ← Back to {user ? 'workspace' : 'home'}
          </Link>
          <h1 className="page-title">Architecture &amp; test cases</h1>
          <p style={{ margin: '4px 0 0', fontSize: '13px', color: 'var(--color-muted)' }}>
            Interactive system diagram, byte-level carving walkthrough, and validation test cases.
          </p>
        </div>

        <div
          role="tablist"
          aria-label="Learn sections"
          style={{
            display: 'inline-flex',
            padding: '3px',
            background: 'var(--color-hover)',
            border: '1px solid var(--color-line)',
            borderRadius: '6px',
            gap: '2px',
          }}
        >
          {TABS.map(t => {
            const active = tab === t.id
            return (
              <button
                key={t.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => selectTab(t.id)}
                style={{
                  border: 'none',
                  borderRadius: '4px',
                  padding: '6px 14px',
                  fontSize: '13px',
                  fontWeight: active ? 600 : 400,
                  cursor: 'pointer',
                  background: active ? 'var(--color-surface)' : 'transparent',
                  color: active ? 'var(--color-ink)' : 'var(--color-muted)',
                  boxShadow: active ? '0 1px 2px rgba(0,0,0,0.06)' : 'none',
                }}
              >
                {t.label}
              </button>
            )
          })}
        </div>
      </div>

      {tab === 'diagrams' ? <Diagrams embedded /> : <TestCases embedded />}
    </div>
  )
}
