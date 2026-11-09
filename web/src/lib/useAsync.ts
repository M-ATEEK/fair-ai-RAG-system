import { useCallback, useEffect, useRef, useState } from 'react'

export interface AsyncState<T> {
  data: T | null
  error: string | null
  loading: boolean
}

export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [state, setState] = useState<AsyncState<T>>({ data: null, error: null, loading: true })
  const latest = useRef(0)

  const reload = useCallback(() => {
    const id = ++latest.current
    setState((s) => ({ ...s, loading: true, error: null }))
    fn().then(
      (data) => id === latest.current && setState({ data, error: null, loading: false }),
      (err: Error) =>
        id === latest.current && setState({ data: null, error: err.message, loading: false }),
    )
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  useEffect(reload, [reload])
  return { ...state, reload }
}
