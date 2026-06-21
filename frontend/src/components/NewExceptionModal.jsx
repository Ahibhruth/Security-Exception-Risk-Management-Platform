import { useState } from "react"
import { api } from "../utils/api"

// Premium, high-contrast inputs that resolve all text visibility bugs naturally
const inputCls = "w-full px-3.5 py-2.5 rounded-lg text-xs font-medium bg-white text-slate-900 placeholder-slate-400 border border-slate-200 outline-none transition-all focus:border-slate-900 focus:ring-1 focus:ring-slate-900"

function Field({ label, required, children }) {
  return (
    <div className="flex flex-col gap-1.5">
      <label className="text-[0.68rem] font-bold text-slate-700 uppercase tracking-wider">
        {label}{required && <span className="text-red-500 ml-1">*</span>}
      </label>
      {children}
    </div>
  )
}

export default function NewExceptionModal({ open, onClose, onSuccess }) {
  const [form, setForm] = useState({
    requester: "", requester_email: "", department: "",
    type: "", justification: "", risk_level: "MEDIUM",
    start_date: "", end_date: ""
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState("")

  if (!open) return null

  const reset = () => setForm({
    requester: "", requester_email: "", department: "",
    type: "", justification: "", risk_level: "MEDIUM",
    start_date: "", end_date: ""
  })

  const submit = async () => {
    if (!form.requester || !form.department || !form.type || !form.end_date) {
      setError("Please fill in all required fields.")
      return
    }
    setError("")
    setSubmitting(true)
    try {
      await api.createException(form)
      onSuccess()
      onClose()
      reset()
    } catch {
      setError("Failed to submit. Please try again.")
    } finally {
      setSubmitting(false)
    }
  }

  const handleClose = () => { reset(); setError(""); onClose() }
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  const TYPES = [
    'admin_access', 'firewall_rule_open', 'encryption_waiver',
    'data_access_exception', 'dev_environment_access',
    'password_policy_waiver', 'network_access_exception'
  ]

  return (
    /* CRITICAL FIX: 
      - Changed to `fixed inset-0` to pin the backdrop directly to the glass of the window screen.
      - Added `z-[9999]` to guarantee it busts out on top of tables, sidebars, and sticky navbars.
    */
    <div className="fixed inset-0 flex items-center justify-center z-[9999] p-4 bg-slate-900/50 backdrop-blur-sm"
      onClick={e => e.target === e.currentTarget && handleClose()}>

      {/* The modal container card itself. Max-height set to 90vh with an internal body overflow scroll 
        so that even on low-resolution laptop screen sizes, the layout never pushes past the browser fold.
      */}
      <div className="bg-white rounded-xl w-full max-w-xl border border-slate-200 shadow-2xl flex flex-col max-h-[90vh] overflow-hidden animate-in fade-in zoom-in-95 duration-150">

        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 bg-white flex-shrink-0">
          <div>
            <div className="font-bold text-base text-slate-900 tracking-tight">New Exception Request</div>
            <div className="text-xs text-slate-500 font-medium mt-0.5">Submit a new policy waiver for review</div>
          </div>
          <button onClick={handleClose}
            className="w-8 h-8 rounded-lg flex items-center justify-center text-slate-400 hover:text-slate-600 hover:bg-slate-50 transition-colors text-sm font-semibold">
            ✕
          </button>
        </div>

        {/* Form Body Fields (Scrolls safely inside the locked window frame if text is long) */}
        <div className="px-6 py-5 bg-white overflow-y-auto flex-1">
          {error && (
            <div className="mb-4 px-3.5 py-2.5 rounded-lg text-xs font-semibold bg-red-50 text-red-700 border border-red-200">
              {error}
            </div>
          )}

          <div className="grid grid-cols-2 gap-4 mb-4">
            <Field label="Requester Name" required>
              <input className={inputCls} placeholder="e.g. John Doe"
                value={form.requester} onChange={e => set('requester', e.target.value)} />
            </Field>

            <Field label="Requester Email">
              <input type="email" className={inputCls} placeholder="john.doe@company.com"
                value={form.requester_email} onChange={e => set('requester_email', e.target.value)} />
            </Field>

            <Field label="Department" required>
              <input className={inputCls} placeholder="e.g. Engineering"
                value={form.department} onChange={e => set('department', e.target.value)} />
            </Field>

            <Field label="Exception Type" required>
              <select className={`${inputCls} cursor-pointer appearance-none`}
                value={form.type} onChange={e => set('type', e.target.value)}>
                <option value="">Select type...</option>
                {TYPES.map(t => (
                  <option key={t} value={t}>{t.replace(/_/g,' ').replace(/\b\w/g,c=>c.toUpperCase())}</option>
                ))}
              </select>
            </Field>

            <Field label="Risk Level">
              <select className={`${inputCls} cursor-pointer`}
                value={form.risk_level} onChange={e => set('risk_level', e.target.value)}>
                {['LOW','MEDIUM','HIGH','CRITICAL'].map(r => <option key={r}>{r}</option>)}
              </select>
            </Field>

            <Field label="Start Date">
              <input type="date" className={inputCls}
                value={form.start_date} onChange={e => set('start_date', e.target.value)} />
            </Field>

            <div className="col-span-2 grid grid-cols-2 gap-4">
              <Field label="End Date" required>
                <input type="date" className={inputCls}
                  value={form.end_date} onChange={e => set('end_date', e.target.value)} />
              </Field>
            </div>
          </div>

          <Field label="Justification">
            <textarea className={`${inputCls} resize-none`}
              placeholder="Provide a clear business justification for this exception request..."
              value={form.justification} onChange={e => set('justification', e.target.value)}
              rows={3} />
          </Field>
        </div>

        {/* Modal Action Buttons Footer */}
        <div className="flex justify-end gap-2 px-6 py-3 border-t border-slate-100 bg-slate-50 flex-shrink-0">
          <button onClick={handleClose} disabled={submitting}
            className="px-4 py-2 rounded-lg text-xs font-bold bg-white text-slate-700 border border-slate-300 shadow-sm hover:bg-slate-100 transition-all disabled:opacity-40">
            Cancel
          </button>
          <button onClick={submit} disabled={submitting}
            className="px-4 py-2 rounded-lg text-xs font-bold bg-slate-900 text-white shadow-sm hover:bg-slate-800 transition-all disabled:opacity-60">
            {submitting ? 'Submitting...' : 'Submit Request'}
          </button>
        </div>
      </div>
    </div>
  )
}