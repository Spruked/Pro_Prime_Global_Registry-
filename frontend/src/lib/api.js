import axios from 'axios'

const BASE = import.meta.env.VITE_API_BASE_URL || '/api'

const client = axios.create({
  baseURL: BASE,
  timeout: 15000
})

const getErrorMessage = (error) => {
  if (error?.response?.data?.detail) {
    return String(error.response.data.detail)
  }
  return 'Request failed. Please try again.'
}

export const api = {
  adminLogin: (username, password) =>
    client.post('/auth/admin/login', { username, password }),

  createSession: (operator_id, license_id, signature) =>
    client.post('/auth/session', { operator_id, license_id, signature }),
  revokeSession: (sessionId) =>
    client.delete(`/auth/session/${sessionId}`),
  getOperator: (id) =>
    client.get(`/auth/operator/${id}`),

  uploadBatch: (session_token, encrypted_payload, batch_manifest_hash, onUploadProgress) =>
    client.post(
      '/batch/upload',
      { session_token, encrypted_payload, batch_manifest_hash },
      { onUploadProgress }
    ),
  getBatchStatus: (id) =>
    client.get(`/batch/${id}/status`),
  getBatchReport: (id) =>
    client.get(`/batch/${id}/report`),

  resolveObject: (object_id) =>
    client.get(`/resolve/${object_id}`),
  resolveBatch: (batch_id) =>
    client.get(`/resolve/batch/${batch_id}`),
  resolveOperator: (id) =>
    client.get(`/resolve/operator/${id}`),
  resolveAudit: () =>
    client.get('/resolve/audit'),
  health: () =>
    client.get('/health')
}

export { getErrorMessage }
