import type { Capabilities, ChunkResult, DocumentItem, ElementResult, Job, PageResult } from './types';

const API_BASE = import.meta.env.VITE_API_BASE ?? '';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: 'include',
    ...options,
    headers: {
      ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...options.headers,
    },
  });
  if (!response.ok) {
    let detail = response.statusText;
    try {
      const data = await response.json();
      detail = typeof data.detail === 'string' ? data.detail : data.detail?.message ?? JSON.stringify(data.detail);
    } catch {
      // Keep status text.
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export const api = {
  me: () => request<{ authenticated: boolean; auth_enabled: boolean }>('/api/auth/me'),
  login: (password: string) =>
    request<{ authenticated: boolean; auth_enabled: boolean }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ password }),
    }),
  logout: () => request<{ ok: boolean }>('/api/auth/logout', { method: 'POST' }),
  capabilities: () => request<Capabilities>('/api/capabilities'),
  documents: (params: { status?: string; q?: string } = {}) => {
    const query = new URLSearchParams();
    if (params.status) query.set('status', params.status);
    if (params.q) query.set('q', params.q);
    return request<{ items: DocumentItem[] }>(`/api/documents?${query}`);
  },
  upload: (file: File, processorProfile: string) => {
    const form = new FormData();
    form.append('file', file);
    form.append('processor_profile', processorProfile);
    return request<{ document_id: string; job_id: string; status: string }>('/api/documents', {
      method: 'POST',
      body: form,
    });
  },
  document: (id: string) => request<DocumentItem>(`/api/documents/${id}`),
  job: (id: string) => request<Job>(`/api/jobs/${id}`),
  pages: (id: string) => request<{ items: PageResult[] }>(`/api/documents/${id}/pages`),
  elements: (id: string) => request<{ items: ElementResult[] }>(`/api/documents/${id}/elements`),
  chunks: (id: string) => request<{ items: ChunkResult[] }>(`/api/documents/${id}/chunks`),
  reprocess: (id: string, processorProfile: string) =>
    request<{ document_id: string; job_id: string; status: string }>(`/api/documents/${id}/reprocess`, {
      method: 'POST',
      body: JSON.stringify({ processor_profile: processorProfile }),
    }),
  deleteDocument: (id: string) => request<{ ok: boolean }>(`/api/documents/${id}`, { method: 'DELETE' }),
  exportUrl: (id: string, format: 'json' | 'markdown' | 'chunks' | 'zip') =>
    `${API_BASE}/api/documents/${id}/export?format=${format}`,
};
