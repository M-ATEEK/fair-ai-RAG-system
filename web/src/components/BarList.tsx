import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { tooltipStyle } from '../charts/theme'
import { pct } from '../lib/format'

export interface BarRow {
  key: string
  name: string
  a: number
  b?: number
}

interface Props {
  rows: BarRow[]
  names: [string, string]
}

const shorten = (v: string) => (v.length > 40 ? v.slice(0, 38) + '…' : v)

interface TickProps {
  x: number
  y: number
  payload: { value: string }
}

function Tick({ x, y, payload }: TickProps) {
  return (
    <text x={x} y={y} dy={4} textAnchor="end" fontSize={12} fill="var(--text-2)">
      {shorten(payload.value)}
    </text>
  )
}

export function BarList({ rows, names }: Props) {
  const twin = rows.some((r) => r.b != null)
  const data = rows.map((r) => ({ name: r.name, [names[0]]: r.a, [names[1]]: r.b ?? 0 }))
  const height = 24 + rows.length * (twin ? 34 : 22)
  const label = { position: 'right' as const, formatter: pct, fontSize: 11, fill: 'var(--text-2)' }

  return (
    <div className="chart" style={{ height }}>
      <ResponsiveContainer>
        <BarChart
          data={data}
          layout="vertical"
          margin={{ top: 0, right: 48, bottom: 0, left: 0 }}
          barGap={2}
          barCategoryGap={6}
        >
          <XAxis type="number" domain={[0, 1]} hide />
          <YAxis
            type="category"
            dataKey="name"
            width={300}
            tickLine={false}
            axisLine={false}
            tick={(props: TickProps) => <Tick {...props} />}
            interval={0}
          />
          <Tooltip
            formatter={(v: number) => pct(v, 1)}
            contentStyle={tooltipStyle.content}
            labelStyle={tooltipStyle.label}
            cursor={{ fill: 'var(--surface-2)' }}
          />
          <Bar
            dataKey={names[0]}
            fill="var(--series-1)"
            barSize={10}
            radius={[0, 4, 4, 0]}
            label={label}
            isAnimationActive={false}
          />
          {twin && (
            <Bar
              dataKey={names[1]}
              fill="var(--series-2)"
              barSize={10}
              radius={[0, 4, 4, 0]}
              label={label}
              isAnimationActive={false}
            />
          )}
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
