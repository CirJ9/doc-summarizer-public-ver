// Calls to the Flask backend. The OpenAI key lives ONLY on the backend;
// the browser just sends the user's Firebase sign-in token.
import { auth } from './firebase';

const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:5000').replace(/\/$/, '');
const TIMEOUT_MS = 120_000; // AI calls + Render wake-up can take a while

async function request(path, { method = 'GET', body, isForm = false } = {}) {
  const headers = {};
  const user = auth.currentUser;
  if (user) headers.Authorization = `Bearer ${await user.getIdToken()}`;
  if (body && !isForm) headers['Content-Type'] = 'application/json';

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);

  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: isForm ? body : body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === 'AbortError') throw new Error('The server took too long to respond. Please try again.');
    if (!navigator.onLine) throw new Error("You're offline. Connect to the internet to use the AI features.");
    throw new Error('Could not reach the server. It may be waking up, so try again in a few seconds.');
  } finally {
    clearTimeout(timer);
  }

  let data = {};
  try {
    data = await response.json();
  } catch {
    /* non-JSON response */
  }
  if (!response.ok) throw new Error(data.error || `Server error (${response.status}).`);
  return data;
}

/** Ping the backend so a sleeping Render server starts waking up early. */
export function warmUpServer() {
  return fetch(`${API_URL}/api/health`).then((r) => r.ok).catch(() => false);
}

export function analyzeFile(file) {
  const form = new FormData();
  form.append('file', file);
  return request('/api/analyze', { method: 'POST', body: form, isForm: true });
}

export function analyzeText(text, title) {
  return request('/api/analyze', { method: 'POST', body: { text, title } });
}

export function askQuestion(text, question, history) {
  return request('/api/ask', { method: 'POST', body: { text, question, history } });
}
