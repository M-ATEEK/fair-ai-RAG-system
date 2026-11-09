export const pct = (v: number | null | undefined, digits = 0) =>
  v == null ? '–' : `${(v * 100).toFixed(digits)}%`

export const num = (v: number | null | undefined, digits = 3) =>
  v == null ? '–' : v.toFixed(digits)

export const ms = (v: number | null | undefined) =>
  v == null ? '–' : v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${v.toFixed(v < 10 ? 1 : 0)} ms`

export const signed = (v: number, digits = 3) => (v > 0 ? '+' : '') + v.toFixed(digits)

export function authorsLine(authors: string[], year: number | null) {
  const names =
    authors.length === 0
      ? 'Unknown'
      : authors.length === 1
        ? authors[0]
        : authors.length === 2
          ? `${authors[0]} and ${authors[1]}`
          : `${authors[0]} et al.`
  return year ? `${names}, ${year}` : names
}

export function shortDate(iso: string) {
  return new Date(iso).toLocaleString()
}
