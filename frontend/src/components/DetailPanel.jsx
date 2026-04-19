const SIGNAL_COLORS = {
  'EXIT': '#E24B4A', 'STRONG BUY': '#1D9E75', 'BUY SETUP': '#EF9F27',
  'WATCH': '#378ADD', 'CAUTION': '#D85A30', 'QUIET': '#666', 'WARMING UP': '#555',
}

function Sparkline({ values, color = '#378ADD', height = 48 }) {
  if (!values || values.length < 2) return <div className="text-gray-600 text-xs">No data</div>
  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = max - min || 1
  const w = 280
  const pts = values.map((v, i) => {
    const x = (i / (values.length - 1)) * w
    const y = height - ((v - min) / range) * (height - 4) - 2
    return `${x},${y}`
  }).join(' ')
  return (
    <svg width={w} height={height} className="w-full">
      <polyline fill="none" stroke={color} strokeWidth="1.5" points={pts} />
    </svg>
  )
}

function VolBars({ volumes }) {
  if (!volumes || volumes.length < 2) return null
  const deltas = volumes.slice(1).map((v, i) => v - volumes[i])
  const max = Math.max(...deltas.map(Math.abs), 1)
  return (
    <div className="flex items-end gap-0.5 h-10">
      {deltas.map((d, i) => (
        <div
          key={i}
          className={`flex-1 rounded-t ${d >= 0 ? 'bg-green-600' : 'bg-red-600'}`}
          style={{ height: `${Math.max(2, (Math.abs(d) / max) * 40)}px`, opacity: 0.8 }}
        />
      ))}
    </div>
  )
}

function Row({ label, value, valueClass = 'text-gray-300' }) {
  return (
    <div className="flex justify-between py-1 border-b border-gray-800/50 text-sm">
      <span className="text-gray-500">{label}</span>
      <span className={`font-mono ${valueClass}`}>{value}</span>
    </div>
  )
}

export default function DetailPanel({ stock, onClose }) {
  if (!stock) return null
  const sigColor = SIGNAL_COLORS[stock.signal] || '#666'
  const va  = stock.vol_accel     || {}
  const bp  = stock.bid_pressure  || {}
  const fv  = stock.foreign_vel   || {}
  const pvd = stock.price_vol_div || {}
  const ob  = stock.orderbook     || {}
  const ex  = stock.exit          || {}

  return (
    <div className="flex flex-col h-full bg-gray-900">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-gray-800">
        <div>
          <span className="font-bold font-mono text-lg">{stock.ticker}</span>
          <span
            className="ml-2 text-xs px-2 py-0.5 rounded font-bold"
            style={{ background: sigColor + '30', color: sigColor }}
          >
            {stock.signal}
          </span>
        </div>
        <button onClick={onClose} className="text-gray-500 hover:text-gray-300 text-xl">✕</button>
      </div>

      <div className="overflow-y-auto px-4 py-3 space-y-4">
        {/* Price sparkline */}
        <div>
          <p className="text-[11px] uppercase tracking-widest text-gray-500 mb-1">Price (last 20 ticks)</p>
          <Sparkline values={stock.prices_history} color={sigColor} />
        </div>

        {/* Volume delta bars */}
        <div>
          <p className="text-[11px] uppercase tracking-widest text-gray-500 mb-1">Volume deltas</p>
          <VolBars volumes={stock.volumes_history} />
        </div>

        {/* Exit warnings */}
        {ex.reasons?.length > 0 && (
          <div className="bg-red-950 border border-red-800 rounded-lg p-3">
            <p className="text-xs font-semibold text-red-400 mb-1">⚠ Exit signals ({ex.reasons.length})</p>
            {ex.reasons.map((r, i) => <p key={i} className="text-xs text-red-300">• {r}</p>)}
          </div>
        )}

        {/* Signal breakdown */}
        <div>
          <p className="text-[11px] uppercase tracking-widest text-gray-500 mb-1">Volume Acceleration</p>
          <Row label="Ratio"       value={`${va.ratio ?? '—'}x`} valueClass={va.accelerating ? 'text-green-400' : va.decelerating ? 'text-red-400' : 'text-gray-300'} />
          <Row label="Recent rate" value={va.recent_rate?.toLocaleString() ?? '—'} />
          <Row label="Earlier rate" value={va.earlier_rate?.toLocaleString() ?? '—'} />
          <Row label="State"       value={va.accelerating ? '🟢 Accelerating' : va.decelerating ? '🔴 Decelerating' : '⚪ Flat'} />
        </div>

        <div>
          <p className="text-[11px] uppercase tracking-widest text-gray-500 mb-1">Bid Pressure</p>
          <Row label="Position"  value={bp.position ?? '—'} valueClass={bp.buyers_pushing ? 'text-green-400' : bp.sellers_pushing ? 'text-red-400' : 'text-gray-300'} />
          <Row label="Spread"    value={bp.spread ?? '—'} />
          <Row label="Tightening" value={bp.tightening ? 'Yes 🟢' : 'No'} />
          <Row label="Direction" value={bp.buyers_pushing ? '🟢 Buyers' : bp.sellers_pushing ? '🔴 Sellers' : '⚪ Neutral'} />
        </div>

        <div>
          <p className="text-[11px] uppercase tracking-widest text-gray-500 mb-1">Foreign Velocity</p>
          <Row label="Recent 30s"  value={`${fv.recent_bil ?? 0 > 0 ? '+' : ''}${fv.recent_bil?.toFixed(2) ?? '—'}B`} valueClass={fv.accel_buying ? 'text-green-400' : fv.accel_selling ? 'text-red-400' : 'text-gray-300'} />
          <Row label="Earlier 30s" value={`${fv.earlier_bil?.toFixed(2) ?? '—'}B`} />
          <Row label="State"       value={fv.accel_buying ? '🟢 Accelerating buy' : fv.accel_selling ? '🔴 Accelerating sell' : fv.reversing ? '🟡 Reversing' : '⚪ Flat'} />
        </div>

        {/* Orderbook S/R */}
        {ob.available ? (
          <div>
            <p className="text-[11px] uppercase tracking-widest text-gray-500 mb-1">
              Order Book S/R
              <span className="ml-2 text-[10px] normal-case text-gray-600">
                (wall = level with 2× avg vol)
              </span>
            </p>
            <Row label="Bid/Offer imbalance" value={`${ob.imbalance_ratio}x`}
                 valueClass={ob.bid_dominant ? 'text-green-400' : ob.offer_dominant ? 'text-red-400' : 'text-gray-300'} />
            <Row label="Total bid lots"   value={ob.bid_total?.toLocaleString()} />
            <Row label="Total offer lots" value={ob.offer_total?.toLocaleString()} />
            {ob.support && (
              <Row label="Support (bid wall)"
                   value={`${Number(ob.support).toLocaleString('id-ID')}  ${ob.at_support ? '← AT SUPPORT' : `(${ob.support_pct}% below)`}`}
                   valueClass={ob.at_support ? 'text-green-400 font-semibold' : 'text-gray-300'} />
            )}
            {ob.resistance && (
              <Row label="Resistance (offer wall)"
                   value={`${Number(ob.resistance).toLocaleString('id-ID')}  ${ob.near_resistance ? '← NEAR' : `(${ob.resistance_pct}% above)`}`}
                   valueClass={ob.near_resistance ? 'text-orange-400 font-semibold' : 'text-gray-300'} />
            )}
            <div className="mt-2 grid grid-cols-2 gap-2">
              <div>
                <p className="text-[10px] text-green-600 mb-1">Top 5 Bids</p>
                {(ob.bids || []).map((l, i) => (
                  <div key={i} className="flex justify-between text-[11px] font-mono">
                    <span className="text-green-400">{Number(l.price).toLocaleString('id-ID')}</span>
                    <span className="text-gray-500">{l.volume?.toLocaleString()}</span>
                  </div>
                ))}
              </div>
              <div>
                <p className="text-[10px] text-red-600 mb-1">Top 5 Offers</p>
                {(ob.offers || []).map((l, i) => (
                  <div key={i} className="flex justify-between text-[11px] font-mono">
                    <span className="text-red-400">{Number(l.price).toLocaleString('id-ID')}</span>
                    <span className="text-gray-500">{l.volume?.toLocaleString()}</span>
                  </div>
                ))}
              </div>
            </div>
            <p className="text-[10px] text-gray-600 mt-2 italic">
              Note: walls can be spoofed — use as confirmation only, not primary signal.
            </p>
          </div>
        ) : (
          <div>
            <p className="text-[11px] uppercase tracking-widest text-gray-500 mb-1">Order Book S/R</p>
            <p className="text-xs text-gray-600">
              Not available — re-run interceptor.py and click the Order Book tab on a stock page to capture the endpoint.
            </p>
          </div>
        )}

        <div>
          <p className="text-[11px] uppercase tracking-widest text-gray-500 mb-1">Price vs Volume</p>
          <Row label="Price chg (1min)" value={`${pvd.price_chg_pct ?? '—'}%`} />
          <Row label="Vol ratio"        value={`${pvd.vol_ratio ?? '—'}x`} />
          <Row label="Pattern"          value={pvd.accumulation ? '🟡 Accumulation' : pvd.weak_move ? '🔴 Weak move' : '⚪ Normal'} />
        </div>
      </div>
    </div>
  )
}
