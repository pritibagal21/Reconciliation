import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api.js'
import PageHeader from '../components/PageHeader.jsx'
import StatCard from '../components/StatCard.jsx'
import StatusPill from '../components/StatusPill.jsx'
import DiffBadge from '../components/DiffBadge.jsx'

export default function Dashboard() {
  const [datasets, setDatasets] = useState([])
  const [comparisons, setComparisons] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([api.listDatasets(), api.listComparisons()])
      .then(([ds, cmp]) => {
        setDatasets(ds)
        setComparisons(cmp)
      })
      .catch(() => setError('Could not reach the backend. Is the API running?'))
      .finally(() => setLoading(false))
  }, [])

  const totalVersions = datasets.reduce((acc, d) => acc + d.version_count, 0)
  const avgQuality = datasets.length
    ? Math.round(
        datasets.filter(d => d.latest_quality_score != null).reduce((a, d) => a + d.latest_quality_score, 0) /
        Math.max(datasets.filter(d => d.latest_quality_score != null).length, 1)
      )
    : 0

  return (
    <div>
      <PageHeader
        eyebrow="Overview"
        title="Dashboard"
        description="Every dataset you track, its version count, and the reconciliation activity between versions."
        action={
          <Link to="/upload" className="px-4 py-2 rounded-lg bg-primary text-white text-sm font-medium hover:bg-primary-dark transition-colors focus-ring">
            Upload a file
          </Link>
        }
      />

      {error && (
        <div className="rounded-lg border border-delete/30 bg-delete-bg text-delete text-sm px-4 py-3 mb-6">{error}</div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
        <StatCard label="Datasets" value={datasets.length} />
        <StatCard label="Total Versions" value={totalVersions} />
        <StatCard label="Avg. Quality Score" value={`${avgQuality}%`} accent={avgQuality >= 80 ? 'text-insert' : avgQuality >= 50 ? 'text-update' : 'text-delete'} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <section>
          <h2 className="text-sm font-semibold text-ink mb-3 uppercase tracking-wide">Datasets</h2>
          {loading ? (
            <p className="text-sm text-inkmuted">Loading…</p>
          ) : datasets.length === 0 ? (
            <EmptyState
              title="No datasets yet"
              body="Upload a CSV or Excel file to create the first version of a dataset."
              cta={<Link to="/upload" className="text-primary text-sm font-medium hover:underline">Upload your first file →</Link>}
            />
          ) : (
            <ul className="space-y-3">
              {datasets.map((d) => (
                <li key={d.id}>
                  <Link to={`/dataset/${d.id}`} className="flex items-center justify-between rounded-xl border border-border bg-surface px-4 py-3 hover:border-primary/40 transition-colors focus-ring">
                    <div>
                      <p className="font-medium text-sm text-ink">{d.name}</p>
                      <p className="text-xs text-inkmuted font-mono mt-0.5">
                        {d.version_count} version{d.version_count !== 1 ? 's' : ''} · latest V{d.latest_version}
                      </p>
                    </div>
                    {d.latest_quality_score != null && (
                      <span className={`font-mono text-sm font-medium ${d.latest_quality_score >= 80 ? 'text-insert' : d.latest_quality_score >= 50 ? 'text-update' : 'text-delete'}`}>
                        {d.latest_quality_score}%
                      </span>
                    )}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section>
          <h2 className="text-sm font-semibold text-ink mb-3 uppercase tracking-wide">Recent Comparisons</h2>
          {loading ? (
            <p className="text-sm text-inkmuted">Loading…</p>
          ) : comparisons.length === 0 ? (
            <EmptyState
              title="No comparisons yet"
              body="A comparison is generated automatically the second time you upload to the same dataset."
            />
          ) : (
            <ul className="space-y-3">
              {comparisons.slice(0, 6).map((c) => (
                <li key={c.id}>
                  <Link to={`/comparisons/${c.id}`} className="block rounded-xl border border-border bg-surface px-4 py-3 hover:border-primary/40 transition-colors focus-ring">
                    <div className="flex items-center justify-between">
                      <p className="font-mono text-sm font-medium text-ink">
                        {c.dataset_name} · V{c.source_version_number} → V{c.target_version_number}
                      </p>
                      <StatusPill status={c.status} />
                    </div>
                    <p className="text-xs text-inkmuted mt-1">{new Date(c.created_at).toLocaleString()}</p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  )
}

function EmptyState({ title, body, cta }) {
  return (
    <div className="rounded-xl border border-dashed border-border bg-surface px-5 py-6 text-center">
      <p className="text-sm font-medium text-ink">{title}</p>
      <p className="text-xs text-inkmuted mt-1">{body}</p>
      {cta && <div className="mt-2">{cta}</div>}
    </div>
  )
}
