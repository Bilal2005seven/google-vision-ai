type MetricSet = {
  demographic_parity_difference?: number
  equal_opportunity_difference?: number
  equalized_odds_difference?: number
  disparate_impact?: number
  average_odds_difference?: number
  equal_opportunity_difference_aif360?: number
}

function MetricRow({ label, value }: { label: string; value: number | undefined }) {
  return (
    <div className="flex items-center justify-between gap-3 text-sm">
      <div className="text-gray-700">{label}</div>
      <div className="font-semibold">
        {typeof value === 'number' ? value.toFixed(3) : <span className="text-gray-400">-</span>}
      </div>
    </div>
  )
}

export default function FairnessMetricCards({ metrics }: { metrics: MetricSet | null | undefined }) {
  return (
    <div className="grid gap-3 md:grid-cols-2">
      <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
        <div className="text-sm font-semibold">Fairlearn</div>
        <div className="mt-3 space-y-2">
          <MetricRow label="DP difference" value={metrics?.demographic_parity_difference} />
          <MetricRow label="EO difference" value={metrics?.equal_opportunity_difference} />
          <MetricRow label="Equalized odds diff" value={metrics?.equalized_odds_difference} />
        </div>
      </div>
      <div className="rounded-lg border border-gray-200 bg-white p-4 shadow-sm">
        <div className="text-sm font-semibold">AIF360</div>
        <div className="mt-3 space-y-2">
          <MetricRow label="Disparate impact" value={metrics?.disparate_impact} />
          <MetricRow label="Avg odds diff" value={metrics?.average_odds_difference} />
          <MetricRow
            label="Equal opp diff"
            value={metrics?.equal_opportunity_difference_aif360}
          />
        </div>
      </div>
    </div>
  )
}

