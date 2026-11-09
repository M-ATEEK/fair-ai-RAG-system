import {
  CartesianGrid,
  Legend,
  Line,
  LineChart as RechartsLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { tooltipStyle } from './theme'

export interface Series {
  name: string
  color: string
  values: (number | null)[]
}

interface Props {
  labels: string[]
  series: Series[]
  yLabel?: string
  yMax?: number
  height?: number
}

export function LineChart({ labels, series, yLabel, yMax = 1, height = 260 }: Props) {
  const data = labels.map((label, i) => {
    const row: Record<string, string | number | null> = { label }
    for (const s of series) row[s.name] = s.values[i]
    return row
  })

  return (
    <div className="chart">
      {yLabel && <div className="small muted">{yLabel}</div>}
      <div style={{ height }}>
        <ResponsiveContainer>
          <RechartsLine data={data} margin={{ top: 8, right: 16, bottom: 0, left: -12 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="label" tickLine={false} axisLine={false} tick={tooltipStyle.tick} />
            <YAxis
              domain={[0, yMax]}
              tickLine={false}
              axisLine={false}
              tick={tooltipStyle.tick}
              tickFormatter={(v: number) => v.toFixed(2)}
            />
            <Tooltip
              formatter={(v: number) => v.toFixed(3)}
              contentStyle={tooltipStyle.content}
              labelStyle={tooltipStyle.label}
            />
            <Legend wrapperStyle={{ fontSize: 13 }} />
            {series.map((s) => (
              <Line
                key={s.name}
                type="monotone"
                dataKey={s.name}
                stroke={s.color}
                strokeWidth={2}
                dot={{ r: 4, fill: s.color, stroke: 'var(--surface)', strokeWidth: 2 }}
                activeDot={{ r: 5 }}
                isAnimationActive={false}
              />
            ))}
          </RechartsLine>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
