import { useEffect, useMemo, useState } from 'react';
import { onAuthStateChanged, signInWithPopup, signOut } from 'firebase/auth';
import { auth, googleProvider } from './firebase';
import { warmUpServer } from './api';
import { deleteDocument, watchDocuments } from './store';
import { useInstallPrompt, useOnline } from './hooks';
import Header from './components/Header.jsx';
import Sidebar from './components/Sidebar.jsx';
import NewDocument from './components/NewDocument.jsx';
import DocumentView from './components/DocumentView.jsx';
import ChatPanel from './components/ChatPanel.jsx';
import LoginScreen from './components/LoginScreen.jsx';

export default function App() {
  const [user, setUser] = useState(undefined); // undefined = still checking
  const [authError, setAuthError] = useState('');
  const [documents, setDocuments] = useState([]);
  const [docsError, setDocsError] = useState('');
  const [selectedId, setSelectedId] = useState(null); // null = "New Document" screen
  const [search, setSearch] = useState('');
  const [sidebarOpen, setSidebarOpen] = useState(false); // mobile drawer
  const [mobileTab, setMobileTab] = useState('summary'); // mobile: summary | chat
  const [serverReady, setServerReady] = useState(null); // null = checking

  const online = useOnline();
  const { canInstall, install } = useInstallPrompt();

  // Keep track of who is signed in (Firebase remembers the session, even offline).
  useEffect(() => onAuthStateChanged(auth, (u) => setUser(u)), []);

  // Wake the backend as soon as someone signs in (Render free tier sleeps).
  useEffect(() => {
    if (!user || !online) return;
    setServerReady(null);
    warmUpServer().then(setServerReady);
  }, [user, online]);

  // Live list of this user's documents.
  useEffect(() => {
    if (!user) {
      setDocuments([]);
      return undefined;
    }
    return watchDocuments(
      user.uid,
      (docs) => {
        setDocuments(docs);
        setDocsError('');
      },
      (err) => setDocsError(err.message),
    );
  }, [user]);

  const selected = useMemo(
    () => documents.find((d) => d.id === selectedId) || null,
    [documents, selectedId],
  );

  const handleSignIn = async () => {
    setAuthError('');
    try {
      await signInWithPopup(auth, googleProvider);
    } catch (err) {
      if (err.code !== 'auth/popup-closed-by-user') setAuthError(err.message);
    }
  };

  const openDocument = (id) => {
    setSelectedId(id);
    setSidebarOpen(false);
    setMobileTab('summary');
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this document and its chat history?')) return;
    setSelectedId(null);
    await deleteDocument(user.uid, id);
  };

  if (user === undefined) {
    return <div className="splash">Loading…</div>;
  }
  if (!user) {
    return <LoginScreen onSignIn={handleSignIn} error={authError} online={online} />;
  }

  return (
    <div className="app">
      <Header
        user={user}
        onMenu={() => setSidebarOpen((o) => !o)}
        canInstall={canInstall}
        onInstall={install}
        onSignOut={() => signOut(auth)}
      />

      {!online && (
        <div className="offline-banner" role="status">
          You're offline. Saved documents are still available; uploading and asking questions need a connection.
        </div>
      )}
      {docsError && <div className="error-banner">Could not load your documents: {docsError}</div>}

      <div className={`layout ${selected ? 'has-doc' : ''} tab-${mobileTab}`}>
        <Sidebar
          documents={documents}
          selectedId={selectedId}
          search={search}
          onSearch={setSearch}
          onSelect={openDocument}
          onNew={() => openDocument(null)}
          open={sidebarOpen}
          onClose={() => setSidebarOpen(false)}
        />

        {selected && (
          <div className="mobile-tabs" role="tablist">
            <button
              role="tab"
              aria-selected={mobileTab === 'summary'}
              className={mobileTab === 'summary' ? 'active' : ''}
              onClick={() => setMobileTab('summary')}
            >
              Summary
            </button>
            <button
              role="tab"
              aria-selected={mobileTab === 'chat'}
              className={mobileTab === 'chat' ? 'active' : ''}
              onClick={() => setMobileTab('chat')}
            >
              Ask questions
            </button>
          </div>
        )}

        <main className="main-panel">
          {selected ? (
            <DocumentView document={selected} onDelete={() => handleDelete(selected.id)} />
          ) : (
            <NewDocument
              uid={user.uid}
              online={online}
              serverReady={serverReady}
              onCreated={(id) => openDocument(id)}
            />
          )}
        </main>

        <ChatPanel uid={user.uid} document={selected} online={online} />
      </div>
    </div>
  );
}
