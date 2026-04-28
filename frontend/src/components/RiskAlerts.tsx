type MetricSet = {
  demographic_parity_difference?: number
  equal_opportunity_difference?: number
  equalized_odds_difference?: number
  disparate_impact?: number
  average_odds_difference?: number
  equal_opportunity_difference_aif360?: number
}

function severityFromDiff(diff: number) {
  if (diff >= 0.3) return 'high'
  if (diff >= 0.1) return 'medium'
  return 'low'
}

function diSeverity(di: number) {
  // Four-fifths rule: ratio in [0.8,1.25] is usually considered acceptable.
  if (di >= 1.25 || di <= 0.8) return 'high'
  if (di >= 0.9 && di <= 1.11) return 'low'
  return 'medium'
}

export default function RiskAlerts({ metrics }: { metrics: MetricSet | null | undefined }) {
  if (!metrics) {
    return (
      <div className="text-sm text-gray-600">
        Risk alerts require fairness metrics to be available.
      </div>
    )
  }

  const items: string[] = []
  let level: 'low' | 'medium' | 'high' = 'low'

  if (typeof metrics.demographic_parity_difference === 'number') {
    const sev = severityFromDiff(Math.abs(metrics.demographic_parity_difference))
    level = sev === 'high' ? 'high' : level === 'low' && sev === 'medium' ? 'medium' : level
    items.push(`Demographic parity difference: ${metrics.demographic_parity_difference.toFixed(3)} (${sev})`)
  }

  if (typeof metrics.equal_opportunity_difference === 'number') {
    const sev = severityFromDiff(Math.abs(metrics.equal_opportunity_difference))
    level = sev === 'high' ? 'high' : level === 'low' && sev === 'medium' ? 'medium' : level
    items.push(`Equal opportunity difference: ${metrics.equal_opportunity_difference.toFixed(3)} (${sev})`)
  }

  if (typeof metrics.equalized_odds_difference === 'number') {
    const sev = severityFromDiff(Math.abs(metrics.equalized_odds_difference))
    level = sev === 'high' ? 'high' : level === 'low' && sev === 'medium' ? 'medium' : level
    items.push(`Equalized odds difference: ${metrics.equalized_odds_difference.toFixed(3)} (${sev})`)
  }

  if (typeof metrics.disparate_impact === 'number') {
    const sev = diSeverity(metrics.disparate_impact)
    level = sev === 'high' ? 'high' : level === 'low' && sev === 'medium' ? 'medium' : level
    items.push(`Disparate impact (AIF360): ${metrics.disparate_impact.toFixed(3)} (${sev})`)
  }

  const tone =
    level === 'high'
      ? 'bg-red-50 text-red-900 border-red-200'
      : level === 'medium'
        ? 'bg-amber-50 text-amber-900 border-amber-200'
        : 'bg-green-50 text-green-900 border-green-200'

  return (
    <div className={`rounded-md border p-3 ${tone}`}>
      <div className="text-sm font-semibold">Risk level: {level}</div>
      <div className="mt-2 space-y-1">
        {items.length ? (
          items.map((it) => (
            <div key={it} className="text-xs">
              {it}
            </div>
          ))
        ) : (
          <div className="text-xs">No known risk signals yet.</div>
        )}
      </div>
    </div>
  )
}

