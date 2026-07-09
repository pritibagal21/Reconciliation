import { Link } from 'react-router-dom'

export default function VersionLadder({ dataset }) {
  const versions = [...(dataset.versions || [])].sort((a, b) => b.version_number - a.version_number)

  return (
    <div className="relative pl-6">
      <div className="absolute left-[9px] top-2 bottom-2 w-px bg-border" />
      <ul className="space-y-4">
        {versions.map((v) => (
          <li key={v.id} className="relative">
            <span className="absolute -left-6 top-1.5 w-[19px] h-[19px] rounded-full bg-surface border-2 border-primary flex items-center justify-center">
              <span className="w-1.5 h-1.5 rounded-full bg-primary" />
            </span>
            <Link
              to={`/dataset/${dataset.id}`}
              className="block rounded-lg border border-border bg-surface px-4 py-3 hover:border-primary/40 transition-colors focus-ring"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-sm font-medium text-ink">V{v.version_number}</span>
                <span className="text-xs text-inkmuted">{new Date(v.upload_timestamp).toLocaleDateString()}</span>
              </div>
              <p className="text-sm text-inkmuted mt-0.5 truncate">{v.original_filename}</p>
              <div className="flex items-center gap-3 mt-2 text-xs text-inkmuted font-mono">
                <span>{v.row_count} rows</span>
                <span>·</span>
                <span>{v.column_count} cols</span>
                {v.eda_report && (
                  <>
                    <span>·</span>
                    <span className={v.eda_report.quality_score >= 80 ? 'text-insert' : v.eda_report.quality_score >= 50 ? 'text-update' : 'text-delete'}>
                      {v.eda_report.quality_score}% quality
                    </span>
                  </>
                )}
              </div>
            </Link>
          </li>
        ))}
      </ul>
    </div>
  )
}
