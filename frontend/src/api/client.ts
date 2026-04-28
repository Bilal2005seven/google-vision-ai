export type JobResponse = { job_id: string }

async function apiJson<T>(path: string, init: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: {
      ...(init.headers ?? {}),
      Accept: 'application/json',
    },
  })
  if (!res.ok) {
    const text = await res.text().catch(() => '')
    throw new Error(text || `Request failed: ${res.status}`)
  }
  return (await res.json()) as T
}

export async function startDatasetBiasAnalysis(args: {
  file: File
  sensitive_attributes: string[]
  label_column?: string
  positive_label?: string | number
}): Promise<JobResponse> {
  const form = new FormData()
  form.append('file', args.file)
  form.append('sensitive_attributes', JSON.stringify(args.sensitive_attributes))
  if (args.label_column) form.append('label_column', args.label_column)
  if (args.positive_label !== undefined) form.append('positive_label', String(args.positive_label))

  return apiJson<JobResponse>('/api/datasets/bias-analysis', {
    method: 'POST',
    body: form,
  })
}

export async function getDatasetBiasAnalysis(job_id: string): Promise<any> {
  return apiJson<any>(`/api/datasets/bias-analysis/${job_id}`, { method: 'GET' })
}

export async function startModelFairnessEvaluate(args: {
  file: File
  sensitive_attributes: string[]
  y_true_column: string
  y_pred_column?: string
  positive_label?: string | number
}): Promise<JobResponse> {
  const form = new FormData()
  form.append('file', args.file)
  form.append('sensitive_attributes', JSON.stringify(args.sensitive_attributes))
  form.append('y_true_column', args.y_true_column)
  if (args.y_pred_column) form.append('y_pred_column', args.y_pred_column)
  if (args.positive_label !== undefined) {
    form.append('positive_label', String(args.positive_label))
  }

  return apiJson<JobResponse>('/api/models/fairness-evaluate', {
    method: 'POST',
    body: form,
  })
}

export async function getModelFairnessEvaluate(job_id: string): Promise<any> {
  return apiJson<any>(`/api/models/fairness-evaluate/${job_id}`, { method: 'GET' })
}

export async function startPostprocessMitigation(args: {
  file: File
  sensitive_attributes: string[]
  y_true_column: string
  y_score_column: string
  constraints: 'equalized_odds' | 'equal_opportunity' | 'demographic_parity'
  positive_label?: string | number
}): Promise<JobResponse> {
  const form = new FormData()
  form.append('file', args.file)
  form.append('sensitive_attributes', JSON.stringify(args.sensitive_attributes))
  form.append('y_true_column', args.y_true_column)
  form.append('y_score_column', args.y_score_column)
  form.append('constraints', args.constraints)
  if (args.positive_label !== undefined) form.append('positive_label', String(args.positive_label))

  return apiJson<JobResponse>('/api/mitigation/postprocess-threshold', {
    method: 'POST',
    body: form,
  })
}

export async function getPostprocessMitigation(job_id: string): Promise<any> {
  return apiJson<any>(`/api/mitigation/postprocess-threshold/${job_id}`, { method: 'GET' })
}

export async function getReportDownloadUrl(report_id: string, format: 'csv' | 'pdf'): Promise<string> {
  return apiJson<any>(`/api/reports/${report_id}/download?format=${format}`, { method: 'GET' }).then(
    (x) => x?.url ?? ''
  )
}

