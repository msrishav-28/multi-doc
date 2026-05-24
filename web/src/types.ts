export type DocumentStatus = 'queued' | 'processing' | 'completed' | 'failed' | 'canceled';
export type JobStatus = 'queued' | 'running' | 'succeeded' | 'failed' | 'canceled';

export interface Job {
  id: string;
  document_id: string;
  status: JobStatus;
  progress_percent: number;
  current_step: string | null;
  error_code: string | null;
  error_message: string | null;
  warnings: string[];
  timings: Record<string, unknown>;
}

export interface DocumentItem {
  id: string;
  original_filename: string;
  mime_type: string;
  size_bytes: number;
  sha256: string;
  status: DocumentStatus;
  page_count: number;
  processor_profile: string;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
  error_code: string | null;
  error_message: string | null;
  latest_job: Job | null;
}

export interface PageResult {
  page_number: number;
  width: number | null;
  height: number | null;
  text: string;
  markdown: string;
  image_path: string | null;
  image_url: string | null;
  metadata: Record<string, unknown>;
}

export interface ElementResult {
  id: string;
  page_number: number;
  reading_order: number;
  type: string;
  bbox: Record<string, unknown> | null;
  text: string;
  markdown: string;
  html: string | null;
  language: string | null;
  confidence: number | null;
  source_adapter: string;
  metadata: Record<string, unknown>;
}

export interface ChunkResult {
  id: string;
  ordinal: number;
  text: string;
  markdown: string;
  page_start: number;
  page_end: number;
  element_ids: string[];
  token_estimate: number;
  metadata: Record<string, unknown>;
}

export interface Capabilities {
  version: string;
  processors: Array<{
    name: string;
    available: boolean;
    capabilities: string[];
    supported_mime_types: string[];
  }>;
  profiles: string[];
  default_processor: string;
  enabled_file_types: string[];
  max_upload_mb: number;
  gpu_enabled: boolean;
  auth_enabled: boolean;
  storage_dir: string;
  database: string;
}
