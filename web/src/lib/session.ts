const KEY = 'fair-rag-session'

export function sessionId() {
  let id = sessionStorage.getItem(KEY)
  if (!id) {
    id = 'web-' + Math.random().toString(36).slice(2, 10)
    sessionStorage.setItem(KEY, id)
  }
  return id
}
