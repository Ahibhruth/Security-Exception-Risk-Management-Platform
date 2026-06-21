import { scoreColor } from '../utils/helpers'

// Destructure as 'value' to match what Registry.jsx is sending, 
// and default it to 0 just in case a database row is missing its score entirely.
export default function ScoreBar({ value = 0 }) {
  // Defensive check: If the value somehow isn't a valid number, fallback to 0
  const score = isNaN(Number(value)) ? 0 : Number(value)

  const color = scoreColor(score)
  const pct   = Math.round(score) + '%'
  
  return (
    <div className="flex items-center gap-2.5">
      <div className="w-20 h-1.5 rounded-full overflow-hidden" style={{ background: '#e5e7ef' }}>
        <div className="h-full rounded-full transition-all duration-500"
          style={{ width: pct, background: color }} />
      </div>
      <span className="text-[.72rem] font-bold tabular-nums" style={{ color, minWidth: '26px' }}>
        {Math.round(score)}
      </span>
    </div>
  )
}