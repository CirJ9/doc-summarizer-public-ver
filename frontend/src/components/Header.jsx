import { useEffect, useRef, useState } from 'react';

export default function Header({ user, onMenu, canInstall, onInstall, onSignOut }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef(null);

  // Close the user menu when clicking anywhere else.
  useEffect(() => {
    if (!menuOpen) return undefined;
    const close = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false);
    };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, [menuOpen]);

  const name = user.displayName || user.email || 'User';
  const initials = name
    .split(/\s+/)
    .map((p) => p[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();

  return (
    <header className="header">
      <button className="icon-btn menu-btn" onClick={onMenu} aria-label="Open document list">
        <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M3 6h18M3 12h18M3 18h18" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
        </svg>
      </button>

      <div className="brand">
        <img src="/icons/icon-192.png" alt="Logo" className="brand-logo" width="34" height="34" />
        <span className="brand-name">Document Summarizer</span>
      </div>

      <div className="header-right" ref={menuRef}>
        {canInstall && (
          <button className="btn btn-outline btn-sm install-btn" onClick={onInstall}>
            Install app
          </button>
        )}
        <span className="username">{name}</span>
        <button
          className="avatar"
          onClick={() => setMenuOpen((o) => !o)}
          aria-haspopup="menu"
          aria-expanded={menuOpen}
          aria-label="User menu"
        >
          {user.photoURL ? (
            <img src={user.photoURL} alt="" referrerPolicy="no-referrer" />
          ) : (
            initials
          )}
        </button>
        {menuOpen && (
          <div className="user-menu" role="menu">
            <div className="user-menu-info">
              <strong>{user.displayName || 'Signed in'}</strong>
              <span>{user.email}</span>
            </div>
            <button role="menuitem" onClick={onSignOut}>
              Sign out
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
