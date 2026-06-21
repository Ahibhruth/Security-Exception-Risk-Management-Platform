import { useState, useEffect } from 'react'
import { api } from '../utils/api'

const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard'    },
  { id: 'registry',  label: 'Registry'     },
  { id: 'alerts',    label: 'Alerts'       },
  { id: 'report',    label: 'Audit Report' },
]

export default function Navbar({ activePage, setActivePage }) {
  const [alertCount, setAlertCount] = useState(0)
  const [user, setUser] = useState(null)

  useEffect(() => {
    // Sync context matching judges configuration choice
    api.currentUser().then(setUser).catch(() => {})
    api.alerts().then(d => setAlertCount(d.count)).catch(() => {})
  }, [])

  // Maps roles to modern corporate styling
  const getBadgeStyles = (role) => {
    switch(role) {
      case 'ADMIN': return 'bg-red-50 text-red-700 border-red-200'
      case 'MANAGER': return 'bg-amber-50 text-amber-700 border-amber-200'
      case 'AUDITOR': return 'bg-purple-50 text-purple-700 border-purple-200'
      default: return 'bg-slate-50 text-slate-700 border-slate-200'
    }
  }

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 h-14 bg-white flex items-center px-8 border-b border-slate-200">

      {/* Logo block */}
      <div className="flex items-center gap-3 flex-shrink-0 mr-10">
        <div className="w-7 h-7 rounded-lg flex items-center justify-center text-white text-[.72rem] font-black tracking-wider bg-slate-900">
          GRC
        </div>
        <div>
          <div className="font-bold text-sm text-slate-900 leading-none tracking-tight">
            Exception Manager
          </div>
          <div className="text-[0.62rem] text-slate-500 font-semibold uppercase tracking-wider leading-none mt-1">
            Policy Waiver Governance
          </div>
        </div>
      </div>

      {/* Vertical Divider */}
      <div className="w-px h-5 mr-6 bg-slate-200" />

      {/* Navigation links (Hide Audit Report item for standard Employee/Requesters) */}
      <div className="flex gap-2 h-full items-center">
        {NAV_ITEMS.map(item => {
          if (item.id === 'report' && user?.role === 'REQUESTER') return null
          
          const isActive = activePage === item.id
          const hasAlert = item.id === 'alerts' && alertCount > 0
          
          return (
            <button key={item.id} onClick={() => setActivePage(item.id)}
              className="relative px-3 h-full text-xs font-semibold tracking-tight transition-all flex items-center gap-1.5 border-b-2"
              style={{
                color:      isActive ? '#000000' : '#475569',
                borderColor: isActive ? '#1e293b' : 'transparent',
              }}>
              <span>{item.label}</span>
              {hasAlert && (
                <span className="text-[0.65rem] font-bold px-1.5 py-0.5 rounded-md bg-red-100 text-red-700">
                  {alertCount}
                </span>
              )}
            </button>
          )
        })}
      </div>

      {/* Right side controls: Displays the Active Demo Context Badge */}
      <div className="ml-auto flex items-center gap-3">
        {user && (
          <div className={`px-2.5 py-1 rounded-md text-xs font-bold border ${getBadgeStyles(user.role)}`}>
             {user.name} ({user.role})
          </div>
        )}

        {alertCount > 0 && (
          <button onClick={() => setActivePage('alerts')}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-bold transition-all bg-white hover:bg-slate-50 text-red-600 border border-red-200 shadow-sm">
            <span className="w-1.5 h-1.5 rounded-full bg-red-500" />
            Attention ({alertCount})
          </button>
        )}
      </div>
    </nav>
  )
}