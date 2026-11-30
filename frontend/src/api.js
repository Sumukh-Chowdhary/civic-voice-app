const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000').replace(/\/+$/, '')
const TOKEN_KEY = 'civicvoice_auth_token'

export function getAuthToken() {
  return localStorage.getItem(TOKEN_KEY) || ''
}

export function setAuthToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

let onUnauthorizedCallback = null
export function setUnauthorizedHandler(cb) {
  onUnauthorizedCallback = cb
}

function authHeaders(extra = {}) {
  const token = getAuthToken()
  const headers = { ...extra }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }
  return headers
}

async function parseJson(res) {
  const data = await res.json().catch(() => ({}))
  if (res.status === 401 && onUnauthorizedCallback) {
    onUnauthorizedCallback()
  }
  if (!res.ok) {
    const message = data.error || data.message || `Request failed (${res.status})`
    const err = new Error(message)
    err.status = res.status
    throw err
  }
  return data
}

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/api/health`)
  return parseJson(res)
}

export async function registerUser({ name, identifier, password, confirmPassword }) {
  const res = await fetch(`${API_BASE}/api/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name,
      identifier,
      password,
      confirm_password: confirmPassword,
    }),
  })
  return parseJson(res)
}

export async function loginUser({ identifier, password }) {
  const res = await fetch(`${API_BASE}/api/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ identifier, password }),
  })
  return parseJson(res)
}

export async function fetchCurrentUser() {
  const res = await fetch(`${API_BASE}/api/auth/me`, {
    headers: authHeaders(),
  })
  return parseJson(res)
}

export async function logoutUser() {
  try {
    await fetch(`${API_BASE}/api/auth/logout`, {
      method: 'POST',
      headers: authHeaders(),
    })
  } catch {
    // ignore network errors during logout
  } finally {
    setAuthToken('')
  }
}

export async function sendVoiceChat({ sessionId, language = 'auto', audioBlob }) {
  const formData = new FormData()
  formData.append('session_id', sessionId)
  formData.append('language', language)
  formData.append('audio', audioBlob, 'recording.webm')

  const res = await fetch(`${API_BASE}/api/chat/voice`, {
    method: 'POST',
    headers: authHeaders(),
    body: formData,
  })
  return parseJson(res)
}

export async function sendTextChat({ sessionId, text, language = 'auto' }) {
  const res = await fetch(`${API_BASE}/api/chat/text`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({
      session_id: sessionId,
      text,
      language,
    }),
  })
  return parseJson(res)
}

export async function resetSession(sessionId) {
  const res = await fetch(`${API_BASE}/api/session/reset`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ session_id: sessionId }),
  })
  return parseJson(res)
}

export async function fetchTtsAudio({ text, language = 'en' }) {
  const res = await fetch(`${API_BASE}/api/tts`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ text, language }),
  })
  return parseJson(res)
}

export async function extractVoiceFields({ text, language = 'auto' }) {
  const res = await fetch(`${API_BASE}/api/voice/extract-fields`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ text, language }),
  })
  return parseJson(res)
}

export async function createDirectComplaint({
  category,
  issueText,
  location,
  duration,
  details,
  language = 'en',
}) {
  const res = await fetch(`${API_BASE}/api/complaints/direct`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({
      category,
      issue_text: issueText,
      location,
      duration,
      details,
      language,
    }),
  })
  return parseJson(res)
}

export async function fetchComplaints(scope = 'all') {
  const res = await fetch(`${API_BASE}/api/complaints?scope=${encodeURIComponent(scope)}`, {
    headers: authHeaders(),
  })
  return parseJson(res)
}

export async function updateComplaintStatus(referenceId, status) {
  const res = await fetch(`${API_BASE}/api/complaints/${encodeURIComponent(referenceId)}/status`, {
    method: 'PATCH',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ status }),
  })
  return parseJson(res)
}

// ---------------- AI website assistant ----------------

export async function assistantMessage({ message, language = 'auto', context = {} }) {
  const res = await fetch(`${API_BASE}/api/assistant/message`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ message, language, context }),
  })
  return parseJson(res)
}

export async function assistantVoice({ sessionId, language = 'auto', audioBlob, transcript, context = {} }) {
  const formData = new FormData()
  if (sessionId) formData.append('session_id', sessionId)
  formData.append('language', language)
  formData.append('context', JSON.stringify(context || {}))
  if (transcript) formData.append('transcript', transcript)
  if (audioBlob) formData.append('audio', audioBlob, 'assistant.webm')
  const res = await fetch(`${API_BASE}/api/assistant/voice`, {
    method: 'POST',
    headers: authHeaders(),
    body: formData,
  })
  return parseJson(res)
}

export async function assistantKnowledge() {
  const res = await fetch(`${API_BASE}/api/assistant/knowledge`, { headers: authHeaders() })
  return parseJson(res)
}

export async function assistantHealth() {
  const res = await fetch(`${API_BASE}/api/assistant/health`, { headers: authHeaders() })
  return parseJson(res)
}

export async function assistantSpeak({ text, language = 'en' }) {
  const res = await fetch(`${API_BASE}/api/assistant/speak`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify({ text, language }),
  })
  return parseJson(res)
}
