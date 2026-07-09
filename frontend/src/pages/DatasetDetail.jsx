import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import api from '../api.js'
import PageHeader from '../components/PageHeader.jsx'
import VersionLadder from '../components/VersionLadder.jsx'

export default function DatasetDetail() {
  const { datasetId } = useParams()
  const [dataset, setDataset] = useState(null)
  const [comparisons, setComparisons] = useState([])
  const [selectedVersion, setSelectedVersion] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    Promise.all([api.getDataset(datasetId), api.listComparisons(datasetId)])
      .then(([ds, cmp]) => {
        setDataset(ds)
        setComparisons(cmp)
        const sorted = [...ds.versions].sort((a, b) => b.version_number - a.version_number)
        setSelectedVersion(sorted[0] || null)
      })
      .finally(() => setLoading(false))
  }, [datasetId])

  if (loading) return <p className="text-sm text-inkmuted">Loading…</p>
  if (!dataset) return <p className="text-sm text-inkmuted">Dataset not found.</p>

  return (
    <div>
      <PageHeader eyebrow="Dataset" title={dataset.name} description={`Created ${new Date(dataset.created_at).toLocaleDateString()} · ${dataset.versions.length} version(s)`} />

      <div className="grid grid-cols-1 lg:grid-cols-[280px_1fr] gap-8">
        <section>
          <h2 className="text-sm font-semibold text-ink mb-3 uppercase tracking-wide">Versions</h2>
          <div className="relative pl-6">
            <div className="absolute left-[9px] top-2 bottom-2 w-px bg-border" />
            <ul className="space-y-3">
              {[...dataset.versions].sort((a, b) => b.version_number - a.version_number).map(v => (
                <li key={v.id} className="relative">
                  <span className={`absolute -left-6 top-1.5 w-[19px] h-[19px] rounded-full bg-surface border-2 flex items-center justify-center ${selectedVersion?.id === v.id ? 'border-primary' : 'border-border'}`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${selectedVersion?.id === v.id ? 'bg-primary' : 'bg-border'}`} />
                  </span>
                  <button
                    onClick={() => setSelectedVersion(v)}
                    className={`w-full text-left rounded-lg border px-3.5 py-2.5 transition-colors focus-ring ${selectedVersion?.id === v.id ? 'border-primary/50 bg-primary-light' : 'border-border bg-surface hover:border-primary/30'}`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-sm font-medium text-ink">V{v.version_number}</span>
                      <span className="text-xs text-inkmuted">{new Date(v.upload_timestamp).toLocaleDateString()}</span>
                    </div>
                    <p className="text-xs text-inkmuted truncate mt-0.5">{v.original_filename}</p>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section>
          {selectedVersion && <VersionDetail version={selectedVersion} />}

          <h2 className="text-sm font-semibold text-ink mt-8 mb-3 uppercase tracking-wide">Comparisons for this dataset</h2>
          {comparisons.length === 0 ? (
            <p className="text-sm text-inkmuted">No comparisons yet — upload another version to generate one.</p>
          ) : (
            <ul className="space-y-2">
              {comparisons.map(c => (
                <li key={c.id}>
                  <Link to={`/comparisons/${c.id}`} className="flex items-center justify-between rounded-lg border border-border bg-surface px-4 py-2.5 text-sm hover:border-primary/40 transition-colors focus-ring">
                    <span className="font-mono text-ink">V{c.source_version_number} → V{c.target_version_number}</span>
                    <span className="text-inkmuted text-xs">{new Date(c.created_at).toLocaleDateString()}</span>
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

function VersionDetail({ version }) {
  const eda = version.eda_report
  const cleaning = version.cleaning_log
  return (
    <div className="rounded-xl border border-border bg-surface p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-display font-semibold text-ink">Version {version.version_number} — {version.original_filename}</h3>
        {eda && (
          <span className={`font-mono text-sm font-semibold ${eda.quality_score >= 80 ? 'text-insert' : eda.quality_score >= 50 ? 'text-update' : 'text-delete'}`}>
            {eda.quality_score}% quality
          </span>
        )}
      </div>

      {eda ? (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm mb-5">
            <Metric label="Rows" value={eda.rows} />
            <Metric label="Columns" value={eda.columns} />
            <Metric label="Missing values" value={eda.missing_total} />
            <Metric label="Duplicate rows" value={eda.duplicate_rows} />
            <Metric label="Memory" value={`${(eda.memory_usage_bytes / 1024).toFixed(1)} KB`} />
          </div>

          <h4 className="text-xs font-semibold text-inkmuted uppercase tracking-wide mb-2">Column datatypes</h4>
          <div className="overflow-x-auto mb-5">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-left text-inkmuted border-b border-border">
                  <th className="py-1.5 pr-4 font-medium">Column</th>
                  <th className="py-1.5 pr-4 font-medium">Type</th>
                  <th className="py-1.5 pr-4 font-medium">Missing</th>
                  <th className="py-1.5 pr-4 font-medium">Unique</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(eda.dtypes).map(([col, type]) => (
                  <tr key={col} className="border-b border-border/60 last:border-0">
                    <td className="py-1.5 pr-4 font-mono text-ink">{col}</td>
                    <td className="py-1.5 pr-4 text-inkmuted">{type}</td>
                    <td className="py-1.5 pr-4 text-inkmuted">{eda.column_stats[col]?.missing_pct ?? 0}%</td>
                    <td className="py-1.5 pr-4 text-inkmuted">{eda.column_stats[col]?.unique_count ?? '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      ) : (
        <p className="text-sm text-inkmuted">No EDA report available.</p>
      )}

      {cleaning && (
        <>
          <h4 className="text-xs font-semibold text-inkmuted uppercase tracking-wide mb-2">Cleaning log</h4>
          <p className="text-xs text-inkmuted mb-2">
            {cleaning.rows_before} rows in → {cleaning.rows_after} rows out
          </p>
          <ul className="space-y-1.5">
            {cleaning.actions.map((a, i) => (
              <li key={i} className="text-xs bg-bg rounded-md px-3 py-2">
                <span className="font-mono font-medium text-ink">{a.action}</span>
                <span className="text-inkmuted"> — {a.detail}</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  )
}

function Metric({ label, value }) {
  return (
    <div className="rounded-lg bg-bg px-3 py-2">
      <p className="text-[11px] text-inkmuted uppercase tracking-wide">{label}</p>
      <p className="font-mono font-medium text-ink">{value}</p>
    </div>
  )
}
