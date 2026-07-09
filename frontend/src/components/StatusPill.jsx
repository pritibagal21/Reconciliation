const STYLES = {
  completed: 'bg-insert-bg text-insert',
  pending: 'bg-update-bg text-update',
  failed: 'bg-delete-bg text-delete',
}

export default function StatusPill({ status }) {
  const cls = STYLES[status] || 'bg-match-bg text-match'
  return (
    <span className={`inline-block px-2 py-0.5 rounded-full text-[11px] font-medium capitalize ${cls}`}>
      {status}
    </span>
  )
}
