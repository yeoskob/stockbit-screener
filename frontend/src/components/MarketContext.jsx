export default function MarketContext({ ctx }) {
  if (!ctx) return null
  const { ihsg = {}, usdidr = {} } = ctx

  const ihsgOk = ihsg.above_ma20
  const usdOk = usdidr.stable

  return (
    <div className="flex flex-wrap gap-3 text-xs">
      {/* IHSG */}
      <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border ${
        ihsgOk === true  ? 'border-green-800 bg-green-950/40 text-green-300' :
        ihsgOk === false ? 'border-red-800 bg-red-950/40 text-red-300' :
                           'border-gray-700 bg-gray-800/40 text-gray-400'
      }`}>
        <span className="font-medium">IHSG</span>
        <span>{ihsg.detail || 'Fetching…'}</span>
      </div>

      {/* USD/IDR */}
      <div className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border ${
        usdOk === true  ? 'border-green-800 bg-green-950/40 text-green-300' :
        usdOk === false ? 'border-red-800 bg-red-950/40 text-red-300' :
                          'border-gray-700 bg-gray-800/40 text-gray-400'
      }`}>
        <span className="font-medium">USD/IDR</span>
        <span>{usdidr.detail || 'Fetching…'}</span>
      </div>
    </div>
  )
}
