function fmt(n, d = 0) {
  if (!n && n !== 0) return '—'
  return Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d })
}

const SIGNAL_STYLE = {
  'STRONG BUY': { badge: 'bg-green-600 text-white', border: 'border-green-700' },
  'WATCH':      { badge: 'bg-yellow-600 text-white', border: 'border-yellow-700' },
  'NO SIGNAL':  { badge: 'bg-gray-700 text-gray-400', border: 'border-gray-700' },
}

function BuySignalBar({ signal }) {
  if (!signal || !signal.rating) return null
  const style = SIGNAL_STYLE[signal.rating] || SIGNAL_STYLE['NO SIGNAL']
  return (
    <div className={`rounded-xl border ${style.border} bg-gray-800/60 p-3 mb-4`}>
      <div className="flex items-center gap-2 mb-2">
        <span className={`text-xs px-2 py-0.5 rounded font-bold ${style.badge}`}>{signal.rating}</span>
        <span className="text-xs text-gray-400">{signal.reason}</span>
      </div>
      {signal.rating !== 'NO SIGNAL' && (
        <div className="grid grid-cols-3 gap-2 text-center text-xs">
          <div className="bg-gray-900 rounded-lg p-2">
            <p className="text-gray-500 mb-0.5">Entry</p>
            <p className="font-mono font-semibold text-blue-300">{fmt(signal.entry)}</p>
          </div>
          <div className="bg-gray-900 rounded-lg p-2">
            <p className="text-gray-500 mb-0.5">Stop</p>
            <p className="font-mono font-semibold text-red-400">{fmt(signal.stop)}</p>
          </div>
          <div className="bg-gray-900 rounded-lg p-2">
            <p className="text-gray-500 mb-0.5">Target</p>
            <p className="font-mono font-semibold text-green-400">{fmt(signal.target)}</p>
          </div>
        </div>
      )}
      {signal.rating !== 'NO SIGNAL' && (
        <div className="flex justify-between text-xs text-gray-500 mt-2 px-1">
          <span>R:R <strong className="text-gray-300">1:{signal.rr}</strong></span>
          <span>Risk <strong className="text-red-400">{signal.risk_pct}%</strong></span>
        </div>
      )}
    </div>
  )
}

const KIND_COLORS = {
  auto:    'bg-green-700 text-green-100',
  partial: 'bg-yellow-700 text-yellow-100',
  human:   'bg-red-800 text-red-100',
}

const KIND_LABEL = { auto: 'auto', partial: 'partial', human: 'human' }

function CheckRow({ check }) {
  const icon =
    check.passed === true  ? '✓' :
    check.passed === false ? '✗' : '—'

  const iconColor =
    check.passed === true  ? 'text-green-400' :
    check.passed === false ? 'text-red-400'   : 'text-gray-500'

  return (
    <div className="flex items-start gap-3 py-2 border-b border-gray-800 last:border-0">
      <span className={`text-sm font-bold w-4 shrink-0 mt-0.5 ${iconColor}`}>{icon}</span>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="text-sm text-gray-200">{check.label}</span>
          <span className={`text-[10px] px-1.5 py-0.5 rounded font-semibold uppercase ${KIND_COLORS[check.kind]}`}>
            {KIND_LABEL[check.kind]}
          </span>
        </div>
        <p className="text-xs text-gray-500 mt-0.5 truncate">{check.detail}</p>
      </div>
    </div>
  )
}

const SECTIONS = [
  { label: 'Flow Signal Quality',  ids: ['score_threshold','score_sustained','foreign_growing'] },
  { label: 'Price Structure',       ids: ['near_support','consolidating','corp_actions'] },
  { label: 'Liquidity',             ids: ['liquidity'] },
  { label: 'Entry Timing',          ids: ['spread','entry_window','score_entry','pullback'] },
  { label: 'Risk Management',       ids: ['exit_signal','risk_mgmt'] },
  { label: 'Market Context',        ids: ['market_foreign','ihsg_trend','usdidr','global_risk','sector'] },
]

export default function ChecklistPanel({ stock, onClose }) {
  if (!stock) return null
  const checks = stock.checks || []
  const summary = stock.checklist_summary || {}
  const byId = Object.fromEntries(checks.map(c => [c.id, c]))
  const buySignal = stock.buy_signal || {}

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70" onClick={onClose}>
      <div
        className="bg-gray-900 border border-gray-700 rounded-2xl w-full max-w-lg max-h-[90vh] flex flex-col shadow-2xl"
        onClick={e => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-gray-800">
          <div>
            <h2 className="text-lg font-bold font-mono">{stock.ticker}</h2>
            <p className="text-xs text-gray-400 mt-0.5">
              Auto checks: {summary.auto_passed}/{summary.auto_total} passed
              {summary.ready && <span className="ml-2 text-green-400 font-semibold">● READY</span>}
            </p>
          </div>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-300 text-xl leading-none">✕</button>
        </div>

        {/* Body */}
        <div className="overflow-y-auto px-5 py-3 space-y-4">
          <BuySignalBar signal={buySignal} />
          {SECTIONS.map(sec => {
            const rows = sec.ids.map(id => byId[id]).filter(Boolean)
            if (!rows.length) return null
            return (
              <div key={sec.label}>
                <p className="text-[11px] uppercase tracking-widest text-gray-500 font-semibold mb-1">
                  {sec.label}
                </p>
                {rows.map(c => <CheckRow key={c.id} check={c} />)}
              </div>
            )
          })}
        </div>

        {/* Legend */}
        <div className="px-5 py-3 border-t border-gray-800 flex gap-4 text-[11px] text-gray-500">
          <span><span className="bg-green-700 text-green-100 px-1 rounded">auto</span> App checks it</span>
          <span><span className="bg-yellow-700 text-yellow-100 px-1 rounded">partial</span> App flags, you confirm</span>
          <span><span className="bg-red-800 text-red-100 px-1 rounded">human</span> Your judgment</span>
        </div>
      </div>
    </div>
  )
}
