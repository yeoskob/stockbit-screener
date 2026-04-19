const SIG_COLOR = { 'STRONG BUY': '#1D9E75', 'EXIT': '#E24B4A' }

export default function AlertLog({ alerts }) {
  if (!alerts.length) return null
  return (
    <div className="border-t border-gray-800 bg-gray-900 px-4 py-2">
      <p className="text-[10px] uppercase tracking-widest text-gray-600 mb-1.5">Alert Log</p>
      <div className="flex gap-2 overflow-x-auto pb-1">
        {alerts.map((a, i) => {
          const color = SIG_COLOR[a.signal] || '#888'
          const time  = a.timestamp ? new Date(a.timestamp).toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : ''
          return (
            <div
              key={i}
              className="shrink-0 rounded-lg border px-3 py-1.5 text-xs"
              style={{ borderColor: color + '40', background: color + '15' }}
            >
              <span className="font-bold font-mono" style={{ color }}>{a.signal}</span>
              <span className="text-gray-300 ml-1.5 font-mono">{a.ticker}</span>
              <span className="text-gray-500 ml-1">@ {Number(a.price).toLocaleString('id-ID')}</span>
              {a.reasons?.length > 0 && (
                <span className="text-gray-600 ml-1">({a.reasons[0]})</span>
              )}
              <span className="text-gray-600 ml-1.5">{time}</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
