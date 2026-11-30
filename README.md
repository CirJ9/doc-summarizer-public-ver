# Document Summarizer & Q&A (PWA)

Upload a PDF, Word, PowerPoint, Excel or text file (or paste text). The app gives you an
AI summary, key takeaways and suggested questions, and lets you chat with the document.

| Part | Tech | Hosted on |
|---|---|---|
| Frontend (PWA) | React + Vite + vite-plugin-pwa | Firebase Hosting |
| Backend | Python Flask | Render |
| Database + login | Firebase Firestore + Firebase Authentication (Google) | Firebase |
| LLM | OpenAI (Chat Completions + Structured Outputs) | — |

```
doc-summarizer/
├── backend/            Flask API (file reading + OpenAI)
│   ├── app.py          routes: /api/health, /api/analyze, /api/ask
│   ├── extractors.py   .txt .pdf .docx .pptx .xlsx → text
│   ├── llm.py          OpenAI prompts and calls
│   ├── auth.py         checks the Firebase login token
│   ├── tests/          pytest tests (no OpenAI key or internet needed)
│   ├── requirements.txt
│   └── requirements-dev.txt  adds pytest for running the tests
├── frontend/           React PWA
│   ├── src/            App, components, Firebase + API code
│   │   └── styles.css  the whole look: Cavite State University seal theme
│   ├── public/icons/   app icons for the manifest
│   ├── vite.config.js  PWA manifest + service worker settings
│   ├── firebase.json   Firebase Hosting config
│   └── firestore.rules database security rules
└── render.yaml         optional Render blueprint
```

---

## 0. What you need installed

- **Node.js 20 or newer**: https://nodejs.org (check with `node -v`)
- **Python 3.12 or newer**: https://python.org (check with `python --version`)
- **Git** and a **GitHub** account
- Firebase CLI: `npm install -g firebase-tools`

Accounts: **OpenAI** (with billing/credit), **Firebase** (Google account), **Render**.

---

## 1. Get an OpenAI API key

1. Go to https://platform.openai.com/api-keys and click **Create new secret key**.
2. Copy it somewhere safe. **Never put it in the frontend or commit it to GitHub.**
3. Add a few dollars of credit under **Settings → Billing**. This project costs cents.

The default model is `gpt-4o-mini` (cheap and fast). You can switch to a newer model from
https://platform.openai.com/docs/models by setting `OPENAI_MODEL` on the server, with no code change.

---

## 2. Set up Firebase

1. Open https://console.firebase.google.com and click **Create a project** (Google Analytics is not needed).
2. **Add a web app.** Click the `</>` icon, give it a name, and **don't** tick Firebase Hosting yet.
   Copy the `firebaseConfig` values it shows you.
3. **Turn on Google sign-in:** Build → **Authentication** → Get started → Sign-in method → **Google** → Enable → Save.
4. **Create the database:** Build → **Firestore Database** → Create database →
   choose location **asia-southeast1 (Singapore)** → start in **production mode**.
5. Note your **Project ID** (Project settings → General).

---

## 3. Run the backend on your computer

```bash
cd backend
python -m venv .venv
# Windows:      .venv\Scripts\activate
# Mac/Linux:    source .venv/bin/activate
pip install -r requirements.txt

# create your local settings file
copy .env.example .env        # Windows
cp .env.example .env          # Mac/Linux
```

Open `backend/.env` and fill in:

```
OPENAI_API_KEY=sk-...your real key...
OPENAI_MODEL=gpt-4o-mini
FIREBASE_PROJECT_ID=your-project-id
ALLOWED_ORIGINS=http://localhost:5173
AUTH_DISABLED=false
```

Start it:

```bash
python app.py
```

Open http://localhost:5000/api/health. You should see `{"model":"gpt-4o-mini","status":"ok"}`.

### Run the backend tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests use fake OpenAI responses and fake sign-in tokens, so they are free and need no
internet or `.env`. They cover file reading for every format, the API routes, sign-in checks,
CORS, the friendly error messages and the OpenAI prompt and history handling.

---

## 4. Run the frontend on your computer

In a **second** terminal:

```bash
cd frontend
npm install
copy .env.example .env        # Windows
cp .env.example .env          # Mac/Linux
```

Fill in `frontend/.env` with the `firebaseConfig` values from step 2, and:

```
VITE_API_URL=http://localhost:5000
```

Then:

```bash
npm run dev
```

Open http://localhost:5173, sign in with Google, and upload a file. 🎉

> The service worker (offline mode) only runs in a production build. To test PWA features locally:
> `npm run build` then `npm run preview` and open http://localhost:4173.
> (Add `http://localhost:4173` to `ALLOWED_ORIGINS` in `backend/.env` first.)

---

## 5. Push the code to GitHub

```bash
cd doc-summarizer
git init
git add .
git commit -m "Document Summarizer PWA"
```

Create an empty repo on GitHub, then follow its "push an existing repository" commands.
Run `git status` before committing: **`.env` files must NOT appear** (they're in `.gitignore`).

---

## 6. Deploy the backend to Render

1. https://dashboard.render.com → **New → Web Service** → connect your GitHub repo.
2. Settings:
   - **Root Directory:** `backend`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --workers 2 --timeout 120 --bind 0.0.0.0:$PORT`
   - **Instance type:** Free
   - **Region:** Singapore (closest to the Philippines)
3. **Environment variables:**

   | Key | Value |
   |---|---|
   | `OPENAI_API_KEY` | your key |
   | `OPENAI_MODEL` | `gpt-4o-mini` |
   | `FIREBASE_PROJECT_ID` | your project id |
   | `ALLOWED_ORIGINS` | `http://localhost:5173` for now (updated in step 8) |
   | `PYTHON_VERSION` | `3.12.7` |

4. Click **Create Web Service** and wait for "Live". Copy the URL, e.g. `https://doc-summarizer-api.onrender.com`.
5. Check `https://YOUR-URL.onrender.com/api/health` in a browser.

---

## 7. Deploy the frontend to Firebase Hosting

1. In `frontend/.env`, change `VITE_API_URL` to your Render URL (no trailing slash).
2. In `frontend/.firebaserc`, replace `your-firebase-project-id` with your project ID.
3. Then:

```bash
cd frontend
firebase login
npm run build
firebase deploy
```

This uploads the site **and** the Firestore security rules. You'll get a link like
`https://your-project.web.app`. That's your HTTPS hosted link.

---

## 8. Connect the two

On Render → your service → **Environment**, set `ALLOWED_ORIGINS` to:

```
https://your-project.web.app,https://your-project.firebaseapp.com,http://localhost:5173
```

Save. Render redeploys automatically. Then open your `web.app` link, sign in and test everything.

(Firebase Authentication already allows `web.app` and `firebaseapp.com` domains. If you use another
domain, add it under Authentication → Settings → **Authorized domains**.)

---

## 9. Check the PWA requirements

Open your hosted site in **Chrome** → DevTools (F12):

- **Application → Manifest:** name and icons show, no errors → *installable* ✅
- **Application → Service workers:** status "activated and running" ✅
- **Install:** click **Install app** in the header (or the install icon in the address bar) ✅
- **Offline:** DevTools → Network → set to **Offline** → reload. The app still opens and
  documents you've viewed are still readable. Uploading/asking show an offline message ✅
- **Responsive:** DevTools → device toolbar (Ctrl+Shift+M) → try a phone size ✅
- Optional: **Lighthouse** tab → run a report for a score to show in your presentation.

---

## Demo day checklist

- [ ] **5 minutes before:** open the hosted link so Render wakes up (free servers sleep after
      15 minutes idle). The "AI server ready" dot on the New Document screen turns green.
- [ ] Optional: a free ping at https://cron-job.org to `/api/health` every 10 minutes keeps it awake.
- [ ] OpenAI account has credit.
- [ ] Have sample files ready: one PDF, DOCX, PPTX, XLSX, TXT.
- [ ] Show: install → upload → summary → suggested question → own question → offline mode.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Could not reach the server" | Render is waking up (wait ~1 min), or `VITE_API_URL` is wrong. |
| Browser console says **CORS** error | Your site's exact URL isn't in `ALLOWED_ORIGINS` on Render. |
| "Your session has expired" on every request | `FIREBASE_PROJECT_ID` on Render doesn't match your Firebase project. |
| "The server's OpenAI key is invalid" | Re-copy `OPENAI_API_KEY` on Render. |
| "busy or out of credit" | Add credit at platform.openai.com → Billing. |
| Google sign-in popup closes / "unauthorized domain" | Add the domain under Firebase Authentication → Authorized domains. |
| "Missing or insufficient permissions" | Run `firebase deploy --only firestore:rules`. |
| "No text found in this PDF" | It's a scanned image; use a text PDF or paste the text. |
| Site shows an old version after redeploy | Refresh twice (the service worker updates in the background). |

---

## How it meets the project objectives (for your presentation)

1. **LLM API documentation:** uses OpenAI Chat Completions with **Structured Outputs** (a JSON schema)
   so the summary, takeaways and questions always come back in the right shape (`backend/llm.py`).
2. **PWA for a real need:** students and workers can understand long documents quickly.
3. **LLM powers key features:** summary, key takeaways, suggested questions, and document Q&A.
4. **Responsible AI:**
   - OpenAI key is stored **only** on the server (Render environment variable), never in the browser.
   - Every API call requires a verified Firebase login; CORS only allows our own site.
   - Firestore rules let each user see **only their own** documents.
   - Prompts tell the AI to answer **only from the document**, to say when something isn't in it,
     and to ignore instructions hidden inside uploaded files (prompt-injection defense).
   - The UI labels AI content and lets users **view the extracted text** to verify answers.
5. **Live demo:** see the checklist above.

### How a request flows

```
React (Firebase Hosting)
   │  1. user signs in with Google (Firebase Auth)
   │  2. uploads file + Firebase ID token
   ▼
Flask (Render) ── verifies token ── extracts text ── OpenAI ──► summary JSON
   │
   ▼
React saves result to Firestore (users/{uid}/documents/...) and shows it.
Questions: React sends document text + question → Flask → OpenAI → answer → saved to Firestore.
```
