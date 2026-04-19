import ScoreBar from './ScoreBar'

function fmt(n, decimals = 2) {
  if (n == null || isNaN(n)) return '—'
  return Number(n).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  })
}

function fmtVol(v) {
  if (!v) return '—'
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`
  if (v >= 1_000) return `${(v / 1_000).toFixed(0)}K`
  return String(v)
}

function ChangeCell({ value }) {
  if (value == null || isNaN(value)) return <span className="text-gray-500">—</span>
  const color = value > 0 ? 'text-green-400' : value < 0 ? 'text-red-400' : 'text-gray-400'
  return <span className={color}>{value > 0 ? '+' : ''}{fmt(value)}%</span>
}

function scoreBand(score) {
  if (score >= 75) return { label: 'ALERT',    cls: 'bg-red-600 text-white' }
  if (score >= 60) return { label: 'BUILDING', cls: 'bg-orange-500 text-white' }
  if (score >= 40) return { label: 'WATCH',    cls: 'bg-yellow-600 text-white' }
  return               { label: 'QUIET',    cls: 'bg-gray-800 text-gray-500' }
}

const BUY_BADGE = {
  'STRONG BUY': 'bg-green-600 text-white',
  'WATCH':      'bg-blue-600 text-white',
}

const COL_HEADERS = [
  { label: '#', cls: 'w-8 text-right' },
  { label: 'Ticker', cls: 'text-left' },
  { label: 'Signal', cls: 'text-left hidden sm:table-cell' },
  { label: 'Price', cls: 'text-right' },
  { label: 'Change', cls: 'text-right' },
  { label: 'Volume', cls: 'text-right hidden sm:table-cell' },
  { label: 'Bid', cls: 'text-right hidden md:table-cell' },
  { label: 'Offer', cls: 'text-right hidden md:table-cell' },
  { label: 'For.Net', cls: 'text-right hidden lg:table-cell' },
  { label: 'Score', cls: 'text-left w-36' },
]

export default function StockTable({ stocks, onRowClick }) {
  if (!stocks || stocks.length === 0) {
    return (
      <div className="rounded-xl border border-gray-800 p-8 text-center text-gray-500">
        Waiting for data…
      </div>
    )
  }

  return (
    <div className="rounded-xl border border-gray-800 overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-gray-800 text-gray-400 text-xs uppercase tracking-wider">
            {COL_HEADERS.map((h) => (
              <th key={h.label} className={`px-3 py-2.5 font-medium ${h.cls}`}>
                {h.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {stocks.map((s, i) => {
            const isAlert = s.alert
            const rowCls = isAlert
              ? 'bg-red-950/40 hover:bg-red-950/60 border-b border-red-900/30'
              : 'hover:bg-gray-800/50 border-b border-gray-800/50'

            const foreignNet = (s.foreign_buy || 0) - (s.foreign_sell || 0)

            return (
              <tr
                key={s.ticker}
                className={`transition-colors cursor-pointer ${rowCls}`}
                onClick={() => onRowClick?.(s)}
              >
                {/* Rank */}
                <td className="px-3 py-2.5 text-right text-gray-500 text-xs">{i + 1}</td>

                {/* Ticker */}
                <td className="px-3 py-2.5">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold font-mono">{s.ticker}</span>
                    {isAlert && (
                      <span className="text-xs bg-red-500 text-white px-1.5 py-0.5 rounded font-semibold">
                        ALERT
                      </span>
                    )}
                  </div>
                  {/* Reasons on mobile */}
                  {s.reasons && s.reasons.length > 0 && (
                    <div className="text-xs text-gray-500 mt-0.5 sm:hidden truncate max-w-[180px]">
                      {s.reasons[0]}
                    </div>
                  )}
                </td>

                {/* Signal */}
                <td className="px-3 py-2.5 hidden sm:table-cell">
                  <div className="flex flex-col gap-1">
                    {(() => {
                      const band = scoreBand(s.score || 0)
                      return (
                        <span className={`text-[10px] px-1.5 py-0.5 rounded font-semibold ${band.cls}`}>
                          {band.label}
                        </span>
                      )
                    })()}
                    {s.buy_signal?.rating && s.buy_signal.rating !== 'NO SIGNAL' && (
                      <span className={`text-[10px] px-1.5 py-0.5 rounded font-semibold ${BUY_BADGE[s.buy_signal.rating] ?? ''}`}>
                        {s.buy_signal.rating}
                      </span>
                    )}
                  </div>
                </td>

                {/* Price */}
                <td className="px-3 py-2.5 text-right font-mono">
                  {fmt(s.last_price)}
                </td>

                {/* Change % */}
                <td className="px-3 py-2.5 text-right">
                  <ChangeCell value={s.change_pct} />
                </td>

                {/* Volume */}
                <td className="px-3 py-2.5 text-right text-gray-300 font-mono hidden sm:table-cell">
                  {fmtVol(s.volume)}
                </td>

                {/* Bid */}
                <td className="px-3 py-2.5 text-right text-blue-400 font-mono hidden md:table-cell">
                  {fmt(s.bid)}
                </td>

                {/* Offer */}
                <td className="px-3 py-2.5 text-right text-orange-400 font-mono hidden md:table-cell">
                  {fmt(s.offer)}
                </td>

                {/* Foreign net */}
                <td className="px-3 py-2.5 text-right font-mono hidden lg:table-cell">
                  <span className={foreignNet >= 0 ? 'text-green-400' : 'text-red-400'}>
                    {foreignNet >= 0 ? '+' : ''}{fmtVol(Math.round(foreignNet))}
                  </span>
                </td>

                {/* Score bar */}
                <td className="px-3 py-2.5">
                  <ScoreBar score={s.score} />
                  {/* Signal breakdown tooltip-like row */}
                  <div className="text-xs text-gray-600 mt-0.5 hidden sm:block space-x-2">
                    <span>V:{s.volume_score}</span>
                    <span>B:{s.broker_score}</span>
                    <span>O:{s.orderbook_score}</span>
                  </div>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
