import { useState, useEffect, useRef, useCallback } from 'react'
import SignalTable from './components/SignalTable'
import MarketBar from './components/MarketBar'
import AlertLog from './components/AlertLog'
import DetailPanel from './components/DetailPanel'
import WatchlistEditor from './components/WatchlistEditor'

const WS_URL = `ws://${location.host}/ws`
const ALERT_SIGNALS = new Set(['STRONG BUY', 'EXIT'])

export default function App() {
  const [signals, setSignals]           = useState([])
  const [totalForeign, setTotalForeign] = useState(0)
  const [alertLog, setAlertLog]         = useState([])
  const [selected, setSelected]         = useState(null)
  const [wsStatus, setWsStatus]         = useState('connecting')
  const [showWatchlist, setShowWatchlist] = useState(false)
  const wsRef        = useRef(null)
  const reconnectRef = useRef(null)
  const prevSigs     = useRef({})

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return
    const ws = new WebSocket(WS_URL)
    wsRef.current = ws
    ws.onopen  = () => { setWsStatus('connected'); clearTimeout(reconnectRef.current) }
    ws.onclose = () => { setWsStatus('disconnected'); reconnectRef.current = setTimeout(connect, 3000) }
    ws.onerror = () => ws.close()
    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        const incoming = data.signals || []
        setSignals(incoming)
        setTotalForeign(data.total_foreign_bil ?? 0)
        incoming.forEach(s => {
          const prev = prevSigs.current[s.ticker]
          if (ALERT_SIGNALS.has(s.signal) && s.signal !== prev) {
            setAlertLog(log => [{
              ticker: s.ticker, signal: s.signal, price: s.price,
              timestamp: s.timestamp, reasons: s.exit?.reasons || [],
            }, ...log].slice(0, 10))
          }
          prevSigs.current[s.ticker] = s.signal
        })
        if (selected) {
          const fresh = incoming.find(s => s.ticker === selected.ticker)
          if (fresh) setSelected(fresh)
        }
      } catch {}
    }
  }, [selected])

  useEffect(() => {
    connect()
    return () => { clearTimeout(reconnectRef.current); wsRef.current?.close() }
  }, [])

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col font-sans">
      <MarketBar
        totalForeign={totalForeign}
        wsStatus={wsStatus}
        onEditWatchlist={() => setShowWatchlist(true)}
      />
      <div className="flex flex-1 overflow-hidden">
        <div className={`flex-1 overflow-auto p-3 ${selected ? 'hidden lg:block' : ''}`}>
          <SignalTable signals={signals} onRowClick={setSelected} selectedTicker={selected?.ticker} />
        </div>
        {selected && (
          <div className="w-full lg:w-96 border-l border-gray-800 overflow-auto flex-shrink-0">
            <DetailPanel stock={selected} onClose={() => setSelected(null)} />
          </div>
        )}
      </div>
      <AlertLog alerts={alertLog} />
      {showWatchlist && <WatchlistEditor onClose={() => setShowWatchlist(false)} />}
    </div>
  )
}
