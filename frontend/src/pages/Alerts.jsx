import { useEffect, useState } from 'react'
import { api } from '../utils/api'
import { fmtType } from '../utils/helpers'
import { PriorityBadge } from '../components/Badge'
import Spinner from '../components/Spinner'
import Modal from '../components/Modal'

// Pure typographic and standard border configuration (no full-color accents)
const ALERT_CFG = {
  EXPIRING_SOON: { label: 'Expiring Soon',      labelColor: '#b45309' },
  OVERDUE:       { label: 'Overdue',            labelColor: '#b91c1c' },
  CRITICAL_RISK: { label: 'Critical Risk Score', labelColor: '#c2410c' },
}

const TABS = [
  { key: 'ALL',           label: 'All Alerts'    },
  { key: 'OVERDUE',       label: 'Overdue'       },
  { key: 'EXPIRING_SOON', label: 'Expiring Soon' },
  { key: 'CRITICAL_RISK', label: 'Critical Risk' },
]

export default function Alerts() {
  const [data,       setData]       = useState(null)
  const [loading,    setLoading]    = useState(true)
  const [filter,     setFilter]     = useState('ALL')
  const [selectedId, setSelectedId] = useState(null)

  useEffect(() => {
    api.alerts().then(d => { setData(d); setLoading(false) }).catch(() => setLoading(false))
  }, [])

  if (loading) return <Spinner />

  const alerts   = data?.alerts || []
  const filtered = filter === 'ALL' ? alerts : alerts.filter(a => a.alert_type === filter)
  const counts   = {
    ALL:           alerts.length,
    OVERDUE:       alerts.filter(a => a.alert_type === 'OVERDUE').length,
    EXPIRING_SOON: alerts.filter(a => a.alert_type === 'EXPIRING_SOON').length,
    CRITICAL_RISK: alerts.filter(a => a.alert_type === 'CRITICAL_RISK').length,
  }

  return (
    <div className="font-sans antialiased text-slate-900">

      {/* Header */}
      <div className="mb-6">
        <h1 className="font-bold text-xl text-slate-900 tracking-tight">Active Alerts</h1>
        <p className="text-xs text-slate-500 mt-0.5 font-medium">{data?.count} alerts require immediate operational review</p>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-3 gap-4 mb-6">
        {[
          { key: 'OVERDUE',       label: 'Overdue Exceptions',  color: '#dc2626' },
          { key: 'EXPIRING_SOON', label: 'Expiring This Month', color: '#d97706' },
          { key: 'CRITICAL_RISK', label: 'Critical Risk Open',  color: '#ea580c' },
        ].map(s => (
          <div key={s.key} className="rounded-xl p-5 bg-white border border-slate-200 shadow-sm">
            <div className="text-3xl font-bold tracking-tight mb-1" style={{ color: s.color }}>
              {counts[s.key]}
            </div>
            <div className="text-xs font-semibold text-slate-600">{s.label}</div>
          </div>
        ))}
      </div>

      {/* Navigation Tabs */}
      <div className="flex gap-1.5 mb-6 bg-slate-100 p-1 rounded-xl w-fit border border-slate-200">
        {TABS.map(tab => {
          const isActive = filter === tab.key
          return (
            <button key={tab.key} onClick={() => setFilter(tab.key)}
              className="flex items-center gap-2 px-4 py-1.5 rounded-lg text-xs font-semibold transition-all"
              style={{
                background: isActive ? '#1e293b' : 'transparent',
                color:      isActive ? '#ffffff' : '#475569',
              }}>
              {tab.label}
              <span className="text-[0.65rem] font-bold px-2 py-0.5 rounded-full min-w-[20px] text-center"
                style={{
                  background: isActive ? 'rgba(255,255,255,0.2)' : '#cbd5e1',
                  color:      isActive ? '#ffffff' : '#334155',
                }}>
                {counts[tab.key]}
              </span>
            </button>
          )
        })}
      </div>

      {/* List Container */}
      {filtered.length === 0 ? (
        <div className="bg-white rounded-xl p-14 text-center border border-slate-200 shadow-sm">
          <div className="w-10 h-10 rounded-full bg-slate-50 border border-slate-200 flex items-center justify-center text-slate-600 text-sm mx-auto mb-3">
            ✓
          </div>
          <div className="font-semibold text-slate-900 text-sm">No active alerts discovered</div>
          <div className="text-slate-500 text-xs mt-0.5 font-normal">All systems operating within defined policy guardrails.</div>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          {filtered.map((a, i) => {
            const cfg = ALERT_CFG[a.alert_type] || ALERT_CFG.CRITICAL_RISK
            return (
              <div key={i} className="bg-white rounded-xl p-4 flex items-center justify-between gap-4 border border-slate-200 shadow-sm transition-all hover:border-slate-300">
                
                {/* Information block */}
                <div className="min-w-0 space-y-1">
                  <div className="flex items-center gap-2.5 flex-wrap">
                    <span className="font-bold text-sm text-black tracking-tight">{a.exception_id}</span>
                    <span className="text-[0.68rem] font-bold tracking-wide uppercase px-1.5 py-0.5 rounded bg-slate-50 border border-slate-200" style={{ color: cfg.labelColor }}>
                      {cfg.label}
                    </span>
                    <span className="text-[0.72rem] font-medium text-slate-600">
                      {fmtType(a.type)}
                    </span>
                  </div>
                  
                  <div className="text-xs text-slate-900 font-medium">
                    <span className="text-black font-semibold">{a.requester}</span>
                    <span className="text-slate-400 mx-1.5">•</span>
                    <span className="text-slate-700">{a.department}</span>
                    <span className="text-slate-400 mx-1.5">•</span>
                    <span className="text-slate-500 font-normal">{a.message}</span>
                  </div>
                </div>

                {/* Actions / Attributes Side Panel */}
                <div className="flex items-center gap-5 flex-shrink-0">
                  <div className="text-right">
                    <div className="text-[0.6rem] text-slate-400 uppercase tracking-widest font-bold">End Date</div>
                    <div className="text-xs font-bold text-slate-900 tabular-nums">{a.end_date}</div>
                  </div>
                  
                  <PriorityBadge value={a.severity} />
                  
                  <button onClick={() => setSelectedId(a.exception_id)}
                    className="px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 shadow-sm hover:shadow">
                    View
                  </button>
                </div>

              </div>
            )
          })}
        </div>
      )}

      {selectedId && <Modal excId={selectedId} onClose={() => setSelectedId(null)} />}
    </div>
  )
}