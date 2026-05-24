import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertCircle,
  Archive,
  CheckCircle2,
  Database,
  Download,
  FileJson2,
  FileText,
  Layers3,
  Loader2,
  LogOut,
  RefreshCcw,
  Search,
  Settings,
  ShieldCheck,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { Link, Navigate, Route, Routes, useNavigate, useParams } from 'react-router-dom';
import { api } from './api';
import type { Capabilities, ChunkResult, DocumentItem, ElementResult, PageResult } from './types';

function App() {
  const me = useQuery({ queryKey: ['me'], queryFn: api.me, retry: false });

  if (me.isLoading) {
    return <CenteredState icon={<Loader2 className="animate-spin" />} title="Starting Multidoc" body="Checking workspace access..." />;
  }

  if (me.isError) {
    return (
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="*" element={<Navigate to="/login" replace />} />
      </Routes>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={<Navigate to="/documents" replace />} />
      <Route path="/" element={<Navigate to="/documents" replace />} />
      <Route path="/documents" element={<Shell><Dashboard /></Shell>} />
      <Route path="/documents/:id" element={<Shell><DocumentReview /></Shell>} />
      <Route path="/settings" element={<Shell><SettingsPage /></Shell>} />
    </Routes>
  );
}

function Shell({ children }: { children: React.ReactNode }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const logout = useMutation({
    mutationFn: api.logout,
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      navigate('/login');
    },
  });

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">M</div>
          <div>
            <strong>Multidoc</strong>
            <span>Document intelligence</span>
          </div>
        </div>
        <nav className="nav">
          <Link to="/documents"><FileText size={18} /> Documents</Link>
          <Link to="/settings"><Settings size={18} /> Settings</Link>
        </nav>
        <button className="ghost-button mt-auto" onClick={() => logout.mutate()}>
          <LogOut size={17} /> Sign out
        </button>
      </aside>
      <main className="main">
        <header className="topbar">
          <div className="searchbox">
            <Search size={17} />
            <span>Search, upload, inspect, export</span>
          </div>
          <div className="status-chip"><ShieldCheck size={16} /> Self-hosted</div>
        </header>
        {children}
      </main>
    </div>
  );
}

function Login() {
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const login = useMutation({
    mutationFn: api.login,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['me'] });
      navigate('/documents');
    },
    onError: (err: Error) => setError(err.message),
  });

  return (
    <div className="login-page">
      <form className="login-card" onSubmit={(event) => { event.preventDefault(); login.mutate(password); }}>
        <div className="brand large"><div className="brand-mark">M</div><strong>Multidoc</strong></div>
        <h1>Workspace access</h1>
        <p>Enter the admin password configured for this self-hosted workspace.</p>
        <input className="input" type="password" value={password} onChange={(event) => setPassword(event.target.value)} placeholder="Admin password" />
        {error && <div className="error-line">{error}</div>}
        <button className="primary-button" disabled={login.isPending}>{login.isPending ? 'Checking...' : 'Continue'}</button>
      </form>
    </div>
  );
}

function Dashboard() {
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const documents = useQuery({
    queryKey: ['documents', q, status],
    queryFn: () => api.documents({ q, status }),
    refetchInterval: 3000,
  });
  const capabilities = useQuery({ queryKey: ['capabilities'], queryFn: api.capabilities });

  return (
    <section className="workspace">
      <div className="workspace-header">
        <div>
          <h1>Documents</h1>
          <p>Upload PDFs/images, process them into Markdown, JSON, and RAG chunks.</p>
        </div>
        <CapabilitySummary capabilities={capabilities.data} />
      </div>
      <div className="dashboard-grid">
        <UploadPanel profiles={capabilities.data?.profiles ?? ['basic', 'balanced', 'ocr-heavy', 'markdown-heavy']} />
        <div className="panel table-panel">
          <div className="panel-toolbar">
            <div className="filter-input"><Search size={16} /><input value={q} onChange={(event) => setQ(event.target.value)} placeholder="Filter by filename" /></div>
            <select className="select" value={status} onChange={(event) => setStatus(event.target.value)}>
              <option value="">All statuses</option>
              <option value="queued">Queued</option>
              <option value="processing">Processing</option>
              <option value="completed">Completed</option>
              <option value="failed">Failed</option>
            </select>
          </div>
          {documents.isLoading && <InlineState icon={<Loader2 className="animate-spin" />} title="Loading documents" />}
          {documents.isError && <InlineState icon={<AlertCircle />} title="Could not load documents" body={(documents.error as Error).message} />}
          {documents.data && documents.data.items.length === 0 && <InlineState icon={<Archive />} title="No documents yet" body="Upload a PDF or image to start the pipeline." />}
          {documents.data && documents.data.items.length > 0 && <DocumentsTable items={documents.data.items} />}
        </div>
      </div>
    </section>
  );
}

function CapabilitySummary({ capabilities }: { capabilities?: Capabilities }) {
  const available = capabilities?.processors.filter((processor) => processor.available).length ?? 0;
  return (
    <div className="capability-strip">
      <div><Database size={17} /><strong>{capabilities?.database ?? 'db'}</strong><span>database</span></div>
      <div><Layers3 size={17} /><strong>{available}</strong><span>processors</span></div>
      <div><UploadCloud size={17} /><strong>{capabilities?.max_upload_mb ?? 100}MB</strong><span>limit</span></div>
    </div>
  );
}

function UploadPanel({ profiles }: { profiles: string[] }) {
  const [file, setFile] = useState<File | null>(null);
  const [profile, setProfile] = useState('balanced');
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const upload = useMutation({
    mutationFn: () => {
      if (!file) throw new Error('Choose a file first.');
      return api.upload(file, profile);
    },
    onSuccess: async (data) => {
      await queryClient.invalidateQueries({ queryKey: ['documents'] });
      navigate(`/documents/${data.document_id}`);
    },
  });

  return (
    <div className="panel upload-panel">
      <h2>Upload</h2>
      <label className="dropzone">
        <UploadCloud size={28} />
        <strong>{file ? file.name : 'Choose PDF or image'}</strong>
        <span>PDF, PNG, JPG, TIFF</span>
        <input type="file" accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff" onChange={(event) => setFile(event.target.files?.[0] ?? null)} />
      </label>
      <label className="field">
        <span>Processor profile</span>
        <select className="select" value={profile} onChange={(event) => setProfile(event.target.value)}>
          {profiles.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
      </label>
      {upload.error && <div className="error-line">{(upload.error as Error).message}</div>}
      <button className="primary-button" onClick={() => upload.mutate()} disabled={!file || upload.isPending}>
        {upload.isPending ? 'Uploading...' : 'Upload and process'}
      </button>
    </div>
  );
}

function DocumentsTable({ items }: { items: DocumentItem[] }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>File</th>
            <th>Status</th>
            <th>Pages</th>
            <th>Processor</th>
            <th>Created</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.id}>
              <td><Link className="file-link" to={`/documents/${item.id}`}>{item.original_filename}</Link><small>{formatBytes(item.size_bytes)}</small></td>
              <td><StatusBadge status={item.status} /></td>
              <td>{item.page_count || '-'}</td>
              <td><code>{item.processor_profile}</code></td>
              <td>{new Date(item.created_at).toLocaleString()}</td>
              <td><Link className="icon-button" to={`/documents/${item.id}`}>Open</Link></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function DocumentReview() {
  const { id = '' } = useParams();
  const [tab, setTab] = useState<'markdown' | 'json' | 'chunks'>('markdown');
  const queryClient = useQueryClient();
  const document = useQuery({ queryKey: ['document', id], queryFn: () => api.document(id), refetchInterval: 3000 });
  const pages = useQuery({ queryKey: ['pages', id], queryFn: () => api.pages(id), enabled: document.data?.status === 'completed' });
  const elements = useQuery({ queryKey: ['elements', id], queryFn: () => api.elements(id), enabled: document.data?.status === 'completed' });
  const chunks = useQuery({ queryKey: ['chunks', id], queryFn: () => api.chunks(id), enabled: document.data?.status === 'completed' });
  const reprocess = useMutation({
    mutationFn: () => api.reprocess(id, document.data?.processor_profile ?? 'balanced'),
    onSuccess: async () => queryClient.invalidateQueries({ queryKey: ['document', id] }),
  });
  const remove = useMutation({
    mutationFn: () => api.deleteDocument(id),
    onSuccess: () => window.location.assign('/documents'),
  });

  if (document.isLoading) return <CenteredState icon={<Loader2 className="animate-spin" />} title="Loading document" />;
  if (document.isError || !document.data) return <CenteredState icon={<AlertCircle />} title="Document not found" body={(document.error as Error)?.message} />;

  const markdown = pages.data?.items.map((page) => page.markdown).filter(Boolean).join('\n\n') ?? '';

  return (
    <section className="review">
      <div className="review-header">
        <div>
          <Link to="/documents" className="back-link">Documents</Link>
          <h1>{document.data.original_filename}</h1>
          <div className="review-meta"><StatusBadge status={document.data.status} /><span>{document.data.page_count || 0} pages</span><span>{document.data.processor_profile}</span></div>
        </div>
        <div className="actions">
          <button className="secondary-button" onClick={() => reprocess.mutate()}><RefreshCcw size={16} /> Reprocess</button>
          <a className="secondary-button" href={api.exportUrl(id, 'zip')}><Download size={16} /> ZIP</a>
          <button className="danger-button" onClick={() => remove.mutate()}><Trash2 size={16} /> Delete</button>
        </div>
      </div>
      {document.data.status !== 'completed' && <ProcessingPanel document={document.data} />}
      {document.data.status === 'completed' && (
        <div className="review-grid">
          <PagePreview pages={pages.data?.items ?? []} />
          <div className="panel result-panel">
            <div className="tabs">
              <button className={tab === 'markdown' ? 'active' : ''} onClick={() => setTab('markdown')}><FileText size={16} /> Markdown</button>
              <button className={tab === 'json' ? 'active' : ''} onClick={() => setTab('json')}><FileJson2 size={16} /> JSON</button>
              <button className={tab === 'chunks' ? 'active' : ''} onClick={() => setTab('chunks')}><Layers3 size={16} /> Chunks</button>
            </div>
            {tab === 'markdown' && <TextOutput value={markdown || 'No Markdown extracted.'} />}
            {tab === 'json' && <TextOutput value={JSON.stringify({ document: document.data, pages: pages.data?.items, elements: elements.data?.items, chunks: chunks.data?.items }, null, 2)} />}
            {tab === 'chunks' && <ChunksView chunks={chunks.data?.items ?? []} />}
          </div>
          <Inspector document={document.data} elements={elements.data?.items ?? []} chunks={chunks.data?.items ?? []} />
        </div>
      )}
    </section>
  );
}

function ProcessingPanel({ document }: { document: DocumentItem }) {
  const job = document.latest_job;
  if (document.status === 'failed') {
    return <InlineState icon={<AlertCircle />} title={document.error_code ?? 'Processing failed'} body={document.error_message ?? 'The processor could not complete this document.'} />;
  }
  return (
    <div className="panel processing-panel">
      <Loader2 className="animate-spin" />
      <div>
        <strong>{job?.current_step ?? 'Queued'}</strong>
        <div className="progress"><span style={{ width: `${job?.progress_percent ?? 5}%` }} /></div>
      </div>
    </div>
  );
}

function PagePreview({ pages }: { pages: PageResult[] }) {
  return (
    <div className="panel preview-panel">
      <h2>Pages</h2>
      {pages.length === 0 && <InlineState icon={<FileText />} title="No pages saved" />}
      {pages.map((page) => (
        <div className="page-card" key={page.page_number}>
          <div className="page-number">Page {page.page_number}</div>
          {page.image_url && <img src={page.image_url} alt={`Page ${page.page_number} preview`} />}
          <p>{page.text || page.markdown || 'No text extracted for this page.'}</p>
        </div>
      ))}
    </div>
  );
}

function Inspector({ document, elements, chunks }: { document: DocumentItem; elements: ElementResult[]; chunks: ChunkResult[] }) {
  return (
    <aside className="panel inspector">
      <h2>Inspector</h2>
      <dl>
        <dt>SHA-256</dt><dd>{document.sha256.slice(0, 18)}...</dd>
        <dt>MIME</dt><dd>{document.mime_type}</dd>
        <dt>Elements</dt><dd>{elements.length}</dd>
        <dt>Chunks</dt><dd>{chunks.length}</dd>
      </dl>
      {document.latest_job?.warnings?.length ? (
        <div className="warning-list">
          <strong>Warnings</strong>
          {document.latest_job.warnings.map((warning) => <p key={warning}>{warning}</p>)}
        </div>
      ) : null}
      <div className="export-list">
        <a href={api.exportUrl(document.id, 'json')}>Download JSON</a>
        <a href={api.exportUrl(document.id, 'markdown')}>Download Markdown</a>
        <a href={api.exportUrl(document.id, 'chunks')}>Download chunks</a>
      </div>
    </aside>
  );
}

function ChunksView({ chunks }: { chunks: ChunkResult[] }) {
  if (!chunks.length) return <InlineState icon={<Layers3 />} title="No chunks generated" />;
  return <div className="chunks-list">{chunks.map((chunk) => <div key={chunk.id}><strong>Chunk {chunk.ordinal}</strong><span>Pages {chunk.page_start}-{chunk.page_end} · {chunk.token_estimate} tokens</span><p>{chunk.text}</p></div>)}</div>;
}

function SettingsPage() {
  const capabilities = useQuery({ queryKey: ['capabilities'], queryFn: api.capabilities });
  if (capabilities.isLoading) return <CenteredState icon={<Loader2 className="animate-spin" />} title="Loading settings" />;
  if (capabilities.isError || !capabilities.data) return <CenteredState icon={<AlertCircle />} title="Could not load settings" />;
  return (
    <section className="workspace">
      <div className="workspace-header"><div><h1>Settings</h1><p>Runtime capability and deployment posture.</p></div></div>
      <div className="settings-grid">
        <div className="panel"><h2>Runtime</h2><dl><dt>Version</dt><dd>{capabilities.data.version}</dd><dt>Storage</dt><dd>{capabilities.data.storage_dir}</dd><dt>Database</dt><dd>{capabilities.data.database}</dd><dt>Auth</dt><dd>{capabilities.data.auth_enabled ? 'enabled' : 'disabled for local development'}</dd><dt>GPU</dt><dd>{capabilities.data.gpu_enabled ? 'enabled' : 'disabled'}</dd></dl></div>
        <div className="panel"><h2>Processors</h2><div className="processor-list">{capabilities.data.processors.map((processor) => <div key={processor.name}><StatusIcon ok={processor.available} /><strong>{processor.name}</strong><span>{processor.available ? 'available' : 'not installed'} · {processor.capabilities.join(', ')}</span></div>)}</div></div>
      </div>
    </section>
  );
}

function TextOutput({ value }: { value: string }) {
  return <pre className="text-output">{value}</pre>;
}

function StatusBadge({ status }: { status: string }) {
  return <span className={`badge badge-${status}`}>{status}</span>;
}

function StatusIcon({ ok }: { ok: boolean }) {
  return ok ? <CheckCircle2 className="text-emerald-600" size={18} /> : <AlertCircle className="text-slate-400" size={18} />;
}

function CenteredState({ icon, title, body }: { icon: React.ReactNode; title: string; body?: string }) {
  return <div className="centered-state">{icon}<h1>{title}</h1>{body && <p>{body}</p>}</div>;
}

function InlineState({ icon, title, body }: { icon: React.ReactNode; title: string; body?: string }) {
  return <div className="inline-state">{icon}<strong>{title}</strong>{body && <span>{body}</span>}</div>;
}

function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export default App;
