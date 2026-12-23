import { buildDownloadUrl } from '../api.js'

export default function CandidateActions({ recovered, rejected = false, onViewHex, onRecover }) {
  return (
    <div style={{ display: 'flex', gap: '6px', alignItems: 'center', flexWrap: 'nowrap' }}>
      <button type="button" className="btn-ghost"
        onClick={e => { e.stopPropagation(); onViewHex() }}
        style={{ fontSize: '12px', padding: '2px 6px' }}>
        View hex
      </button>

      <button type="button" className="btn-ghost"
        disabled={!!recovered || rejected}
        onClick={e => { e.stopPropagation(); onRecover() }}
        style={{ fontSize: '12px', padding: '2px 6px' }}>
        Recover
      </button>

      {recovered ? (
        <a href={buildDownloadUrl(recovered.recovered_id)} download
          onClick={e => e.stopPropagation()}
          style={{
            fontSize: '12px', padding: '2px 6px',
            color: 'var(--color-ink)',
            border: '1px solid var(--color-line)',
            borderRadius: '3px',
            textDecoration: 'none', whiteSpace: 'nowrap',
          }}>
          Download
        </a>
      ) : (
        <span style={{ fontSize: '12px', color: 'var(--color-line)', padding: '2px 6px' }}>
          Download
        </span>
      )}
    </div>
  )
}
