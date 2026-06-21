import { useState } from 'react'
import Navbar from './components/Navbar'
import Dashboard   from './pages/Dashboard'
import Registry    from './pages/Registry'
import Alerts      from './pages/Alerts'
import AuditReport from './pages/AuditReport'
import NewExceptionModal from './components/NewExceptionModal'

export default function App() {
  const [activePage, setActivePage] = useState('dashboard')
  const [showNewExceptionModal, setShowNewExceptionModal] = useState(false)

  const pages = {
    dashboard: <Dashboard />,
    registry:  <Registry  setActivePage={setActivePage} />,
    alerts:    <Alerts    />,
    report:    <AuditReport />,
  }

  return (
    <div className="min-h-screen font-poppins" style={{ background: '#f7f8fa' }}>
      <Navbar activePage={activePage} setActivePage={setActivePage} />
      <main className="pt-14 px-8 py-7 max-w-[1440px] mx-auto">
        {pages[activePage]}
      </main>
      <NewExceptionModal 
        open={showNewExceptionModal} 
        onClose={() => setShowNewExceptionModal(false)} 
        onSuccess={() => setShowNewExceptionModal(false)} 
      />
    </div>
  )
}
