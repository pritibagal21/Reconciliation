import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api.js'
import PageHeader from '../components/PageHeader.jsx'

export default function Upload() {
  const [datasetName, setDatasetName] = useState('')
  const [existingDatasets, setExistingDatasets] = useState([])
  const [files, setFiles] = useState([])
  const [dragActive, setDragActive] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [results, setResults] = useState(null)
  const [error, setError] = useState(null)
  const inputRef = useRef(null)

  useEffect(() => {
    api.listDatasets().then(setExistingDatasets).catch(() => {})
  }, [])

  function addFiles(fileList) {
    const valid = Array.from(fileList).filter(f => /\.(csv|xlsx)$/i.test(f.name))
    setFiles(prev => [...prev, ...valid])
  }

  function handleDrop(e) {
    e.preventDefault()
    setDragActive(false)
    addFiles(e.dataTransfer.files)
  }

  function removeFile(idx) {
    setFiles(prev => prev.filter((_, i) => i !== idx))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setError(null)
    if (!datasetName.trim()) {
      setError('Give this dataset a name.')
      return
    }
    if (files.length === 0) {
      setError('Add at least one CSV or Excel file.')
      return
    }
    setSubmitting(true)
    setResults(null)
    try {
      const res = await api.uploadFiles(datasetName.trim(), files)
      setResults(res)
      setFiles([])
    } catch (err) {
      setError(err?.response?.data?.detail || 'Upload failed. Check the file format and try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow="Ingest"
        title="Upload"
        description="Each file you add becomes the next version of the named dataset. Uploading two or more files at once processes them in order and reconciles each consecutive pair."
      />

      <form onSubmit={handleSubmit} className="max-w-2xl space-y-6">
        <div>
          <label className="block text-sm font-medium text-ink mb-1.5">Dataset name</label>
          <input
            list="dataset-options"
            value={datasetName}
            onChange={(e) => setDatasetName(e.target.value)}
            placeholder="e.g. customer_master"
            className="w-full rounded-lg border border-border bg-surface px-3.5 py-2.5 text-sm text-ink focus-ring focus:border-primary outline-none"
          />
          <datalist id="dataset-options">
            {existingDatasets.map(d => <option key={d.id} value={d.name} />)}
          </datalist>
          <p className="text-xs text-inkmuted mt-1.5">
            Use an existing name to add the next version, or a new name to start a fresh dataset.
          </p>
        </div>

        <div>
          <label className="block text-sm font-medium text-ink mb-1.5">Files</label>
          <div
            onDragOver={(e) => { e.preventDefault(); setDragActive(true) }}
            onDragLeave={() => setDragActive(false)}
            onDrop={handleDrop}
            onClick={() => inputRef.current?.click()}
            className={`rounded-xl border-2 border-dashed px-6 py-10 text-center cursor-pointer transition-colors ${
              dragActive ? 'border-primary bg-primary-light' : 'border-border bg-surface hover:border-primary/40'
            }`}
          >
            <p className="text-sm text-ink font-medium">Drop CSV or Excel files here</p>
            <p className="text-xs text-inkmuted mt-1">or click to browse · .csv, .xlsx</p>
            <input
              ref={inputRef}
              type="file"
              multiple
              accept=".csv,.xlsx"
              className="hidden"
              onChange={(e) => addFiles(e.target.files)}
            />
          </div>

          {files.length > 0 && (
            <ul className="mt-3 space-y-2">
              {files.map((f, idx) => (
                <li key={idx} className="flex items-center justify-between rounded-lg border border-border bg-surface px-3.5 py-2 text-sm">
                  <span className="text-ink truncate">
                    <span className="font-mono text-inkmuted mr-2">V{idx + 1}</span>
                    {f.name}
                  </span>
                  <button type="button" onClick={() => removeFile(idx)} className="text-inkmuted hover:text-delete text-xs focus-ring">
                    Remove
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>

        {error && <div className="rounded-lg border border-delete/30 bg-delete-bg text-delete text-sm px-4 py-3">{error}</div>}

        <button
          type="submit"
          disabled={submitting}
          className="px-5 py-2.5 rounded-lg bg-primary text-white text-sm font-medium hover:bg-primary-dark transition-colors disabled:opacity-50 focus-ring"
        >
          {submitting ? 'Processing…' : 'Upload and process'}
        </button>
      </form>

      {results && (
        <div className="max-w-2xl mt-8 rounded-xl border border-insert/30 bg-insert-bg px-5 py-4">
          <p className="text-sm font-medium text-insert mb-3">Processed {results.length} file{results.length !== 1 ? 's' : ''}</p>
          <ul className="space-y-2">
            {results.map((r) => (
              <li key={r.version_id} className="flex items-center justify-between text-sm bg-white/60 rounded-lg px-3 py-2">
                <span className="font-mono text-ink">V{r.version_number} · {r.filename}</span>
                {r.comparison_id ? (
                  <Link to={`/comparisons/${r.comparison_id}`} className="text-primary font-medium hover:underline">
                    View comparison →
                  </Link>
                ) : (
                  <span className="text-inkmuted text-xs">baseline version</span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
