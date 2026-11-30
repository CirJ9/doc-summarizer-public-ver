import { useEffect, useRef, useState } from 'react';
import { analyzeFile, analyzeText } from '../api';
import { saveDocument } from '../store';
import { ACCEPTED_EXTENSIONS, MAX_FILE_MB, validateFile } from '../utils';

const STAGES = [
  'Uploading and reading your document…',
  'The AI is reading the content…',
  'Writing the summary and key takeaways…',
  'Almost done…',
];

export default function NewDocument({ uid, online, serverReady, onCreated }) {
  const [mode, setMode] = useState('upload'); // upload | paste
  const [file, setFile] = useState(null);
  const [text, setText] = useState('');
  const [title, setTitle] = useState('');
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState(0);
  const [error, setError] = useState('');
  const inputRef = useRef(null);

  // Rotate the progress message while waiting for the server.
  useEffect(() => {
    if (!busy) return undefined;
    setStage(0);
    const id = setInterval(() => setStage((s) => Math.min(s + 1, STAGES.length - 1)), 4000);
    return () => clearInterval(id);
  }, [busy]);

  const pickFile = (f) => {
    if (!f) return;
    const problem = validateFile(f);
    setError(problem || '');
    setFile(problem ? null : f);
  };

  const onDrop = (e) => {
    e.preventDefault();
    setDragging(false);
    pickFile(e.dataTransfer.files?.[0]);
  };

  const canSubmit = online && !busy && (mode === 'upload' ? Boolean(file) : text.trim().length >= 20);

  const submit = async () => {
    if (!canSubmit) return;
    setBusy(true);
    setError('');
    try {
      const result = mode === 'upload' ? await analyzeFile(file) : await analyzeText(text, title);
      const id = await saveDocument(uid, {
        title: result.title,
        fileName: result.fileName,
        fileType: result.fileType,
        summary: result.summary,
        takeaways: result.takeaways,
        questions: result.questions,
        text: result.text,
        charCount: result.charCount,
        truncated: result.truncated,
      });
      setFile(null);
      setText('');
      setTitle('');
      onCreated(id);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="new-doc">
      <p className="eyebrow">New document</p>
      <h1 className="doc-title">What would you like to read today?</h1>
      <p className="muted">
        Upload a file or paste text. The AI will summarize it and you can ask questions about it.
      </p>

      <div className="segmented" role="tablist">
        <button role="tab" aria-selected={mode === 'upload'} className={mode === 'upload' ? 'active' : ''} onClick={() => setMode('upload')} disabled={busy}>
          Upload a file
        </button>
        <button role="tab" aria-selected={mode === 'paste'} className={mode === 'paste' ? 'active' : ''} onClick={() => setMode('paste')} disabled={busy}>
          Paste text
        </button>
      </div>

      {mode === 'upload' ? (
        <div
          key="upload"
          className={`dropzone ${dragging ? 'dragging' : ''} ${file ? 'has-file' : ''}`}
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          onClick={() => !busy && inputRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && inputRef.current?.click()}
        >
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPTED_EXTENSIONS.join(',')}
            hidden
            onChange={(e) => {
              pickFile(e.target.files?.[0]);
              e.target.value = '';
            }}
          />
          {file ? (
            <>
              <div className="dropzone-icon">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z" /><path d="M14 3v5h5" /><path d="m9 14 2 2 4-4" /></svg>
              </div>
              <strong>{file.name}</strong>
              <span className="muted small">{(file.size / 1024).toFixed(0)} KB · click to choose another file</span>
            </>
          ) : (
            <>
              <div className="dropzone-icon">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 15V4" /><path d="m7 9 5-5 5 5" /><path d="M5 15v3a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-3" /></svg>
              </div>
              <strong>Drop a file here, or click to browse</strong>
              <span className="muted small">Up to {MAX_FILE_MB} MB</span>
              <span className="format-row" aria-label="Supported formats">
                {['pdf', 'docx', 'pptx', 'xlsx', 'txt'].map((t) => (
                  <span key={t} className={`type-badge t-${t}`}>{t.toUpperCase()}</span>
                ))}
              </span>
            </>
          )}
        </div>
      ) : (
        <div className="paste-box" key="paste">
          <input
            className="input"
            placeholder="Title (optional)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            disabled={busy}
            maxLength={120}
          />
          <textarea
            className="input textarea"
            placeholder="Paste your document text here…"
            value={text}
            onChange={(e) => setText(e.target.value)}
            disabled={busy}
            rows={12}
          />
          <span className="muted small">{text.length.toLocaleString()} characters</span>
        </div>
      )}

      {error && <p className="error-text" role="alert">{error}</p>}

      <button className="btn btn-primary btn-lg" onClick={submit} disabled={!canSubmit}>
        {busy ? 'Working…' : 'Summarize'}
      </button>

      {busy && (
        <div className="progress" role="status">
          <span className="spinner" aria-hidden="true" />
          {STAGES[stage]}
        </div>
      )}

      <p className="server-status small">
        <span className={`dot ${!online ? 'off' : serverReady === null ? 'waking' : serverReady ? 'on' : 'off'}`} />
        {!online
          ? 'Offline: uploading needs an internet connection'
          : serverReady === null
            ? 'Connecting to the AI server (it may take up to a minute to wake up)…'
            : serverReady
              ? 'AI server ready'
              : 'AI server not reachable yet. It may still be waking up.'}
      </p>
    </section>
  );
}
