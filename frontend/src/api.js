import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE || '/api'

const client = axios.create({ baseURL: API_BASE })

export const api = {
  listDatasets: () => client.get('/datasets').then(r => r.data),
  getDataset: (id) => client.get(`/datasets/${id}`).then(r => r.data),
  getVersion: (datasetId, versionId) => client.get(`/datasets/${datasetId}/versions/${versionId}`).then(r => r.data),

  uploadFiles: (datasetName, files, onProgress) => {
    const form = new FormData()
    form.append('dataset_name', datasetName)
    files.forEach(f => form.append('files', f))
    return client.post('/upload', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: onProgress,
    }).then(r => r.data)
  },

  listComparisons: (datasetId) => client.get('/comparisons', { params: datasetId ? { dataset_id: datasetId } : {} }).then(r => r.data),
  getComparison: (id) => client.get(`/comparisons/${id}`).then(r => r.data),
  getRecords: (id, type, page = 1, pageSize = 25) =>
    client.get(`/comparisons/${id}/records/${type}`, { params: { page, page_size: pageSize } }).then(r => r.data),
  downloadUrl: (id, type) => `${API_BASE}/comparisons/${id}/download/${type}`,

  // --- Semantic AI layer ---
  aiStatus: () => client.get('/ai/status').then(r => r.data),
  getAiSummaries: (comparisonId) => client.get(`/ai/comparisons/${comparisonId}/summaries`).then(r => r.data),
  generateAiSummaries: (comparisonId, force = false) =>
    client.post(`/ai/comparisons/${comparisonId}/generate`, null, { params: { force } }).then(r => r.data),
  askAssistant: (question, datasetId) =>
    client.post('/ai/chat', { question, dataset_id: datasetId || null }).then(r => r.data),
}

export default api
