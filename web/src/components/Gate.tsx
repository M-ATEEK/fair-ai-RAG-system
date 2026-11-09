export function Gate({ ok }: { ok: boolean | null | undefined }) {
  if (ok == null) return <span className="badge">skipped</span>
  return <span className={'badge ' + (ok ? 'pass' : 'fail')}>{ok ? 'pass' : 'fail'}</span>
}
