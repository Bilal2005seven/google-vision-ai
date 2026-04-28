import { useEffect, useMemo, useState } from 'react'
import Card from '../components/Card'
import FileUploadCard from '../components/FileUploadCard'
import FairnessMetricCards from '../components/FairnessMetricCards'
import RiskAlerts from '../components/RiskAlerts'
import GroupSelectionRateBarChart from '../components/charts/GroupSelectionRateBarChart'
import { getModelFairnessEvaluate, getReportDownloadUrl, startModelFairnessEvaluate } from '../api/client'

function parseCommaList(input: string): string[] {
  return input
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)
}

export default function ModelFairness() {
  const [file, setFile] = useState<File | null>(null)
  const [sensitiveText, setSensitiveText] = useState('')
  const sensitiveAttributes = useMemo(() => parseCommaList(sensitiveText), [sensitiveText])

  const [yTrueColumn, setYTrueColumn] = useState('')
  const [yPredColumn, setYPredColumn] = useState('')
  const [positiveLabel, setPositiveLabel] = useState('')

  const [loading, setLoading] = useState(false)
  const [jobId, setJobId] = useState<string | null>(null)
  const [result, setResult] = useState<any>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!jobId) return
    let cancelled = false

    async function poll() {
      try {
        const res = await getModelFairnessEvaluate(jobId!)
        if (cancelled) return
        setResult(res)
        const isDone = res?.status === 'completed' || res?.report_id
        if (isDone) {
          if (res?.report_id) {
            try {
              const existing = JSON.parse(localStorage.getItem('reports') || '[]') as Array<any>
              const next = [
                ...existing,
                {
                  report_id: res.report_id,
                  type: 'model_fairness',
                  created_at: new Date().toISOString(),
                },
              ]
              localStorage.setItem('reports', JSON.stringify(next))
            } catch {
              // ignore
            }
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
  }, [jobId])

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

    setLoading(true)
    try {
      const resp = await startModelFairnessEvaluate({
        file,
        sensitive_attributes: sensitiveAttributes,
        y_true_column: yTrueColumn,
        y_pred_column: yPredColumn || undefined,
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
      <FileUploadCard title="Upload dataset CSV (with predictions)" onFileSelected={setFile} />

      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Sensitive attribute columns">
          <label className="block text-sm font-medium text-gray-700">
            Columns (comma-separated)
          </label>
          <input
            className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
            value={sensitiveText}
            onChange={(e) => setSensitiveText(e.target.value)}
            placeholder="e.g. gender,race"
          />
        </Card>

        <Card title="Label configuration">
          <div className="space-y-3">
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
              <label className="block text-sm font-medium text-gray-700">
                y_pred column (optional; if already thresholded)
              </label>
              <input
                className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
                value={yPredColumn}
                onChange={(e) => setYPredColumn(e.target.value)}
                placeholder="e.g. y_pred"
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
      </div>

      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onRun}
          disabled={loading}
          className="rounded-md bg-purple-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50"
        >
          {loading ? 'Running...' : 'Run Model Fairness Evaluation'}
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
          <FairnessMetricCards metrics={result?.metrics || null} />
          <RiskAlerts metrics={result?.metrics || null} />

          {Array.isArray(result?.group_confusion) ? (
            <Card title="Predicted positive rate by group">
              <div className="text-xs text-gray-600">Selection rate = (TP + FP) / group size</div>
              <div className="mt-3">
                <GroupSelectionRateBarChart
                  data={result.group_confusion.map((g: any) => ({
                    group: String(g.group),
                    selectionRate: g.n ? (Number(g.tp) + Number(g.fp)) / Number(g.n) : 0,
                  }))}
                />
              </div>
            </Card>
          ) : null}

          <Card title="Evaluation Result (JSON)">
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

