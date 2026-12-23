import { useState } from 'react'
import { Download, ShieldCheck, Upload } from 'lucide-react'
import { API_BASE } from '../lib/api'

export function UploadTest() {
  const [file, setFile] = useState<File | null>(null)
  const [result, setResult] = useState<any | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const handleUpload = async () => {
    if (!file) return
    setLoading(true)
    setError(null)
    setResult(null)
    try {
      const form = new FormData()
      form.append('file', file)
      const res = await fetch(`${API_BASE}/api/upload-csv`, {
        method: 'POST',
        body: form,
      })
      const body = await res.json()
      if (!res.ok) {
        setError(body.detail || 'Upload failed.')
      } else {
        setResult(body)
      }
    } catch {
      setError('Backend unreachable. Start FastAPI on port 8000.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Upload className="h-6 w-6 text-cyan-400" />
          Upload &amp; Test CSV
        </h1>
        <p className="text-sm text-slate-300 mt-1">
          Upload a small flow CSV (max 2 MB, first 500 rows scored). Only <code>.csv</code> files are accepted — model or pickle files are strictly rejected.
        </p>
      </div>

      <div className="glass rounded-xl p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <a
            href={`${API_BASE}/api/sample-csv`}
            download="cloudshield_sample.csv"
            className="inline-flex items-center gap-2 rounded-lg border border-cyan-400/40 bg-cyan-500/10 px-3 py-2 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
          >
            <Download className="h-4 w-4" />
            Download Sample CSV
          </a>
          <span className="inline-flex items-center gap-1.5 text-[11px] text-slate-400">
            <ShieldCheck className="h-3.5 w-3.5 text-cyan-400" />
            Safe validation • max 2 MB • no code execution
          </span>
        </div>

        <input
          type="file"
          accept=".csv"
          onChange={(e) => setFile(e.target.files?.[0] || null)}
          className="block w-full text-xs text-slate-300 file:mr-4 file:rounded-lg file:border-0 file:bg-navy-800 file:px-4 file:py-2 file:text-xs file:font-semibold file:text-cyan-200 hover:file:bg-navy-700"
        />

        <button
          disabled={!file || loading}
          onClick={handleUpload}
          className="rounded-lg bg-cyan-500 px-4 py-2 text-sm font-semibold text-navy-950 disabled:opacity-40 hover:bg-cyan-400 transition"
        >
          {loading ? 'Validating…' : 'Validate & Score CSV'}
        </button>

        {error && (
          <div className="rounded-lg border border-red-400/40 bg-red-500/10 p-3 text-xs text-red-200">
            {error}
          </div>
        )}

        {result && (
          <div className="rounded-lg border border-cyan-400/30 bg-navy-950/70 p-4 text-xs space-y-2">
            <div className="font-semibold text-white">{result.filename}</div>
            <div className="text-slate-300">
              Rows received: {result.rows_received} • Rows scored: {result.rows_scored}
            </div>
            <div className="text-amber-200">{result.message}</div>
          </div>
        )}
      </div>
    </div>
  )
}
