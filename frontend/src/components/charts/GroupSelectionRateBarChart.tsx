import {
  Bar,
  BarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

type Datum = { group: string; selectionRate: number }

export default function GroupSelectionRateBarChart({
  data,
}: {
  data: Datum[]
}) {
  return (
    <div className="h-72">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data}>
          <XAxis dataKey="group" tick={{ fontSize: 10 }} interval={0} />
          <YAxis tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} />
          <Tooltip
            formatter={(v: any) => `${(Number(v) * 100).toFixed(2)}%`}
          />
          <Bar dataKey="selectionRate" fill="#a855f7" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}

