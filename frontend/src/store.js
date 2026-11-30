// Firestore reads/writes. Data layout:
//   users/{uid}/documents/{docId}                -> title, summary, takeaways, questions, text ...
//   users/{uid}/documents/{docId}/messages/{id}  -> role, content, createdAt
import {
  addDoc,
  collection,
  deleteDoc,
  doc,
  getDocs,
  onSnapshot,
  orderBy,
  query,
} from 'firebase/firestore';
import { db } from './firebase';

const docsCol = (uid) => collection(db, 'users', uid, 'documents');
const msgsCol = (uid, docId) => collection(db, 'users', uid, 'documents', docId, 'messages');

export function watchDocuments(uid, onChange, onError) {
  const q = query(docsCol(uid), orderBy('createdAt', 'desc'));
  return onSnapshot(
    q,
    (snap) => onChange(snap.docs.map((d) => ({ id: d.id, ...d.data() }))),
    onError,
  );
}

export function watchMessages(uid, docId, onChange, onError) {
  const q = query(msgsCol(uid, docId), orderBy('createdAt', 'asc'));
  return onSnapshot(
    q,
    (snap) => onChange(snap.docs.map((d) => ({ id: d.id, ...d.data() }))),
    onError,
  );
}

export async function saveDocument(uid, data) {
  const ref = await addDoc(docsCol(uid), { ...data, createdAt: Date.now() });
  return ref.id;
}

export function saveMessage(uid, docId, role, content) {
  return addDoc(msgsCol(uid, docId), { role, content, createdAt: Date.now() });
}

export async function deleteDocument(uid, docId) {
  const msgs = await getDocs(msgsCol(uid, docId));
  await Promise.all(msgs.docs.map((m) => deleteDoc(m.ref)));
  await deleteDoc(doc(db, 'users', uid, 'documents', docId));
}
