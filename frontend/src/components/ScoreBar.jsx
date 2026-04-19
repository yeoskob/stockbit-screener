/**
 * ScoreBar — visual 0-100 score bar with colour coding.
 */
export default function ScoreBar({ score }) {
  const pct = Math.max(0, Math.min(100, score))

  let barColor = 'bg-gray-600'
  if (pct >= 70) barColor = 'bg-red-500'
  else if (pct >= 50) barColor = 'bg-orange-400'
  else if (pct >= 30) barColor = 'bg-yellow-400'

  return (
    <div className="flex items-center gap-2">
      <div className="w-20 h-2 bg-gray-700 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className={`text-xs font-mono font-semibold ${pct >= 70 ? 'text-red-400' : 'text-gray-300'}`}>
        {pct}
      </span>
    </div>
  )
}
