import { useEffect, useState } from 'react'
import { PriorityBadge, StatusBadge, RiskBadge } from './Badge'
import ScoreBar from './ScoreBar'
import { fmtType } from '../utils/helpers'

// Updated child field container to force high-visibility dark black text styles
function Field({ label, children }) {
  return (
    <div>
      <div className="text-[.62rem] font-semibold tracking-widest uppercase text-ink4 mb-1">{label}</div>
      <div className="text-[.82rem] font-bold" style={{ color: '#000000' }}>{children}</div>
    </div>
  )
}

// ⚡ DEFENSIVE PROPS: Accepts any prop naming style from the parent component layout
export default function Modal({ id, exc_id, exception_id, excId, onClose }) {
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)

  // Consolidate whichever prop variation was actually passed down
  const activeId = excId || id || exc_id || exception_id

  useEffect(() => {
    if (!activeId) return
    setLoading(true)
    fetch(`/api/exception/${activeId}`)
      .then(r => r.json())
      .then(d => { setData(d); setLoading(false) })
      .catch(() => setLoading(false))
  }, [activeId])

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  return (
    // Fixed wrapper to force visual centering without user needing to scroll down the page
    <div className="fixed inset-0 z-[9999] flex items-center justify-center p-4"
      style={{ background: 'rgba(17,24,39,0.45)', backdropFilter: 'blur(3px)' }}
      onClick={e => e.target === e.currentTarget && onClose()}>

      {/* Main card box constrained cleanly inside the viewport height limits */}
      <div className="w-full max-w-2xl max-h-[85vh] overflow-y-auto rounded-2xl bg-white flex flex-col"
        style={{ border: '1px solid #e5e7ef', boxShadow: '0 20px 50px rgba(0,0,0,0.12), 0 4px 12px rgba(0,0,0,0.06)' }}>

        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 sticky top-0 bg-white z-10"
          style={{ borderBottom: '1px solid #e5e7ef' }}>
          <div>
            <div className="text-[.62rem] font-semibold tracking-widest uppercase text-ink4 mb-0.5">Exception Detail</div>
            {/* Main title text changed to deep black */}
            <div className="font-bold text-[1rem] tracking-tight" style={{ color: '#000000' }}>{activeId}</div>
          </div>
          <button onClick={onClose}
            className="w-8 h-8 rounded-lg flex items-center justify-center text-ink3 hover:text-ink hover:bg-surf2 transition-all text-base font-medium">
            ✕
          </button>
        </div>

        {/* Content Body */}
        <div className="px-6 py-5 overflow-y-auto">
          {loading ? (
            <div className="flex justify-center py-12">
              <div className="w-7 h-7 rounded-full border-2 animate-spin"
                style={{ borderColor: '#e5e7ef', borderTopColor: '#2563eb' }} />
            </div>
          ) : !data ? (
            <div className="text-ink4 text-center py-8 text-sm">Failed to load exception data.</div>
          ) : (
            <>
              {/* Badges + score */}
              <div className="flex items-center gap-2 mb-6 flex-wrap">
                <PriorityBadge value={data.final_priority} />
                <StatusBadge   value={data.status} />
                <RiskBadge     value={data.risk_level} />
                <div className="ml-auto flex items-center gap-2">
                  <span className="text-[.68rem] text-ink4 font-medium">Risk Score</span>
                  <ScoreBar value={data.ensemble_score || 0} />
                </div>
              </div>

              {/* Fields grid displaying all attributes in clear dark text formatting */}
              <div className="grid grid-cols-2 gap-x-6 gap-y-4 mb-5 p-4 rounded-xl"
                style={{ background: '#f7f8fa', border: '1px solid #e5e7ef' }}>
                <Field label="Exception Type">{fmtType(data.type)}</Field>
                <Field label="Requester">{data.requester}</Field>
                <Field label="Approver">{data.approver || '—'}</Field>
                <Field label="Department">{data.department}</Field>
                <Field label="Start Date">{data.start_date}</Field>
                <Field label="End Date">
                  <span style={{ color: data.is_overdue ? '#dc2626' : '#000000', fontWeight: 700 }}>
                    {data.end_date}{data.is_overdue ? '   OVERDUE' : ''}
                  </span>
                </Field>
                <Field label="Duration">{data.duration_days} days</Field>
                <Field label="Renewals">{data.renewal_count || 0}</Field>
                <Field label="Last Review">{data.last_review_date || '—'}</Field>
                <Field label="Days Since Review">{data.days_since_review ?? '—'}</Field>
              </div>

              {/* Justification text box block adjusted to deep solid black */}
              <div className="mb-4">
                <div className="text-[.62rem] font-semibold tracking-widest uppercase text-ink4 mb-1.5">Justification</div>
                <div className="p-3.5 rounded-xl text-[.82rem] font-semibold leading-relaxed"
                  style={{ background: '#f7f8fa', border: '1px solid #e5e7ef', color: '#000000' }}>
                  {data.justification || 'No justification provided.'}
                </div>
              </div>

              {/* Related policy */}
              <div className="mb-4">
                <div className="text-[.62rem] font-semibold tracking-widest uppercase text-ink4 mb-1.5">Related Policy</div>
                <div className="text-[.82rem] font-bold" style={{ color: '#2563eb' }}>{data.related_policy || data.policy_id}</div>
              </div>

              {/* Risk alerts logs */}
              {data.alerts && data.alerts.length > 0 && (
                <div className="mb-4">
                  <div className="text-[.62rem] font-semibold tracking-widest uppercase text-ink4 mb-2">Risk Alerts</div>
                  <div className="flex flex-col gap-1.5">
                    {data.alerts.map((a, i) => (
                      <div key={i} className="px-3.5 py-2.5 rounded-lg text-[.75rem] font-bold leading-snug"
                        style={{ background: '#fef2f2', color: '#991b1b', border: '1px solid #fecaca' }}>
                        {a.message || a}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Recommendations */}
              {data.recommendation && (
                <div className="p-3.5 rounded-xl mb-3"
                  style={{ background: '#fffbeb', border: '1px solid #fde68a' }}>
                  <div className="text-[.62rem] font-semibold tracking-widest uppercase mb-1.5"
                    style={{ color: '#92400e' }}>Recommendation</div>
                  <div className="text-[.82rem] font-bold leading-snug" style={{ color: '#78350f' }}>
                    {data.recommendation}
                  </div>
                </div>
              )}

              {/* Ground truth anomaly panel logs */}
              {data.is_anomaly === 1 && (
                <div className="p-3.5 rounded-xl"
                  style={{ background: '#fef2f2', border: '1px solid #fecaca' }}>
                  <div className="text-[.62rem] font-semibold tracking-widest uppercase mb-1.5"
                    style={{ color: '#991b1b' }}>
                    Ground Truth Anomaly: {data.anomaly_type} ({data.severity})
                  </div>
                  <div className="text-[0.8rem] font-semibold leading-snug" style={{ color: '#b91c1c' }}>
                    {data.explanation}
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}