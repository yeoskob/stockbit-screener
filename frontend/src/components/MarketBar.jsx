import { useState, useEffect } from 'react'

export default function MarketBar({ totalForeign, wsStatus, onEditWatchlist }) {
  const [time, setTime] = useState(new Date())
  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000)
    return () => clearInterval(t)
  }, [])

  const wibTime = time.toLocaleTimeString('id-ID', { timeZone: 'Asia/Jakarta', hour12: false })
  const isOpen  = (() => {
    const h = time.toLocaleString('id-ID', { timeZone: 'Asia/Jakarta', hour: 'numeric', hour12: false })
    const hr = parseInt(h)
    return hr >= 9 && hr < 15
  })()

  const fColor = totalForeign >= 0 ? 'text-green-400' : 'text-red-400'
  const fSign  = totalForeign >= 0 ? '+' : ''

  return (
    <div className="bg-gray-900 border-b border-gray-800 px-4 py-2 flex items-center justify-between text-sm">
      <div className="flex items-center gap-4">
        <span className="font-mono text-gray-300">{wibTime} <span className="text-gray-500">WIB</span></span>
        <span className={`text-xs px-2 py-0.5 rounded font-semibold ${isOpen ? 'bg-green-900 text-green-300' : 'bg-gray-800 text-gray-500'}`}>
          {isOpen ? 'MARKET OPEN' : 'MARKET CLOSED'}
        </span>
        <span className="text-gray-500">Foreign today:
          <span className={`ml-1 font-mono font-semibold ${fColor}`}>
            {fSign}{totalForeign.toFixed(2)}B
          </span>
        </span>
      </div>
      <div className="flex items-center gap-3">
        <span className={`text-xs font-semibold ${wsStatus === 'connected' ? 'text-green-400' : 'text-red-400'}`}>
          ● {wsStatus}
        </span>
        <button
          onClick={onEditWatchlist}
          className="text-xs text-gray-400 hover:text-gray-200 border border-gray-700 hover:border-gray-500 px-2 py-1 rounded transition-colors"
        >
          Edit Watchlist
        </button>
      </div>
    </div>
  )
}
