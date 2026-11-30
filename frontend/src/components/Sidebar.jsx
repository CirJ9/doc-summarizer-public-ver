import { timeAgo } from '../utils';
import { useTick } from '../hooks';

export default function Sidebar({ documents, selectedId, search, onSearch, onSelect, onNew, open, onClose }) {
  useTick();

  const term = search.trim().toLowerCase();
  const filtered = term
    ? documents.filter(
        (d) =>
          (d.title || '').toLowerCase().includes(term) ||
          (d.fileName || '').toLowerCase().includes(term),
      )
    : documents;

  return (
    <>
      {open && <div className="drawer-backdrop" onClick={onClose} aria-hidden="true" />}
      <aside className={`sidebar ${open ? 'open' : ''}`} aria-label="Your documents">
        <button className="btn btn-primary btn-block" onClick={onNew}>
          + New Document
        </button>

        <div className="search-wrap">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
          <input
          type="search"
          className="search"
          placeholder="Search"
          value={search}
          onChange={(e) => onSearch(e.target.value)}
          aria-label="Search your documents"
          />
        </div>

        {documents.length > 0 && <div className="shelf-label">Your documents</div>}

        <div className="doc-list">
          {documents.length === 0 && <p className="muted small center">No documents yet. Upload one to get started.</p>}
          {documents.length > 0 && filtered.length === 0 && (
            <p className="muted small center">No documents match "{search}".</p>
          )}
          {filtered.map((d) => (
            <button
              key={d.id}
              className={`doc-card ${d.id === selectedId ? 'active' : ''}`}
              onClick={() => onSelect(d.id)}
            >
              <span className={`type-badge t-${d.fileType || 'txt'}`}>{(d.fileType || 'txt').toUpperCase()}</span>
              <span className="doc-card-title">{d.title || d.fileName}</span>
              <span className="doc-card-meta">{timeAgo(d.createdAt)}</span>
            </button>
          ))}
        </div>
      </aside>
    </>
  );
}
