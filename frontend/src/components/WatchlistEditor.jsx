import { useEffect, useRef, useState } from 'react'

export default function WatchlistEditor({ onClose }) {
  const [tickers, setTickers] = useState([])
  const [input, setInput]     = useState('')
  const [saving, setSaving]   = useState(false)
  const [error, setError]     = useState('')
  const inputRef = useRef(null)

  useEffect(() => {
    fetch('/api/watchlist')
      .then(r => r.json())
      .then(d => setTickers(d.tickers || []))
      .catch(() => setError('Failed to load watchlist.'))
    setTimeout(() => inputRef.current?.focus(), 50)
  }, [])

  function addTicker() {
    const t = input.trim().toUpperCase()
    if (!t) return
    if (tickers.includes(t)) { setError(`${t} already in list.`); return }
    setTickers(p => [...p, t])
    setInput('')
    setError('')
  }

  async function save() {
    if (!tickers.length) { setError('Add at least one ticker.'); return }
    setSaving(true); setError('')
    try {
      const res = await fetch('/api/watchlist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ tickers }),
      })
      if (!res.ok) { const d = await res.json(); throw new Error(d.detail || 'Save failed.') }
      onClose()
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70" onClick={onClose}>
      <div className="bg-gray-900 border border-gray-700 rounded-2xl w-full max-w-md p-6 shadow-2xl" onClick={e => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Edit Watchlist</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-300 text-xl">✕</button>
        </div>

        <div className="flex gap-2 mb-4">
          <input
            ref={inputRef}
            value={input}
            onChange={e => setInput(e.target.value.toUpperCase())}
            onKeyDown={e => e.key === 'Enter' && addTicker()}
            placeholder="Ticker (e.g. BBCA)"
            className="flex-1 bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm font-mono uppercase placeholder-gray-600 focus:outline-none focus:border-blue-500"
          />
          <button onClick={addTicker} className="px-4 py-2 bg-blue-600 hover:bg-blue-500 rounded-lg text-sm font-medium">Add</button>
        </div>

        {error && <p className="text-red-400 text-xs mb-3">{error}</p>}

        <div className="flex flex-wrap gap-2 min-h-[48px] mb-6">
          {tickers.length === 0 && <span className="text-gray-600 text-sm">No tickers.</span>}
          {tickers.map(t => (
            <span key={t} className="flex items-center gap-1.5 bg-gray-800 border border-gray-700 rounded-full px-3 py-1 text-sm font-mono">
              {t}
              <button onClick={() => setTickers(p => p.filter(x => x !== t))} className="text-gray-500 hover:text-red-400">✕</button>
            </span>
          ))}
        </div>

        <div className="flex justify-end gap-3">
          <button onClick={onClose} className="px-4 py-2 text-sm text-gray-400 hover:text-gray-200">Cancel</button>
          <button onClick={save} disabled={saving} className="px-5 py-2 bg-green-600 hover:bg-green-500 disabled:opacity-50 rounded-lg text-sm font-medium">
            {saving ? 'Saving…' : 'Save'}
          </button>
        </div>
      </div>
    </div>
  )
}
