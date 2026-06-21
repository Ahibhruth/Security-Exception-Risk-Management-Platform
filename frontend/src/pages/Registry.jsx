import { useState, useEffect, useCallback } from 'react'
import { api } from '../utils/api'
import { fmtType } from '../utils/helpers'
import { PriorityBadge, StatusBadge, RiskBadge } from '../components/Badge'
import ScoreBar from '../components/ScoreBar'
import Modal from '../components/Modal'
import NewExceptionModal from '../components/NewExceptionModal'
import Spinner from '../components/Spinner'

const SEL_STYLE = {
  background: '#ffffff', color: '#374151',
  border: '1px solid #e5e7ef', fontFamily: 'Poppins, sans-serif',
  fontSize: '.78rem', fontWeight: 500,
}

function FilterSelect({ value, onChange, options, placeholder }) {
  return (
    <select value={value} onChange={e => onChange(e.target.value)}
      className="px-3 py-2 rounded-lg outline-none transition-all cursor-pointer font-poppins"
      style={{ ...SEL_STYLE, borderColor: value ? '#2563eb' : '#e5e7ef' }}>
      <option value="">{placeholder}</option>
      {options.map(o => (
        <option key={o.value ?? o} value={o.value ?? o}>{o.label ?? fmtType(String(o))}</option>
      ))}
    </select>
  )
}

const TH = ['ID', 'Type', 'Requester', 'Department', 'Status', 'Risk', 'Score', 'Priority', 'End Date', 'Actions', '']

export default function Registry({ setActivePage }) {
  const [rows,       setRows]       = useState([])
  const [total,      setTotal]      = useState(0)
  const [page,       setPage]       = useState(1)
  const [pages,      setPages]      = useState(1)
  const [loading,    setLoading]    = useState(true)
  const [selectedId, setSelectedId] = useState(null)
  const [opts,       setOpts]       = useState({})
  const [showCreate, setShowCreate] = useState(false)
  const [user,       setUser]       = useState(null) 

  const [filters, setFilters] = useState({
    search: '', status: '', risk: '', type: '', department: '', priority: ''
  })

  const load = useCallback(async (pg = page) => {
    setLoading(true)
    try {
      const d = await api.exceptions({ ...filters, page: pg, per_page: 50 })
      setRows(d.data); setTotal(d.total); setPages(d.pages)
    } finally { setLoading(false) }
  }, [filters, page])

  useEffect(() => { 
    api.currentUser().then(setUser).catch(() => {})
    api.filterOptions().then(setOpts).catch(() => {}) 
  }, [])
  
  useEffect(() => {
    const t = setTimeout(() => { setPage(1); load(1) }, 300)
    return () => clearTimeout(t)
  }, [filters])
  
  useEffect(() => { load(page) }, [page])

  const setFilter = (key, val) => setFilters(f => ({ ...f, [key]: val }))
  const clearAll  = () => setFilters({ search:'',status:'',risk:'',type:'',department:'',priority:'' })

  const approve = async id => { await api.approveException(id); load() }
  const renew   = async id => { await api.renewException(id);   load() }
  const revoke  = async id => { await api.revokeException(id);  load() }

  return (
    <div className="pt-20 px-8 pb-12 bg-slate-50 min-h-screen">
      
      {/* Search and Filtering Controls Section */}
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div className="flex flex-wrap items-center gap-2.5">
          <input 
            type="text" 
            placeholder="Search criteria..."
            value={filters.search}
            onChange={e => setFilter('search', e.target.value)}
            className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs font-medium outline-none text-slate-900 placeholder-slate-400 focus:border-slate-900 w-64"
          />
          {opts.statuses && <FilterSelect value={filters.status} onChange={v => setFilter('status', v)} options={opts.statuses} placeholder="Status" />}
          {opts.risk_levels && <FilterSelect value={filters.risk} onChange={v => setFilter('risk', v)} options={opts.risk_levels} placeholder="Risk" />}
          {opts.departments && <FilterSelect value={filters.department} onChange={v => setFilter('department', v)} options={opts.departments} placeholder="Department" />}
        </div>

        {/* Action Controls: Ensure all roles except Auditor can trigger waiver creations */}
        {user?.role !== 'AUDITOR' && (
          <button 
            onClick={() => setShowCreate(true)}
            className="bg-slate-900 text-white px-4 py-2 rounded-lg text-xs font-bold shadow-sm hover:bg-slate-800 transition-all"
          >
            + New Exception
          </button>
        )}
      </div>

      {/* Main Records Data Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-x-auto">
        {loading ? (
          <div className="py-20 flex justify-center"><Spinner /></div>
        ) : (
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50/70">
                {TH.map(th => <th key={th} className="px-5 py-3 text-[0.68rem] font-bold text-slate-500 uppercase tracking-wider">{th}</th>)}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map(row => (
                <tr key={row.exception_id} className="hover:bg-slate-50/50 transition-colors">
                  <td className="px-5 py-3 text-xs font-bold text-slate-900">{row.exception_id}</td>
                  <td className="px-5 py-3 text-xs text-slate-600 font-medium">{fmtType(row.type)}</td>
                  <td className="px-5 py-3 text-xs text-slate-600 font-medium">{row.requester}</td>
                  <td className="px-5 py-3 text-xs text-slate-500 font-medium">{row.department}</td>
                  <td className="px-5 py-3 text-xs"><StatusBadge value={row.status} /></td>
                  <td className="px-5 py-3 text-xs"><RiskBadge value={row.risk_level} /></td>
                  <td className="px-5 py-3 text-xs w-28"><ScoreBar value={row.ensemble_score} /></td>
                  <td className="px-5 py-3 text-xs"><PriorityBadge value={row.final_priority} /></td>
                  <td className="px-5 py-3 text-xs text-slate-500 font-medium">{row.end_date}</td>
                  
                  {/* Action Segment - Fully Dynamic RBAC Implementation */}
                  <td className="px-5 py-3 text-xs whitespace-nowrap">
                    <div className="flex items-center gap-1.5">
                      
                      {/* Approve Button Guard Gate */}
                      {(user?.role === 'ADMIN' || user?.role === 'MANAGER') && row.status === 'PENDING_REVIEW' && (
                        <button onClick={() => approve(row.exception_id)} className="bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 text-emerald-700 font-bold px-2.5 py-1 rounded-md transition-all">
                          Approve
                        </button>
                      )}

                      {/* Revoke Button Guard Gate */}
                      {user?.role === 'ADMIN' && row.status === 'ACTIVE' && (
                        <button onClick={() => revoke(row.exception_id)} className="bg-red-50 hover:bg-red-100 border border-red-200 text-red-700 font-bold px-2.5 py-1 rounded-md transition-all">
                          Revoke
                        </button>
                      )}

                      {/* Renewal Action Item - Restricted to the owner or a manager/admin control override */}
                      {(user?.role === 'ADMIN' || user?.role === 'MANAGER' || user?.name === row.requester) && row.status === 'EXPIRED' && (
                        <button onClick={() => renew(row.exception_id)} className="bg-blue-50 hover:bg-blue-100 border border-blue-200 text-blue-700 font-bold px-2.5 py-1 rounded-md transition-all">
                          Renew
                        </button>
                      )}

                      {/* Read-Only Fallback view for Details */}
                      <button onClick={() => setSelectedId(row.exception_id)} className="text-slate-600 font-semibold hover:bg-slate-100 border border-slate-200 px-2.5 py-1 rounded-md transition-all bg-white ml-1">
                        Details
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr>
                  <td colSpan={TH.length} className="text-center py-12 text-xs font-medium text-slate-400">
                    No exceptions found for current active clearance profile.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        )}
      </div>

      {/* Embedded Modal Routing Layouts */}
      {showCreate && <NewExceptionModal open={showCreate} onClose={() => setShowCreate(false)} onSuccess={() => load(1)} />}
      
      {/* Dynamic Data Detail Modal Trigger with Defensive Prop Fallbacks */}
      {selectedId && (
        <Modal 
          id={selectedId} 
          exc_id={selectedId}
          exception_id={selectedId}
          onClose={() => setSelectedId(null)} 
        />
      )}
    </div>
  )
}