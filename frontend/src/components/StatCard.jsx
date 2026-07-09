export default function StatCard({ label, value, sub, accent }) {
  return (
    <div className="rounded-xl border border-border bg-surface px-5 py-4">
      <p className="text-xs font-medium text-inkmuted uppercase tracking-wide">{label}</p>
      <p className={`text-2xl font-display font-semibold mt-1 ${accent || 'text-ink'}`}>{value}</p>
      {sub && <p className="text-xs text-inkmuted mt-1">{sub}</p>}
    </div>
  )
}
