const SIGNAL_STYLE = {
  'EXIT':       { bg: 'bg-red-950',    badge: 'bg-[#E24B4A] text-white',  text: 'text-[#E24B4A]' },
  'STRONG BUY': { bg: 'bg-green-950',  badge: 'bg-[#1D9E75] text-white',  text: 'text-[#1D9E75]' },
  'BUY SETUP':  { bg: 'bg-amber-950',  badge: 'bg-[#EF9F27] text-white',  text: 'text-[#EF9F27]' },
  'WATCH':      { bg: '',              badge: 'bg-[#378ADD] text-white',   text: 'text-[#378ADD]' },
  'CAUTION':    { bg: 'bg-orange-950', badge: 'bg-[#D85A30] text-white',  text: 'text-[#D85A30]' },
  'QUIET':      { bg: '',              badge: 'bg-gray-800 text-gray-500', text: 'text-gray-500'  },
  'WARMING UP': { bg: '',              badge: 'bg-gray-800 text-gray-600', text: 'text-gray-600'  },
}

function fmtPrice(n) {
  if (!n) return '—'
  return Number(n).toLocaleString('id-ID')
}

function fmtChange(n) {
  if (n == null) return '—'
  const color = n > 0 ? 'text-green-400' : n < 0 ? 'text-red-400' : 'text-gray-400'
  return <span className={color}>{n > 0 ? '+' : ''}{n.toFixed(2)}%</span>
}

export default function SignalTable({ signals, onRowClick, selectedTicker }) {
  if (!signals.length) {
    return (
      <div className="text-center text-gray-600 mt-16 text-sm">
        {signals.length === 0 ? 'Waiting for data… (warming up takes ~60s)' : ''}
      </div>
    )
  }

  return (
    <div className="rounded-xl border border-gray-800 overflow-hidden">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-800 text-gray-500 text-xs uppercase tracking-wider">
            <th className="px-3 py-2 text-left w-8">#</th>
            <th className="px-3 py-2 text-left">Ticker</th>
            <th className="px-3 py-2 text-left w-28">Signal</th>
            <th className="px-3 py-2 text-right">Price</th>
            <th className="px-3 py-2 text-right">Change</th>
            <th className="px-3 py-2 text-right hidden md:table-cell">Vol↑</th>
            <th className="px-3 py-2 text-right hidden md:table-cell">Bid→</th>
            <th className="px-3 py-2 text-right hidden lg:table-cell">For→</th>
          </tr>
        </thead>
        <tbody>
          {signals.map((s, i) => {
            const st = SIGNAL_STYLE[s.signal] || SIGNAL_STYLE['QUIET']
            const isSelected = s.ticker === selectedTicker
            const va = s.vol_accel   || {}
            const bp = s.bid_pressure || {}
            const fv = s.foreign_vel  || {}

            return (
              <tr
                key={s.ticker}
                onClick={() => onRowClick(s)}
                className={`border-b border-gray-800/50 cursor-pointer transition-colors
                  ${st.bg} ${isSelected ? 'ring-1 ring-inset ring-blue-600' : 'hover:bg-gray-800/40'}`}
              >
                <td className="px-3 py-2.5 text-gray-600 text-xs">{i + 1}</td>

                <td className="px-3 py-2.5">
                  <span className="font-semibold font-mono">{s.ticker}</span>
                </td>

                <td className="px-3 py-2.5">
                  <span className={`text-[11px] px-2 py-0.5 rounded font-bold ${st.badge}`}>
                    {s.signal}
                  </span>
                  {s.exit?.reasons?.length > 0 && (
                    <div className="text-[10px] text-gray-500 mt-0.5 truncate max-w-[120px]">
                      {s.exit.reasons[0]}
                    </div>
                  )}
                </td>

                <td className="px-3 py-2.5 text-right font-mono">{fmtPrice(s.price)}</td>

                <td className="px-3 py-2.5 text-right">{fmtChange(s.change_pct)}</td>

                <td className="px-3 py-2.5 text-right hidden md:table-cell">
                  <span className={va.accelerating ? 'text-green-400 font-semibold' : 'text-gray-500'}>
                    {va.ratio != null ? `${va.ratio}x` : '—'}
                  </span>
                </td>

                <td className="px-3 py-2.5 text-right hidden md:table-cell">
                  <span className={bp.buyers_pushing ? 'text-green-400' : bp.sellers_pushing ? 'text-red-400' : 'text-gray-500'}>
                    {bp.position != null ? bp.position.toFixed(2) : '—'}
                  </span>
                </td>

                <td className="px-3 py-2.5 text-right hidden lg:table-cell">
                  {fv.recent_bil != null ? (
                    <span className={fv.recent_bil > 0 ? 'text-green-400' : fv.recent_bil < 0 ? 'text-red-400' : 'text-gray-500'}>
                      {fv.recent_bil > 0 ? '+' : ''}{fv.recent_bil.toFixed(2)}B
                    </span>
                  ) : '—'}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
