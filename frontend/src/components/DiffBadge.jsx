const VARIANTS = {
  matched: { bg: 'bg-match-bg', text: 'text-match', label: 'matched', sign: '=' },
  updated: { bg: 'bg-update-bg', text: 'text-update', label: 'updated', sign: '~' },
  inserted: { bg: 'bg-insert-bg', text: 'text-insert', label: 'inserted', sign: '+' },
  deleted: { bg: 'bg-delete-bg', text: 'text-delete', label: 'deleted', sign: '−' },
}

export default function DiffBadge({ type, count, size = 'md' }) {
  const v = VARIANTS[type] || VARIANTS.matched
  const pad = size === 'sm' ? 'px-1.5 py-0.5 text-[11px]' : 'px-2 py-1 text-xs'
  return (
    <span className={`inline-flex items-center gap-1 rounded-md font-mono font-medium ${pad} ${v.bg} ${v.text}`}>
      <span>{v.sign}</span>
      <span>{count}</span>
      <span className="opacity-60 font-body">{v.label}</span>
    </span>
  )
}
