import { priorityColors, statusColors } from '../utils/helpers'

export function PriorityBadge({ value }) {
  const c = priorityColors(value)
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-[.68rem] font-semibold"
      style={{ background: c.bg, color: c.text, border: `1px solid ${c.border}` }}>
      {value}
    </span>
  )
}

export function StatusBadge({ value }) {
  const c = statusColors(value)
  return (
    <span className="inline-flex items-center px-2.5 py-0.5 rounded-md text-[.68rem] font-semibold"
      style={{ background: c.bg, color: c.text, border: `1px solid ${c.border}` }}>
      {value?.replace(/_/g, ' ')}
    </span>
  )
}

export function RiskBadge({ value }) {
  const c = priorityColors(value)
  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded text-[.65rem] font-semibold"
      style={{ background: c.bg, color: c.text, border: `1px solid ${c.border}` }}>
      {value}
    </span>
  )
}
