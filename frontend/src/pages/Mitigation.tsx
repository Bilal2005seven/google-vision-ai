import { useEffect, useMemo, useState } from 'react'
import Card from '../components/Card'
import FileUploadCard from '../components/FileUploadCard'
import FairnessMetricCards from '../components/FairnessMetricCards'
import RiskAlerts from '../components/RiskAlerts'
import {
  getPostprocessMitigation,
  getReportDownloadUrl,
  startPostprocessMitigation,
} from '../api/client'

function parseCommaList(input: string): string[] {
  return input
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)
}

type Constraint = 'equalized_odds' | 'equal_opportunity' | 'demographic_parity'

export default function Mitigation() {
  const [file, setFile] = useState<File | null>(null)
  const [sensitiveText, setSensitiveText] = useState('')
  const sensitiveAttributes = useMemo(() => parseCommaList(sensitiveText), [sensitiveText])

  const [yTrueColumn, setYTrueColumn] = useState('')
  const [yScoreColumn, setYScoreColumn] = useState('')
  const [positiveLabel, setPositiveLabel] = useState('')

  const [constraint, setConstraint] = useState<Constraint>('equalized_odds')

  const [loading, setLoading] = useState(false)
  const [jobId, setJobId] = useState<string | null>(null)
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!jobId) return
    let cancelled = false

    async function poll() {
      try {
        const res = await getPostprocessMitigation(jobId!)
        if (cancelled) return
        setResult(res)
        const isDone = res?.status === 'completed' || res?.report_id
        if (isDone) {
          try {
            if (res?.report_id) {
              const existing = JSON.parse(localStorage.getItem('reports') || '[]') as Array<any>
              const next = [
                ...existing,
                {
                  report_id: res.report_id,
                  type: 'mitigation',
                  constraint,
                  created_at: new Date().toISOString(),
                },
              ]
              localStorage.setItem('reports', JSON.stringify(next))
            }
          } catch {
            // ignore localStorage failures
          }
          return
        }
      } catch (e: any) {
        if (!cancelled) setError(e?.message ?? String(e))
      }
    }

    const interval = window.setInterval(poll, 3000)
    poll()
    return () => {
      cancelled = true
      window.clearInterval(interval)
    }
  }, [jobId, constraint])

  async function onRun() {
    setError(null)
    setResult(null)

    if (!file) {
      setError('Please select a CSV file.')
      return
    }
    if (sensitiveAttributes.length === 0) {
      setError('Please enter at least one sensitive attribute column name.')
      return
    }
    if (!yTrueColumn.trim()) {
      setError('Please provide `y_true_column`.')
      return
    }
    if (!yScoreColumn.trim()) {
      setError('Please provide `y_score_column` (soft scores).')
      return
    }

    setLoading(true)
    try {
      const resp = await startPostprocessMitigation({
        file,
        sensitive_attributes: sensitiveAttributes,
        y_true_column: yTrueColumn,
        y_score_column: yScoreColumn,
        constraints: constraint,
        positive_label: positiveLabel ? Number(positiveLabel) : undefined,
      })
      setJobId(resp.job_id)
    } catch (e: any) {
      setError(e?.message ?? String(e))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-4">
      <FileUploadCard title="Upload dataset CSV (y_true + y_score)" onFileSelected={setFile} />

      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Group & label columns">
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-gray-700">Sensitive columns</label>
              <input
                className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
                value={sensitiveText}
                onChange={(e) => setSensitiveText(e.target.value)}
                placeholder="e.g. gender,race"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">y_true column</label>
              <input
                className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
                value={yTrueColumn}
                onChange={(e) => setYTrueColumn(e.target.value)}
                placeholder="e.g. target"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">y_score column</label>
              <input
                className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
                value={yScoreColumn}
                onChange={(e) => setYScoreColumn(e.target.value)}
                placeholder="e.g. score"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">Positive label (optional)</label>
              <input
                className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
                value={positiveLabel}
                onChange={(e) => setPositiveLabel(e.target.value)}
                placeholder="e.g. 1"
              />
            </div>
          </div>
        </Card>

        <Card title="Fairness constraint">
          <div className="space-y-3">
            <label className="block text-sm font-medium text-gray-700">Constraint</label>
            <select
              value={constraint}
              onChange={(e) => setConstraint(e.target.value as Constraint)}
              className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
            >
              <option value="equalized_odds">equalized_odds</option>
              <option value="equal_opportunity">equal_opportunity</option>
              <option value="demographic_parity">demographic_parity</option>
            </select>
            <div className="text-xs text-gray-500">
              Applies group-specific thresholds to mitigate bias using Fairlearn.
            </div>
          </div>
        </Card>
      </div>

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onRun}
          disabled={loading}
          className="rounded-md bg-purple-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
        >
          {loading ? 'Running...' : 'Run Mitigation'}
        </button>
        {jobId ? <div className="text-sm text-gray-600">Job: {jobId}</div> : null}
      </div>

      {error ? (
        <Card title="Error">
          <pre className="overflow-auto text-xs text-red-700">{error}</pre>
        </Card>
      ) : null}

      {result ? (
        <div className="space-y-4">
          <Card title="Before mitigation">
            <FairnessMetricCards metrics={result?.before?.metrics || null} />
            <div className="mt-4">
              <RiskAlerts metrics={result?.before?.metrics || null} />
            </div>
          </Card>

          <Card title="After mitigation">
            <FairnessMetricCards metrics={result?.after?.metrics || null} />
            <div className="mt-4">
              <RiskAlerts metrics={result?.after?.metrics || null} />
            </div>
          </Card>

          <Card title="Mitigation Result (JSON)">
            <pre className="max-h-[420px] overflow-auto text-xs">{JSON.stringify(result, null, 2)}</pre>
            {result?.report_id ? (
              <div className="mt-3 flex gap-2">
                <a
                  className="rounded-md border border-gray-200 bg-white px-3 py-2 text-sm"
                  href="#"
                  onClick={async (e) => {
                    e.preventDefault()
                    const url = await getReportDownloadUrl(result.report_id, 'csv')
                    if (url) window.open(url, '_blank')
                  }}
                >
                  Download CSV
                </a>
              </div>
            ) : null}
          </Card>
        </div>
      ) : null}
    </div>
  )
}

