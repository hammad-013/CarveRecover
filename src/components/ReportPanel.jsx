import { buildReportUrl } from '../api.js'

export default function ReportPanel({ scanId }) {
  return (
    <div>
      <p className="section-heading" style={{ marginBottom: '12px' }}>Report</p>

      <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
        <a href={buildReportUrl(scanId, 'json')} download style={linkStyle} className="report-link">
          Download report (JSON)
        </a>
        <a href={buildReportUrl(scanId, 'html')} download style={linkStyle} className="report-link">
          Download report (HTML)
        </a>
      </div>
    </div>
  )
}

const linkStyle = {
  display:         'inline-flex',
  alignItems:      'center',
  padding:         '8px 12px',
  fontSize:        '14px',
  fontFamily:      'system-ui, -apple-system, sans-serif',
  color:           'var(--color-ink)',
  backgroundColor: 'var(--color-surface)',
  border:          '1px solid var(--color-ink)',
  borderRadius:    '3px',
  textDecoration:  'none',
  whiteSpace:      'nowrap',
}
