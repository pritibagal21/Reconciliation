import { NavLink } from 'react-router-dom'

const links = [
  { to: '/', label: 'Dashboard', end: true, icon: GridIcon },
  { to: '/upload', label: 'Upload', end: false, icon: UploadIcon },
  { to: '/history', label: 'History', end: false, icon: ClockIcon },
  { to: '/assistant', label: 'Assistant', end: false, icon: ChatIcon },
]

function ChatIcon(props) {
  return (
    <svg viewBox="0 0 20 20" fill="none" {...props}>
      <path d="M3.5 5.5C3.5 4.67157 4.17157 4 5 4H15C15.8284 4 16.5 4.67157 16.5 5.5V11.5C16.5 12.3284 15.8284 13 15 13H8.5L5.5 15.5V13H5C4.17157 13 3.5 12.3284 3.5 11.5V5.5Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
    </svg>
  )
}

function GridIcon(props) {
  return (
    <svg viewBox="0 0 20 20" fill="none" {...props}>
      <rect x="2.5" y="2.5" width="6" height="6" rx="1" stroke="currentColor" strokeWidth="1.5" />
      <rect x="11.5" y="2.5" width="6" height="6" rx="1" stroke="currentColor" strokeWidth="1.5" />
      <rect x="2.5" y="11.5" width="6" height="6" rx="1" stroke="currentColor" strokeWidth="1.5" />
      <rect x="11.5" y="11.5" width="6" height="6" rx="1" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  )
}

function UploadIcon(props) {
  return (
    <svg viewBox="0 0 20 20" fill="none" {...props}>
      <path d="M10 12.5V3.5M10 3.5L6.5 7M10 3.5L13.5 7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M3.5 13.5V15C3.5 15.8284 4.17157 16.5 5 16.5H15C15.8284 16.5 16.5 15.8284 16.5 15V13.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  )
}

function ClockIcon(props) {
  return (
    <svg viewBox="0 0 20 20" fill="none" {...props}>
      <circle cx="10" cy="10" r="7" stroke="currentColor" strokeWidth="1.5" />
      <path d="M10 6V10L12.5 11.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export default function Sidebar() {
  return (
    <aside className="w-60 shrink-0 bg-ink text-white/90 flex flex-col h-screen sticky top-0">
      <div className="px-6 py-6 border-b border-white/10">
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-primary" />
          <span className="font-display font-semibold text-lg tracking-tight text-white">Ledger</span>
        </div>
        <p className="text-xs text-white/40 mt-1 font-mono">version reconciliation</p>
      </div>

      <nav className="flex-1 px-3 py-4 space-y-1">
        {links.map(({ to, label, end, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors focus-ring ${
                isActive ? 'bg-white/10 text-white' : 'text-white/60 hover:text-white hover:bg-white/5'
              }`
            }
          >
            <Icon className="w-4 h-4" />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="px-6 py-4 border-t border-white/10">
        <p className="text-[11px] text-white/30 leading-relaxed">
          Every upload becomes a version.<br />Every pair of versions is reconciled.
        </p>
      </div>
    </aside>
  )
}
