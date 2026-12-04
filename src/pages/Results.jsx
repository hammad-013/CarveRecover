
import { useParams } from 'react-router-dom'

export default function Results() {
  const { scanId } = useParams()
  return (
    <main style={{ padding: '24px' }}>
      <h1 className="page-title" style={{ marginBottom: '24px' }}>Results</h1>
      <p className="text-muted">Scan ID: {scanId}</p>
    </main>
  )
}
