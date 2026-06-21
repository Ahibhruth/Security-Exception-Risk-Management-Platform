import { useEffect, useState } from 'react'
import { api } from '../utils/api'
import Spinner from '../components/Spinner'

function lineStyle(line) {
  if (line.startsWith('='))
    return { color: '#334155', userSelect: 'none', letterSpacing: '0.2em' }
  
  if (/^[A-Z\s&]+$/.test(line) && line.trim().length > 3)
    return { color: '#38bdf8', fontWeight: 700, marginTop: '16px', display: 'block', fontSize: '.85rem', letterSpacing: '0.05em' }
  
  if (line.startsWith('  ->'))
    return { color: '#34d399', fontWeight: 600 }
  
  if (line.includes('CRITICAL') || line.includes('REVOKE'))
    return { color: '#f87171', fontWeight: 700 }
  
  if (line.includes('HIGH RISK') || (line.includes('HIGH') && !line.includes('HIGHLIGHT')))
    return { color: '#fb923c', fontWeight: 600 }
  
  if (line.includes('MEDIUM'))
    return { color: '#fbbf24', fontWeight: 600 }
  
  if (/^\s+\d+\./.test(line))
    return { color: '#c084fc', fontWeight: 500 }
  
  return { color: '#cbd5e1' }
}

const FRAMEWORKS = ['NIST AC-2', 'NIST PL-4', 'GDPR Art.25', 'CIS Control 1.1']

export default function AuditReport() {
  const [report,  setReport]  = useState('')
  const [loading, setLoading] = useState(true)
  const [copied,  setCopied]  = useState(false)
  const [liveTime, setLiveTime] = useState('')

  const load = () => {
    setLoading(true)
    api.auditReport()
      .then(d => { 
        setReport(d.report)
        // Set the live generation timestamp at moment of runtime fetching
        const now = new Date()
        const formattedDate = now.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })
        const formattedTime = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: true })
        setLiveTime(`Report Generated: ${formattedDate} | Time: ${formattedTime}`)
        setLoading(false) 
      })
      .catch(() => setLoading(false))
  }
  
  useEffect(() => { load() }, [])

  const copy = () => {
    navigator.clipboard.writeText(report).then(() => {
      setCopied(true); setTimeout(() => setCopied(false), 2000)
    })
  }

  const download = () => {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([report], { type: 'text/plain' }))
    a.download = 'grc_audit_report.txt'; a.click()
  }

  // Filter out any stale static timestamp strings provided directly inside the plaintext block
  const cleanedReportLines = report.split('\n').filter(line => !line.startsWith('Report') && !line.startsWith('Time'))

  return (
    <div className="font-sans antialiased text-slate-900">

      {/* Header Panel */}
      <div className="flex items-center justify-between mb-6 flex-wrap gap-4">
        <div>
          <h1 className="font-bold text-xl text-slate-900 tracking-tight">Audit Report</h1>
          {/* Live, human-readable dynamic date marker subtitle */}
          <p className="text-xs text-slate-500 mt-0.5 font-semibold font-mono text-indigo-600">
            {loading ? 'Synchronizing timeline data...' : liveTime}
          </p>
        </div>
        
        {/* Actions Button Row */}
        <div className="flex gap-2">
          <button onClick={load}
            className="px-4 py-2 rounded-lg text-xs font-bold transition-all bg-white hover:bg-slate-50 text-slate-800 border border-slate-300 shadow-sm">
            Regenerate
          </button>
          
          <button onClick={copy}
            className="px-4 py-2 rounded-lg text-xs font-bold transition-all shadow-sm"
            style={{
              background: copied ? '#10b981' : '#ffffff',
              border: `1px solid ${copied ? '#10b981' : '#cbd5e1'}`,
              color: copied ? '#ffffff' : '#334155',
            }}>
            {copied ? '✓ Copied' : 'Copy Plaintext'}
          </button>
          
          <button onClick={download}
            className="px-4 py-2 rounded-lg text-xs font-bold transition-all bg-slate-900 hover:bg-slate-800 text-white shadow-sm">
            Download Document
          </button>
        </div>
      </div>

      {/* Framework Meta Tags */}
      <div className="flex gap-1.5 mb-6 flex-wrap">
        {FRAMEWORKS.map(f => (
          <span key={f} className="px-2.5 py-1 rounded-md text-[0.68rem] font-bold tracking-wide uppercase bg-slate-100 border border-slate-200 text-slate-700">
            {f}
          </span>
        ))}
      </div>

      {/* Structured File Log Browser Box */}
      <div className="bg-slate-950 rounded-xl overflow-hidden border border-slate-800 shadow-xl">

        {/* Workspace Document File Tab Row */}
        <div className="flex items-center px-4 py-2.5 border-b border-slate-800 bg-slate-900">
          <div className="flex items-center gap-2 bg-slate-950 border border-slate-800 px-3 py-1 rounded-md">
            <span className="text-[0.68rem] text-sky-400 font-mono">📄</span>
            <span className="text-[0.72rem] text-slate-200 font-mono font-semibold">grc_audit_report.txt</span>
          </div>
          <div className="ml-auto text-[0.65rem] uppercase tracking-widest text-slate-500 font-bold">System Log &bull; Read Only</div>
        </div>

        {/* Core Text Output Stream */}
        {loading ? (
          <div className="bg-slate-950 py-20 flex items-center justify-center">
            <Spinner />
          </div>
        ) : (
          <div className="p-5 font-mono text-[0.78rem] leading-[1.75] overflow-x-auto selection:bg-slate-800 selection:text-white"
            style={{ maxHeight: '68vh', overflowY: 'auto' }}>
            {cleanedReportLines.map((line, i) => (
              <div key={i} style={lineStyle(line)}>
                {line || '\u00a0'}
              </div>
            ))}
          </div>
        )}
      </div>

    </div>
  )
}