export type AnswerPart = { kind: 'text'; value: string } | { kind: 'cite'; indices: number[] }

const marker = /\[(\d+(?:\s*,\s*\d+)*)\]/g

export function splitAnswer(answer: string): AnswerPart[] {
  const parts: AnswerPart[] = []
  let last = 0
  for (const match of answer.matchAll(marker)) {
    const start = match.index ?? 0
    if (start > last) parts.push({ kind: 'text', value: answer.slice(last, start) })
    parts.push({ kind: 'cite', indices: match[1].split(',').map((s) => Number(s.trim())) })
    last = start + match[0].length
  }
  if (last < answer.length) parts.push({ kind: 'text', value: answer.slice(last) })
  return parts
}
