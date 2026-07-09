import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import api from '../api.js'
import PageHeader from '../components/PageHeader.jsx'
import StatusPill from '../components/StatusPill.jsx'
import DiffBadge from '../components/DiffBadge.jsx'

const TABS = ['matched', 'updated', 'inserted', 'deleted']

export default function ComparisonDetails() {
  const { comparisonId } = useParams()
  const [comparison, setComparison] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeTab, setActiveTab] = useState('updated')

  useEffect(() => {
    setLoading(true)
    api.getComparison(comparisonId).then(setComparison).finally(() => setLoading(false))
  }, [comparisonId])

  if (loading) return <p className="text-sm text-inkmuted">Loading…</p>
  if (!comparison) return <p className="text-sm text-inkmuted">Comparison not found.</p>

  const { source_version: sv, target_version: tv, comparative_report: cr, reconciliation: rc } = comparison

  return (
    <div>
      <PageHeader
        eyebrow={`Comparison #${comparison.id}`}
        title={`V${sv.version_number} → V${tv.version_number}`}
        description={`${sv.original_filename} → ${tv.original_filename}`}
        action={<StatusPill status={comparison.status} />}
      />

      {comparison.status === 'failed' && (
        <div className="rounded-lg border border-delete/30 bg-delete-bg text-delete text-sm px-4 py-3 mb-6">
          Comparison failed: {comparison.error_message}
        </div>
      )}

      {cr && (
        <section className="mb-8">
          <h2 className="text-sm font-semibold text-ink mb-3 uppercase tracking-wide">Comparative EDA</h2>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <DiffMetric label="Row difference" value={cr.row_diff} />
            <DiffMetric label="Column difference" value={cr.column_diff} />
            <DiffMetric label="Duplicate difference" value={cr.duplicate_diff} />
            <DiffMetric label="Quality difference" value={cr.quality_diff} suffix="%" />
          </div>

          <div className="rounded-xl border border-border bg-surface p-5 mb-4">
            <div className="flex items-center gap-6 text-sm">
              <QualityBar label={`V${sv.version_number}`} value={cr.source_quality} />
              <span className="text-inkmuted">→</span>
              <QualityBar label={`V${tv.version_number}`} value={cr.target_quality} />
            </div>
          </div>

          {(cr.schema_diff.added_columns.length > 0 || cr.schema_diff.removed_columns.length > 0 || cr.schema_diff.type_changed.length > 0) && (
            <div className="rounded-xl border border-border bg-surface p-5">
              <h3 className="text-xs font-semibold text-inkmuted uppercase tracking-wide mb-3">Schema changes</h3>
              <div className="space-y-2 text-sm">
                {cr.schema_diff.added_columns.map(c => (
                  <p key={c}><DiffBadge type="inserted" count={1} size="sm" /> <span className="font-mono ml-2">{c}</span> <span className="text-inkmuted">column added</span></p>
                ))}
                {cr.schema_diff.removed_columns.map(c => (
                  <p key={c}><DiffBadge type="deleted" count={1} size="sm" /> <span className="font-mono ml-2">{c}</span> <span className="text-inkmuted">column removed</span></p>
                ))}
                {cr.schema_diff.type_changed.map(c => (
                  <p key={c.column}><DiffBadge type="updated" count={1} size="sm" /> <span className="font-mono ml-2">{c.column}</span> <span className="text-inkmuted">{c.source_type} → {c.target_type}</span></p>
                ))}
              </div>
            </div>
          )}
        </section>
      )}

      {rc && (
        <section className="mb-8">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-ink uppercase tracking-wide">Reconciliation</h2>
            <p className="text-xs text-inkmuted font-mono">
              key: {rc.key_column || 'none'} ({rc.key_strategy === 'detected_id' ? 'detected id column' : 'full-row hash'})
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-4">
            <ReconCard type="matched" count={rc.matched_count} comparisonId={comparison.id} />
            <ReconCard type="updated" count={rc.updated_count} comparisonId={comparison.id} />
            <ReconCard type="inserted" count={rc.inserted_count} comparisonId={comparison.id} />
            <ReconCard type="deleted" count={rc.deleted_count} comparisonId={comparison.id} />
          </div>

          {rc.changed_columns.length > 0 && (
            <p className="text-xs text-inkmuted mb-4">
              Columns with changes: <span className="font-mono text-ink">{rc.changed_columns.join(', ')}</span>
            </p>
          )}

          <div className="rounded-xl border border-border bg-surface overflow-hidden">
            <div className="flex border-b border-border">
              {TABS.map(t => (
                <button
                  key={t}
                  onClick={() => setActiveTab(t)}
                  className={`px-4 py-2.5 text-sm font-medium capitalize transition-colors focus-ring ${
                    activeTab === t ? 'text-primary border-b-2 border-primary' : 'text-inkmuted hover:text-ink'
                  }`}
                >
                  {t} ({rc[`${t}_count`]})
                </button>
              ))}
            </div>
            <RecordTable comparisonId={comparison.id} type={activeTab} />
          </div>
        </section>
      )}

      {comparison.status === 'completed' && <AiInsights comparisonId={comparison.id} />}
    </div>
  )
}

const DOC_LABELS = {
  executive_summary: 'Executive Summary',
  business_summary: 'Business Summary',
  technical_summary: 'Technical Summary',
  data_quality_summary: 'Data Quality Summary',
  recommendations: 'Recommendations',
  trend_analysis: 'Trend Analysis',
}
const DOC_ORDER = Object.keys(DOC_LABELS)

function AiInsights({ comparisonId }) {
  const [summaries, setSummaries] = useState(null)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState(null)

  const load = () => {
    setLoading(true)
    api.getAiSummaries(comparisonId)
      .then(setSummaries)
      .catch(() => setError('Could not load AI summaries.'))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [comparisonId])

  const generate = async (force) => {
    setGenerating(true)
    setError(null)
    try {
      const res = await api.generateAiSummaries(comparisonId, force)
      setSummaries(res.summaries)
    } catch {
      setError('AI summary generation failed. Is Ollama running?')
    } finally {
      setGenerating(false)
    }
  }

  return (
    <section className="mb-8">
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-ink uppercase tracking-wide">AI Insights</h2>
        {summaries && summaries.length > 0 && (
          <button
            onClick={() => generate(true)}
            disabled={generating}
            className="text-xs text-primary hover:underline focus-ring disabled:opacity-40"
          >
            {generating ? 'Regenerating…' : 'Regenerate'}
          </button>
        )}
      </div>

      {error && <p className="text-xs text-delete mb-3">{error}</p>}

      {loading ? (
        <p className="text-sm text-inkmuted">Loading…</p>
      ) : summaries && summaries.length > 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {DOC_ORDER.filter(k => summaries.some(s => s.document_type === k)).map(key => {
            const s = summaries.find(s => s.document_type === key)
            return (
              <div key={key} className="rounded-xl border border-border bg-surface p-5">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-xs font-semibold text-inkmuted uppercase tracking-wide">{DOC_LABELS[key]}</h3>
                  {s.generation_meta?.source === 'fallback_template' && (
                    <span
                      className="text-[10px] font-mono text-inkmuted/70"
                      title="Local LLM unavailable — generated from report data directly"
                    >
                      template
                    </span>
                  )}
                </div>
                <p className="text-sm text-ink whitespace-pre-line leading-relaxed">{s.content}</p>
              </div>
            )
          })}
        </div>
      ) : (
        <div className="rounded-xl border border-dashed border-border bg-surface p-6 text-center">
          <p className="text-sm text-inkmuted mb-3">No AI summaries yet for this comparison.</p>
          <button
            onClick={() => generate(false)}
            disabled={generating}
            className="px-4 py-2 rounded-lg bg-primary text-white text-sm font-medium hover:bg-primary-dark focus-ring disabled:opacity-40"
          >
            {generating ? 'Generating…' : 'Generate AI Insights'}
          </button>
        </div>
      )}
    </section>
  )
}

function DiffMetric({ label, value, suffix = '' }) {
  const positive = value > 0
  const negative = value < 0
  const color = positive ? 'text-insert' : negative ? 'text-delete' : 'text-ink'
  const sign = positive ? '+' : ''
  return (
    <div className="rounded-xl border border-border bg-surface px-4 py-3">
      <p className="text-[11px] text-inkmuted uppercase tracking-wide">{label}</p>
      <p className={`font-mono font-semibold text-lg ${color}`}>{sign}{value}{suffix}</p>
    </div>
  )
}

function QualityBar({ label, value }) {
  const color = value >= 80 ? 'bg-insert' : value >= 50 ? 'bg-update' : 'bg-delete'
  return (
    <div className="flex-1">
      <div className="flex items-center justify-between text-xs mb-1">
        <span className="font-mono text-inkmuted">{label}</span>
        <span className="font-mono font-medium text-ink">{value}%</span>
      </div>
      <div className="h-2 rounded-full bg-bg overflow-hidden">
        <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.min(100, Math.max(0, value))}%` }} />
      </div>
    </div>
  )
}

function ReconCard({ type, count, comparisonId }) {
  return (
    <div className="rounded-xl border border-border bg-surface px-4 py-3">
      <div className="flex items-center justify-between">
        <DiffBadge type={type} count={count} />
      </div>
      <a
        href={api.downloadUrl(comparisonId, type)}
        className="text-xs text-primary hover:underline mt-2 inline-block focus-ring"
      >
        Download CSV
      </a>
    </div>
  )
}

function RecordTable({ comparisonId, type }) {
  const [data, setData] = useState(null)
  const [page, setPage] = useState(1)
  const pageSize = 15

  useEffect(() => {
    setPage(1)
  }, [type])

  useEffect(() => {
    setData(null)
    api.getRecords(comparisonId, type, page, pageSize).then(setData)
  }, [comparisonId, type, page])

  if (!data) return <p className="text-sm text-inkmuted px-4 py-6">Loading…</p>
  if (data.records.length === 0) return <p className="text-sm text-inkmuted px-4 py-6">No {type} records.</p>

  const isUpdated = type === 'updated'
  const columns = isUpdated
    ? Array.from(new Set(data.records.flatMap(r => r.changed_fields || [])))
    : Array.from(new Set(data.records.flatMap(r => Object.keys(r.data || {}))))

  const totalPages = Math.max(1, Math.ceil(data.total / pageSize))

  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-left text-inkmuted border-b border-border bg-bg/60">
              <th className="px-4 py-2 font-medium">Key</th>
              {isUpdated ? (
                columns.map(c => <th key={c} className="px-4 py-2 font-medium font-mono">{c}</th>)
              ) : (
                columns.slice(0, 6).map(c => <th key={c} className="px-4 py-2 font-medium font-mono">{c}</th>)
              )}
            </tr>
          </thead>
          <tbody>
            {data.records.map((r, i) => (
              <tr key={i} className="border-b border-border/60 last:border-0">
                <td className="px-4 py-2 font-mono text-ink">{r.key_value}</td>
                {isUpdated
                  ? columns.map(c => (
                      <td key={c} className="px-4 py-2">
                        <span className="text-delete line-through mr-1">{String(r.old_data?.[c] ?? '—')}</span>
                        <span className="text-insert">{String(r.new_data?.[c] ?? '—')}</span>
                      </td>
                    ))
                  : columns.slice(0, 6).map(c => (
                      <td key={c} className="px-4 py-2 text-inkmuted">{String(r.data?.[c] ?? '—')}</td>
                    ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between px-4 py-3 text-xs text-inkmuted">
        <span>{data.total} total</span>
        <div className="flex items-center gap-2">
          <button disabled={page <= 1} onClick={() => setPage(p => p - 1)} className="px-2 py-1 rounded border border-border disabled:opacity-40 focus-ring">Prev</button>
          <span>Page {page} of {totalPages}</span>
          <button disabled={page >= totalPages} onClick={() => setPage(p => p + 1)} className="px-2 py-1 rounded border border-border disabled:opacity-40 focus-ring">Next</button>
        </div>
      </div>
    </div>
  )
}
