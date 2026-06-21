import { useEffect, useRef } from 'react'

export default function PlotlyChart({ chartData, height = 260, className = '' }) {
  const ref = useRef(null)

  useEffect(() => {
    if (!chartData || !ref.current || !window.Plotly) return
    const layout = {
      ...chartData.layout,
      paper_bgcolor: 'transparent',
      plot_bgcolor:  'transparent',
      font: { family: 'Poppins, sans-serif', color: '#6b7280', size: 11 },
      margin: { l: 44, r: 16, t: 36, b: 40 },
      xaxis: { ...(chartData.layout?.xaxis || {}), gridcolor: '#f3f4f8', zerolinecolor: '#e5e7ef', tickfont: { color: '#9ca3af' } },
      yaxis: { ...(chartData.layout?.yaxis || {}), gridcolor: '#f3f4f8', zerolinecolor: '#e5e7ef', tickfont: { color: '#9ca3af' } },
      coloraxis: { ...(chartData.layout?.coloraxis || {}), colorbar: { tickfont: { color: '#6b7280' } } },
    }
    window.Plotly.react(ref.current, chartData.data, layout, {
      responsive: true,
      displayModeBar: false,
      scrollZoom: false,
    })
    return () => { if (ref.current) window.Plotly.purge(ref.current) }
  }, [chartData])

  return <div ref={ref} style={{ height }} className={className} />
}
