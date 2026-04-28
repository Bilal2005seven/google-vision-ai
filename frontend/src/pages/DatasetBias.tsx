import { useEffect, useMemo, useState } from 'react'
import Card from '../components/Card'
import FileUploadCard from '../components/FileUploadCard'
import GroupProportionBarChart from '../components/charts/GroupProportionBarChart'
import {
  getDatasetBiasAnalysis,
  getReportDownloadUrl,
  startDatasetBiasAnalysis,
} from '../api/client'

function parseCommaList(input: string): string[] {
  return input
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean)
}

export default function DatasetBias() {
  const [file, setFile] = useState<File | null>(null)
  const [sensitiveText, setSensitiveText] = useState('')
  const sensitiveAttributes = useMemo(
    () => parseCommaList(sensitiveText),
    [sensitiveText],
  )
  const [labelColumn, setLabelColumn] = useState('')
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
        const res = await getDatasetBiasAnalysis(jobId!)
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
                  type: 'dataset_bias',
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

    setLoading(true)
    try {
      const resp = await startDatasetBiasAnalysis({
        file,
        sensitive_attributes: sensitiveAttributes,
        label_column: labelColumn || undefined,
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
      <FileUploadCard title="Upload dataset CSV" onFileSelected={setFile} />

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
          <div className="mt-2 text-xs text-gray-500">
            These columns are used to group records for bias measurements.
          </div>
        </Card>

        <Card title="Optional label config">
          <div className="space-y-3">
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Label column
              </label>
              <input
                className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
                value={labelColumn}
                onChange={(e) => setLabelColumn(e.target.value)}
                placeholder="e.g. target"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700">
                Positive label
              </label>
              <input
                className="mt-2 w-full rounded-md border border-gray-200 p-2 text-sm"
                value={positiveLabel}
                onChange={(e) => setPositiveLabel(e.target.value)}
                placeholder="e.g. 1 or true"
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
          {loading ? 'Running...' : 'Run Dataset Bias Analysis'}
        </button>
        {jobId ? (
          <div className="text-sm text-gray-600">Job: {jobId}</div>
        ) : null}
      </div>

      {error ? (
        <Card title="Error">
          <pre className="overflow-auto text-xs text-red-700">{error}</pre>
        </Card>
      ) : null}

      {result ? (
        <Card title="Analysis Result (JSON)">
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
      ) : null}

      {result?.dataset_bias?.sensitive_attribute_distributions ? (
        <div className="space-y-4">
          {Object.keys(result.dataset_bias.sensitive_attribute_distributions).map((attr) => {
            const distList = result.dataset_bias.sensitive_attribute_distributions[attr] as Array<any>
            const chartData = (distList || []).map((d) => ({ name: String(d.group), value: Number(d.proportion) }))
            const labelRatesByGroup = result.dataset_bias.label_rates_by_group?.[attr] as Array<any> | undefined
            const labelChartData =
              labelRatesByGroup?.map((d) => ({ name: String(d.group), value: Number(d.positive_rate) })) || []

            return (
              <Card key={attr} title={`Distribution for ${attr}`}>
                <div className="text-xs text-gray-600">Share of rows by group</div>
                <div className="mt-3">
                  <GroupProportionBarChart data={chartData} />
                </div>

                {labelChartData.length ? (
                  <div className="mt-5">
                    <div className="text-xs font-semibold text-gray-700">Positive label rate by group</div>
                    <div className="mt-3">
                      <GroupProportionBarChart data={labelChartData} />
                    </div>
                  </div>
                ) : null}
              </Card>
            )
          })}
        </div>
      ) : null}
    </div>
  )
}

