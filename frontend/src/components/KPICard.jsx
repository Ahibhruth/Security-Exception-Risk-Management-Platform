import { useEffect, useState } from 'react'

function useCountUp(target, duration = 900) {
  const [value, setValue] = useState(0)
  useEffect(() => {
    if (target == null) return
    const start = Date.now()
    const tick = () => {
      const p = Math.min((Date.now() - start) / duration, 1)
      const eased = 1 - Math.pow(1 - p, 3)
      setValue(Math.round(eased * target))
      if (p < 1) requestAnimationFrame(tick)
    }
    requestAnimationFrame(tick)
  }, [target])
  return value
}

// Reconfigured accents into modern, clean corporate statuses
const PALETTES = {
  red:    { dot: '#dc2626', badgeBg: '#fef2f2', badgeText: '#991b1b' },
  amber:  { dot: '#d97706', badgeBg: '#fffbeb', badgeText: '#78350f' },
  blue:   { dot: '#2563eb', badgeBg: '#eff6ff', badgeText: '#1e40af' },
  green:  { dot: '#059669', badgeBg: '#f0fdf4', badgeText: '#065f46' },
  violet: { dot: '#7c3aed', badgeBg: '#f5f3ff', badgeText: '#4c1d95' },
}

export default function KPICard({ label, value, sub, accent = 'blue', icon, suffix = '' }) {
  const animated = useCountUp(typeof value === 'number' ? value : null)
  const c = PALETTES[accent] || PALETTES.blue

  return (
    <div className="bg-white rounded-xl p-5 border border-slate-200 shadow-sm transition-all duration-200 hover:border-slate-300">
      
      {/* Top Header Segment */}
      <div className="flex items-center justify-between mb-2">
        <div className="text-[0.68rem] font-bold tracking-wider text-slate-500 uppercase">
          {label}
        </div>
        {icon && (
          <div className="text-slate-400 w-5 h-5 flex items-center justify-center">
            {icon}
          </div>
        )}
      </div>

      {/* Primary Value Metric - Strong High-Contrast Black Text */}
      <div className="font-bold tracking-tight mb-2 flex items-baseline gap-1"
        style={{ fontSize: 'clamp(1.75rem, 2.5vw, 2.25rem)', color: '#000000' }}>
        <span>{typeof value === 'number' ? animated : (value ?? '—')}</span>
        {suffix && <span className="text-sm font-semibold text-slate-500">{suffix}</span>}
      </div>

      {/* Subtext and Context Badge Layout */}
      <div className="flex items-center gap-2 mt-2 pt-2 border-t border-slate-50">
        <div className="w-1.5 h-1.5 rounded-full flex-shrink-0" style={{ background: c.dot }} />
        <div className="text-[0.75rem] font-medium text-slate-600 truncate">
          {sub}
        </div>
      </div>

    </div>
  )
}