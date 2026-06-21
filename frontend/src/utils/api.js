// src/utils/api.js

const BASE = import.meta.env.DEV ? 'http://localhost:5000' : ''

async function get(path) {
  const res = await fetch(BASE + path)
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`)
  return res.json()
}

export const api = {
  summary:       ()          => get('/api/summary'),
  exceptions:    (params={}) => get('/api/exceptions?' + new URLSearchParams(params)),
  exception:     (id)        => get(`/api/exception/${id}`),
  alerts:        ()          => get('/api/alerts'),
  filterOptions: ()          => get('/api/filters/options'),
  auditReport:   ()          => get('/api/report/audit'),
  chart:         (name)      => get(`/api/charts/${name}`),
  
  // Lightweight RBAC Demo Context
  currentUser:   ()          => get('/api/current-user'),

  // Data Mutations
  createException: (data) =>
    fetch(`${BASE}/api/exception/create`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(data)
    }).then(r => r.json()),

  approveException: (id) =>
    fetch(`${BASE}/api/exception/${id}/approve`, {
      method: "PUT"
    }).then(r => r.json()),

  renewException: (id) =>
    fetch(`${BASE}/api/exception/${id}/renew`, {
      method: "PUT"
    }).then(r => r.json()),

  revokeException: (id) =>
    fetch(`${BASE}/api/exception/${id}/revoke`, {
      method: "PUT"
    }).then(r => r.json()),
}