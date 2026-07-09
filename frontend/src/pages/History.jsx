import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api.js'
import PageHeader from '../components/PageHeader.jsx'
import StatusPill from '../components/StatusPill.jsx'

export default function History() {
  const [comparisons, setComparisons] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.listComparisons().then(setComparisons).finally(() => setLoading(false))
  }, [])

  return (
    <div>
      <PageHeader
        eyebrow="Audit trail"
        title="History"
        description="Every comparison ever generated, in the order it was created. Click a row to open the full report."
      />

      {loading ? (
        <p className="text-sm text-inkmuted">Loading…</p>
      ) : comparisons.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border bg-surface px-5 py-8 text-center">
          <p className="text-sm font-medium text-ink">No comparisons yet</p>
          <p className="text-xs text-inkmuted mt-1">Upload a second version of any dataset to generate one.</p>
        </div>
      ) : (
        <div className="rounded-xl border border-border bg-surface overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border bg-bg/60 text-xs uppercase tracking-wide text-inkmuted">
                <th className="text-left font-medium px-4 py-3">Comparison</th>
                <th className="text-left font-medium px-4 py-3">Dataset</th>
                <th className="text-left font-medium px-4 py-3">Source → Target</th>
                <th className="text-left font-medium px-4 py-3">Timestamp</th>
                <th className="text-left font-medium px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {comparisons.map((c) => (
                <tr key={c.id} className="border-b border-border last:border-0 hover:bg-bg/60 transition-colors">
                  <td className="px-4 py-3">
                    <Link to={`/comparisons/${c.id}`} className="font-mono text-primary hover:underline focus-ring">
                      #{c.id}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-ink">{c.dataset_name}</td>
                  <td className="px-4 py-3 font-mono text-ink">V{c.source_version_number} → V{c.target_version_number}</td>
                  <td className="px-4 py-3 text-inkmuted">{new Date(c.created_at).toLocaleString()}</td>
                  <td className="px-4 py-3"><StatusPill status={c.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
