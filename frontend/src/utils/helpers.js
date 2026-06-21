export function fmtType(t = '') {
  return t.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
}

export function scoreColor(s) {
  if (s >= 70) return '#dc2626'
  if (s >= 45) return '#c2410c'
  if (s >= 20) return '#b45309'
  return '#059669'
}

export function priorityColors(p) {
  const map = {
    CRITICAL: { bg: '#fef2f2', text: '#dc2626', border: '#fecaca' },
    HIGH:     { bg: '#fff7ed', text: '#c2410c', border: '#fed7aa' },
    MEDIUM:   { bg: '#fffbeb', text: '#b45309', border: '#fde68a' },
    LOW:      { bg: '#f0fdf4', text: '#059669', border: '#bbf7d0' },
  }
  return map[p] || map.LOW
}

export function statusColors(s) {
  const map = {
    ACTIVE:            { bg: '#f0fdf4', text: '#059669', border: '#bbf7d0' },
    EXPIRED:           { bg: '#fef2f2', text: '#dc2626', border: '#fecaca' },
    REVOKED:           { bg: '#f9fafb', text: '#6b7280', border: '#e5e7eb' },
    PENDING_REVIEW:    { bg: '#fffbeb', text: '#b45309', border: '#fde68a' },
    RENEWAL_REQUESTED: { bg: '#eff6ff', text: '#2563eb', border: '#bfdbfe' },
  }
  return map[s] || { bg: '#f9fafb', text: '#6b7280', border: '#e5e7eb' }
}

export function severityIcon(type) {
  const map = {
    EXPIRING_SOON: 'clock',
    OVERDUE:       'alert',
    CRITICAL_RISK: 'warning',
  }
  return map[type] || 'info'
}
