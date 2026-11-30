import { useState } from 'react';
import { pad2, timeAgo } from '../utils';

export default function DocumentView({ document: doc, onDelete }) {
  const [showText, setShowText] = useState(false);

  return (
    <article className="doc-view">
      <div className="doc-view-top">
        <p className="eyebrow">Document summary</p>
        <button className="btn btn-sm btn-danger-text" onClick={onDelete} aria-label="Delete document">
          Delete
        </button>
      </div>
      <h1 className="doc-title">{doc.title || doc.fileName}</h1>

      <p className="doc-meta">
        <span className={`type-badge t-${doc.fileType || 'txt'}`}>{(doc.fileType || 'txt').toUpperCase()}</span>
        <span>{doc.fileName}</span>
        <span className="sep">•</span>
        <span>{timeAgo(doc.createdAt)}</span>
        <span className="sep">•</span>
        <span>{(doc.charCount || doc.text?.length || 0).toLocaleString()} characters</span>
      </p>

      {doc.truncated && (
        <p className="warning-box">
          This document was very long, so only the first part was used for the summary and answers.
        </p>
      )}

      <section className="box summary-box">
        <h2 className="box-label">AI Summary</h2>
        <p className="prewrap">{doc.summary}</p>
      </section>

      <h2 className="section-heading">Key takeaways</h2>
      <ol className="takeaways">
        {(doc.takeaways || []).map((t, i) => (
          <li key={i} className="takeaway">
            <span className="takeaway-num">{pad2(i + 1)}</span>
            <p><span>{t}</span></p>
          </li>
        ))}
      </ol>

      <p className="ai-note">
        AI-generated content can contain mistakes. Check important details against the original document.
      </p>

      <details className="source-text" open={showText} onToggle={(e) => setShowText(e.currentTarget.open)}>
        <summary>View the extracted text (what the AI read)</summary>
        {showText && <pre>{doc.text}</pre>}
      </details>
    </article>
  );
}
