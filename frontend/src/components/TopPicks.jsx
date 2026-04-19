function fmt(n, d = 0) {
  if (!n) return '—'
  return Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })
}

const RATING_STYLE = {
  'STRONG BUY': { bar: 'bg-green-500', badge: 'bg-green-600 text-white', text: 'text-green-400' },
  'WATCH':      { bar: 'bg-yellow-400', badge: 'bg-yellow-600 text-white', text: 'text-yellow-400' },
  'NO SIGNAL':  { bar: 'bg-gray-600', badge: 'bg-gray-700 text-gray-400', text: 'text-gray-500' },
}

function RiskRow({ stock, onSelect }) {
  const bs = stock.buy_signal || {}
  const style = RATING_STYLE[bs.rating] || RATING_STYLE['NO SIGNAL']

  return (
    <div
      className="bg-gray-900 border border-gray-800 rounded-xl p-4 cursor-pointer hover:border-gray-600 transition-colors"
      onClick={() => onSelect?.(stock)}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className="font-bold font-mono text-lg">{stock.ticker}</span>
          <span className={`text-xs px-2 py-0.5 rounded font-semibold ${style.badge}`}>
            {bs.rating}
          </span>
        </div>
        <span className="text-sm font-mono text-gray-300">{fmt(stock.last_price)}</span>
      </div>

      {/* Reason */}
      <p className="text-xs text-gray-500 mb-3">{bs.reason}</p>

      {/* Risk levels */}
      <div className="grid grid-cols-3 gap-2 text-center text-xs mb-3">
        <div className="bg-gray-800 rounded-lg p-2">
          <p className="text-gray-500 mb-0.5">Entry</p>
          <p className="font-mono font-semibold text-blue-300">{fmt(bs.entry)}</p>
        </div>
        <div className="bg-gray-800 rounded-lg p-2">
          <p className="text-gray-500 mb-0.5">Stop</p>
          <p className="font-mono font-semibold text-red-400">{fmt(bs.stop)}</p>
        </div>
        <div className="bg-gray-800 rounded-lg p-2">
          <p className="text-gray-500 mb-0.5">Target</p>
          <p className="font-mono font-semibold text-green-400">{fmt(bs.target)}</p>
        </div>
      </div>

      {/* R:R + risk % */}
      <div className="flex items-center justify-between text-xs text-gray-500">
        <span>R:R <strong className="text-gray-300">1:{bs.rr}</strong></span>
        <span>Risk <strong className="text-red-400">{bs.risk_pct}%</strong></span>
        <span>Score <strong className={style.text}>{stock.score}</strong></span>
      </div>
    </div>
  )
}

export default function TopPicks({ stocks, onSelect }) {
  const strongBuys = stocks.filter(s => s.buy_signal?.rating === 'STRONG BUY')
  const watches    = stocks.filter(s => s.buy_signal?.rating === 'WATCH')

  if (strongBuys.length === 0 && watches.length === 0) return null

  return (
    <div className="space-y-4">
      {strongBuys.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-green-400 uppercase tracking-wider mb-3 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-green-500 animate-pulse inline-block" />
            Strong Buy ({strongBuys.length})
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {strongBuys.map(s => <RiskRow key={s.ticker} stock={s} onSelect={onSelect} />)}
          </div>
        </div>
      )}

      {watches.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-yellow-400 uppercase tracking-wider mb-3 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-yellow-400 inline-block" />
            Watch ({watches.length})
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {watches.map(s => <RiskRow key={s.ticker} stock={s} onSelect={onSelect} />)}
          </div>
        </div>
      )}
    </div>
  )
}
