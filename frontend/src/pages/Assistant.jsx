import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api.js'
import PageHeader from '../components/PageHeader.jsx'

const SUGGESTIONS = [
  'Summarize the last five comparisons',
  'Which versions had poor data quality?',
  'What changed in the most recent comparison?',
]

export default function Assistant() {
  const [datasets, setDatasets] = useState([])
  const [datasetId, setDatasetId] = useState('')
  const [status, setStatus] = useState(null)
  const [messages, setMessages] = useState([
    { role: 'assistant', text: "Ask me about any dataset's reconciliation history — e.g. \"Explain comparison 5\" or \"How has customer data evolved?\"" },
  ])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const bottomRef = useRef(null)

  useEffect(() => {
    api.listDatasets().then(setDatasets).catch(() => {})
    api.aiStatus().then(setStatus).catch(() => {})
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const send = async (text) => {
    const question = (text ?? input).trim()
    if (!question || sending) return
    setMessages(m => [...m, { role: 'user', text: question }])
    setInput('')
    setSending(true)
    try {
      const res = await api.askAssistant(question, datasetId || null)
      setMessages(m => [...m, {
        role: 'assistant',
        text: res.answer,
        comparisonIds: res.comparison_ids,
        source: res.source,
      }])
    } catch {
      setMessages(m => [...m, { role: 'assistant', text: 'Something went wrong answering that — please try again.', error: true }])
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)]">
      <PageHeader
        eyebrow="Semantic AI"
        title="Reconciliation Assistant"
        description="Ask natural-language questions about historical comparisons. Vector search finds the relevant summaries; exact figures always come straight from PostgreSQL."
        action={
          status && (
            <div className="text-right text-[11px] font-mono text-inkmuted">
              <p>LLM: <span className={status.ollama_available ? 'text-insert' : 'text-update'}>{status.ollama_available ? status.ollama_model : 'fallback mode'}</span></p>
              <p>Embeddings: <span className={status.embedding_model_available ? 'text-insert' : 'text-update'}>{status.embedding_model_available ? status.embedding_model : 'keyword fallback'}</span></p>
            </div>
          )
        }
      />

      <div className="mb-4 flex items-center gap-3">
        <label className="text-xs text-inkmuted">Scope:</label>
        <select
          value={datasetId}
          onChange={e => setDatasetId(e.target.value)}
          className="text-sm border border-border rounded-lg px-2 py-1.5 bg-surface focus-ring"
        >
          <option value="">All datasets</option>
          {datasets.map(d => (
            <option key={d.id} value={d.id}>{d.name}</option>
          ))}
        </select>
      </div>

      <div className="flex-1 overflow-y-auto rounded-xl border border-border bg-surface p-5 space-y-4">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <div className={`max-w-[75%] rounded-xl px-4 py-2.5 text-sm whitespace-pre-line ${
              m.role === 'user' ? 'bg-primary text-white' : m.error ? 'bg-delete-bg text-delete' : 'bg-bg text-ink'
            }`}>
              {m.text}
              {m.comparisonIds && m.comparisonIds.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {m.comparisonIds.map(id => (
                    <Link
                      key={id}
                      to={`/comparisons/${id}`}
                      className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-primary-light text-primary hover:underline"
                    >
                      comparison #{id}
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
        {sending && <p className="text-xs text-inkmuted">Thinking…</p>}
        <div ref={bottomRef} />
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {SUGGESTIONS.map(s => (
          <button
            key={s}
            onClick={() => send(s)}
            className="text-xs px-3 py-1.5 rounded-full border border-border text-inkmuted hover:text-ink hover:border-primary focus-ring"
          >
            {s}
          </button>
        ))}
      </div>

      <form
        onSubmit={e => { e.preventDefault(); send() }}
        className="mt-3 flex items-center gap-3"
      >
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Ask about a comparison, a version, or a trend…"
          className="flex-1 border border-border rounded-lg px-4 py-2.5 text-sm bg-surface focus-ring"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="px-4 py-2.5 rounded-lg bg-primary text-white text-sm font-medium hover:bg-primary-dark focus-ring disabled:opacity-40"
        >
          Send
        </button>
      </form>
    </div>
  )
}
