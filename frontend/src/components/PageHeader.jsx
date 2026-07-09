export default function PageHeader({ eyebrow, title, description, action }) {
  return (
    <div className="flex items-start justify-between gap-6 mb-8">
      <div>
        {eyebrow && <p className="text-xs font-mono uppercase tracking-widest text-primary mb-1">{eyebrow}</p>}
        <h1 className="text-2xl font-display font-semibold text-ink">{title}</h1>
        {description && <p className="text-sm text-inkmuted mt-1 max-w-xl">{description}</p>}
      </div>
      {action}
    </div>
  )
}
