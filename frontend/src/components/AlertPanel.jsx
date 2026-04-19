/**
 * AlertPanel — shows stocks that have crossed the 70-point alert threshold.
 * Dismissed per session using local state (no persistence needed).
 */
import { useState } from 'react'
import ScoreBar from './ScoreBar'

export default function AlertPanel({ alerts }) {
  const [dismissed, setDismissed] = useState(new Set())

  const visible = alerts.filter((a) => !dismissed.has(a.ticker))
  if (visible.length === 0) return null

  return (
    <div className="rounded-xl border border-red-800 bg-red-950/30 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-red-400 uppercase tracking-wider flex items-center gap-2">
          <span className="inline-block w-2 h-2 rounded-full bg-red-500 animate-pulse" />
          Signal Alerts ({visible.length})
        </h2>
        <button
          onClick={() => setDismissed(new Set(alerts.map((a) => a.ticker)))}
          className="text-xs text-gray-500 hover:text-gray-300 transition-colors"
        >
          Dismiss all
        </button>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {visible.map((alert) => (
          <div
            key={alert.ticker}
            className="bg-gray-900 rounded-lg p-3 border border-red-900/40 relative"
          >
            {/* Dismiss button */}
            <button
              onClick={() => setDismissed((prev) => new Set([...prev, alert.ticker]))}
              className="absolute top-2 right-2 text-gray-600 hover:text-gray-400 text-xs"
              aria-label="Dismiss"
            >
              ✕
            </button>

            <div className="flex items-baseline gap-2 mb-2">
              <span className="font-bold font-mono text-lg">{alert.ticker}</span>
              <span className="text-xs bg-red-500 text-white px-1.5 py-0.5 rounded font-semibold">
                ALERT
              </span>
            </div>

            <ScoreBar score={alert.score} />

            {/* Score breakdown */}
            <div className="flex gap-3 mt-2 text-xs text-gray-400">
              <span>Vol <strong className="text-gray-200">{alert.volume_score}</strong></span>
              <span>Broker <strong className="text-gray-200">{alert.broker_score}</strong></span>
              <span>Book <strong className="text-gray-200">{alert.orderbook_score}</strong></span>
            </div>

            {/* Reasons */}
            {alert.reasons && alert.reasons.length > 0 && (
              <ul className="mt-2 space-y-0.5">
                {alert.reasons.slice(0, 3).map((r, i) => (
                  <li key={i} className="text-xs text-gray-400 truncate">
                    · {r}
                  </li>
                ))}
              </ul>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
