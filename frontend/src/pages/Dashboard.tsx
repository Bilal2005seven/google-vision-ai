import { useEffect, useState } from 'react'
import Card from '../components/Card'
import { getReportDownloadUrl } from '../api/client'

type StoredReport = {
  report_id: string
  type?: string
  constraint?: string
  created_at?: string
}

export default function Dashboard() {
  const [reports, setReports] = useState<StoredReport[]>([])

  useEffect(() => {
    try {
      const parsed = JSON.parse(localStorage.getItem('reports') || '[]') as StoredReport[]
      setReports(Array.isArray(parsed) ? parsed : [])
    } catch {
      setReports([])
    }
  }, [])

  return (
    <div className="space-y-4">
      <Card title="Reporting Dashboard">
        <div className="text-sm text-gray-600">
          This MVP stores generated report IDs in `localStorage`. Refreshing the page keeps them only in this browser.
        </div>
      </Card>

      <div className="grid gap-4 md:grid-cols-2">
        <Card title="Bias score summary">
          <div className="text-sm text-gray-600">{reports.length ? `${reports.length} report(s) generated` : 'No reports yet.'}</div>
        </Card>
        <Card title="Risk alerts">
          <div className="text-sm text-gray-600">Risk alerts will be added when metric heuristics are implemented.</div>
        </Card>
      </div>

      {reports.length ? (
        <div className="space-y-3">
          <div className="text-sm font-semibold text-gray-800">Reports</div>
          {reports
            .slice()
            .reverse()
            .map((r) => (
              <Card key={`${r.report_id}-${r.created_at || ''}`} title={r.type ? `${r.type}` : 'Report'}>
                <div className="text-xs text-gray-600">Report ID: {r.report_id}</div>
                {r.constraint ? <div className="text-xs text-gray-600">Constraint: {r.constraint}</div> : null}
                {r.created_at ? (
                  <div className="text-xs text-gray-500">
                    Created: {new Date(r.created_at).toLocaleString()}
                  </div>
                ) : null}
                <div className="mt-3 flex gap-2">
                  <button
                    type="button"
                    className="rounded-md border border-gray-200 bg-white px-3 py-2 text-sm"
                    onClick={async () => {
                      const url = await getReportDownloadUrl(r.report_id, 'csv')
                      if (url) window.open(url, '_blank')
                    }}
                  >
                    Download CSV
                  </button>
                </div>
              </Card>
            ))}
        </div>
      ) : null}
    </div>
  )
}

