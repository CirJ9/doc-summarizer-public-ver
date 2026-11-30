import { useEffect, useRef, useState } from 'react';
import { askQuestion } from '../api';
import { saveMessage, watchMessages } from '../store';

export default function ChatPanel({ uid, document: doc, online }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [thinking, setThinking] = useState(false);
  const [error, setError] = useState('');
  const listRef = useRef(null);
  const docId = doc?.id;

  // Load the chat history for the open document.
  useEffect(() => {
    setMessages([]);
    setError('');
    setInput('');
    if (!docId) return undefined;
    return watchMessages(uid, docId, setMessages, (err) => setError(err.message));
  }, [uid, docId]);

  // Scroll to the newest message.
  useEffect(() => {
    const el = listRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, thinking]);

  const send = async (raw) => {
    const question = (raw ?? input).trim();
    if (!question || thinking || !doc || !online) return;

    setInput('');
    setError('');
    setThinking(true);
    const history = messages.map(({ role, content }) => ({ role, content }));
    try {
      await saveMessage(uid, doc.id, 'user', question);
      const { answer } = await askQuestion(doc.text, question, history);
      await saveMessage(uid, doc.id, 'assistant', answer);
    } catch (err) {
      setError(err.message);
    } finally {
      setThinking(false);
    }
  };

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  const disabled = !doc || !online || thinking;

  return (
    <aside className="chat-panel" aria-label="Ask about this document">
      <div className="chat-header">Ask about this document</div>

      <div className="chat-body" ref={listRef}>
        {!doc && <p className="muted small center chat-empty">Open or upload a document to start asking questions.</p>}

        {doc && messages.length === 0 && !thinking && (
          <p className="muted small center chat-empty">
            Ask anything about <strong>{doc.title}</strong>, or try one of the suggested questions below.
          </p>
        )}

        {messages.map((m) => (
          <div key={m.id} className={`bubble ${m.role}`}>
            {m.content}
          </div>
        ))}

        {thinking && (
          <div className="bubble assistant thinking" aria-live="polite">
            <span className="typing"><i /><i /><i /></span>
          </div>
        )}
        {error && <div className="bubble error" role="alert">{error}</div>}
      </div>

      {doc && (doc.questions || []).length > 0 && (
        <div className="suggestions">
          <div className="suggestions-label">Suggested questions</div>
          {doc.questions.map((q, i) => (
            <button key={i} className="suggestion" onClick={() => send(q)} disabled={disabled} title={q}>
              <span>{q}</span>
              <span aria-hidden="true">→</span>
            </button>
          ))}
        </div>
      )}

      <div className="chat-input">
        {doc && !online && <p className="small muted">You're offline. Questions need an internet connection.</p>}
        <div className="chat-input-row">
          <textarea
            placeholder="Ask anything about this document"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={onKeyDown}
            disabled={disabled}
            rows={2}
            maxLength={2000}
            aria-label="Your question"
          />
          <button className="send-btn" onClick={() => send()} disabled={disabled || !input.trim()} aria-label="Send question">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 19V5" /><path d="m5 12 7-7 7 7" /></svg>
          </button>
        </div>
        {doc && <p className="ai-note small">Answers are AI-generated from this document only.</p>}
      </div>
    </aside>
  );
}
