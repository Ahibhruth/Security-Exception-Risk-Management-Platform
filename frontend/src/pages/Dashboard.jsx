import { useEffect, useState } from 'react'
import KPICard from '../components/KPICard'
import PlotlyChart from '../components/PlotlyChart'
import Spinner from '../components/Spinner'
import { api } from '../utils/api'

function SectionLabel({ children }) {
  return (
    <div className="text-[.68rem] font-semibold tracking-widest uppercase text-ink4 mb-3">{children}</div>
  )
}

function ChartCard({ title, children }) {
  return (
    <div className="rounded-xl bg-white p-5" style={{ border: '1px solid #e5e7ef', boxShadow: '0 1px 3px rgba(0,0,0,.04)' }}>
      <div className="text-[.72rem] font-semibold text-ink3 mb-4 tracking-wide">{title}</div>
      {children}
    </div>
  )
}

export default function Dashboard() {
  const [summary,  setSummary]  = useState(null)
  const [charts,   setCharts]   = useState({})
  const [loading,  setLoading]  = useState(true)

  useEffect(() => {
    Promise.all([
      api.summary(),
      api.chart('status_donut'),
      api.chart('priority_bar'),
      api.chart('score_distribution'),
      api.chart('timeline'),
      api.chart('risk_heatmap'),
    ]).then(([sum, status, priority, scoreDist, timeline, heatmap]) => {
      setSummary(sum)
      setCharts({ status, priority, scoreDist, timeline, heatmap })
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  if (loading) return <Spinner />

  const RISK_COLORS = { CRITICAL: '#dc2626', HIGH: '#c2410c', MEDIUM: '#b45309', LOW: '#059669' }

  return (
    <div className="fade-in-up">

      {/* Page header */}
      <div className="mb-7">
        <h1 className="font-bold text-[1.25rem] text-black tracking-tight">
          Exception Portfolio Overview
        </h1>
        <p className="text-[.78rem] text-black mt-1">
          Reference date: {summary?.report_date} &nbsp;&middot;&nbsp; {summary?.total} total exceptions tracked
        </p>
      </div>

      {/* KPI Grid - Updated to a 7-column layout variant to hold Rule 4 cleanly */}
      <div className="mb-2">
        <SectionLabel>Key Metrics</SectionLabel>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-7 gap-3.5 mb-7">
        <KPICard label="Critical Open"      value={summary?.critical_open}       accent="red"    icon="!" sub="Immediate action needed" />
        <KPICard label="Overdue Active"     value={summary?.overdue_not_revoked} accent="red"    icon="!" sub="Past end date, not revoked" />
        <KPICard label="Expiring (30 days)" value={summary?.expiring_soon}       accent="amber"  icon="~" sub="Renewal decision required" />
        <KPICard label="Pending Review"     value={summary?.pending_review}      accent="violet" icon="?" sub="Awaiting approver action" />
        <KPICard label="Active Exceptions"  value={summary?.active}              accent="blue"   icon="+" sub={` total`} />
        
        {/* Rule 4 KPI Additions */}
        <KPICard label="Auto Revoked"       value={summary?.auto_revoked}        accent="red"    icon="x" sub="Expired counter tracks" />
        <KPICard label="Policy Review Req"  value={summary?.policy_review}       accent="amber"  icon="i" sub="Exceeded 3+ renewals" />
      </div>

      {/* Secondary row */}
      <div className="mb-2">
        <SectionLabel>At a Glance</SectionLabel>
      </div>
      <div className="grid grid-cols-3 gap-3.5 mb-7">
        <div className="rounded-xl bg-white p-5" style={{ border: '1px solid #e5e7ef', boxShadow: '0 1px 3px rgba(0,0,0,.04)' }}>
          <div className="text-[.7rem] font-semibold text-ink4 tracking-wide mb-1">Anomaly Rate</div>
          <div className="font-black text-[2rem] leading-none mb-1" style={{ color: '#059669' }}>
            {summary?.anomaly_rate}%
          </div>
          <div className="text-[.7rem] text-ink4 font-light">of registry flagged as at-risk</div>
          <div className="mt-3 h-1 rounded-full" style={{ background: '#e5e7ef' }}>
            <div className="h-full rounded-full" style={{ width: summary?.anomaly_rate+'%', background: '#059669', opacity: .5 }} />
          </div>
        </div>

        <div className="rounded-xl bg-white p-5" style={{ border: '1px solid #e5e7ef', boxShadow: '0 1px 3px rgba(0,0,0,.04)' }}>
          <div className="text-[.7rem] font-semibold text-ink4 tracking-wide mb-1">Average Risk Score</div>
          <div className="font-black text-[2rem] leading-none mb-1" style={{ color: '#2563eb' }}>
            {summary?.avg_risk_score}
          </div>
          <div className="text-[.7rem] text-ink4 font-light">out of 100 — ensemble model</div>
          <div className="mt-3 h-1 rounded-full" style={{ background: '#e5e7ef' }}>
            <div className="h-full rounded-full" style={{ width: summary?.avg_risk_score+'%', background: '#2563eb', opacity: .4 }} />
          </div>
        </div>

        <div className="rounded-xl bg-white p-5" style={{ border: '1px solid #e5e7ef', boxShadow: '0 1px 3px rgba(0,0,0,.04)' }}>
          <div className="text-[.7rem] font-semibold text-ink4 tracking-wide mb-3">By Risk Level</div>
          {summary?.by_risk && Object.entries(summary.by_risk).map(([k, v]) => {
            const color = RISK_COLORS[k] || '#6b7280'
            const pct = summary.total > 0 ? Math.round((v / summary.total) * 100) : 0
            return (
              <div key={k} className="flex items-center gap-2.5 mb-2.5 last:mb-0">
                <div className="w-14 text-[.65rem] font-bold" style={{ color }}>{k}</div>
                <div className="flex-1 h-1.5 rounded-full" style={{ background: '#e5e7ef' }}>
                  <div className="h-full rounded-full" style={{ width: pct+'%', background: color, opacity: .7 }} />
                </div>
                <div className="text-[.65rem] text-ink4 w-5 text-right tabular-nums">{v}</div>
              </div>
            )
          })}
        </div>
      </div>

      {/* Charts row 1 */}
      <div className="mb-2">
        <SectionLabel>Distribution Analysis</SectionLabel>
      </div>
      <div className="grid grid-cols-2 gap-4 mb-4">
        <ChartCard title="Exception Status Distribution">
          <PlotlyChart chartData={charts.status} height={240} />
        </ChartCard>
        <ChartCard title="Risk Priority Breakdown">
          <PlotlyChart chartData={charts.priority} height={240} />
        </ChartCard>
      </div>

      {/* Charts row 2 */}
      <div className="grid grid-cols-2 gap-4 mb-4">
        <ChartCard title="Risk Score Distribution">
          <PlotlyChart chartData={charts.scoreDist} height={240} />
        </ChartCard>
        <ChartCard title="Exception Creation Timeline">
          <PlotlyChart chartData={charts.timeline} height={240} />
        </ChartCard>
      </div>

      {/* Heatmap */}
      <div className="mb-2">
        <SectionLabel>Risk Heatmap</SectionLabel>
      </div>
      <ChartCard title="Average Risk Score by Department and Exception Type">
        <PlotlyChart chartData={charts.heatmap} height={320} />
      </ChartCard>
    </div>
  )
}