<p align="center">
  <img src="assets/banner.svg" alt="PolicyPadho. Ask your policy, read the clause. A marker highlights the exact sentence on page 4 of a policy and the answer appears." width="100%">
</p>

<p align="center">
  <b>Ask an insurance policy a question in plain words.<br>Get the answer, the page, and the exact sentence that proves it.</b>
</p>

<p align="center">
  <a href="https://clausewise-ruby.vercel.app"><img src="https://img.shields.io/badge/Try_it_live-2f43e0?style=for-the-badge" alt="Try it live"></a>
  <a href="#-run-it-in-4-steps"><img src="https://img.shields.io/badge/Run_it_in_4_steps-ffe14d?style=for-the-badge&logoColor=14163b" alt="Run it in 4 steps"></a>
  <a href="#-how-it-works"><img src="https://img.shields.io/badge/How_it_works-14163b?style=for-the-badge" alt="How it works"></a>
  <a href="#-does-it-get-the-answers-right"><img src="https://img.shields.io/badge/Accuracy-0b8059?style=for-the-badge" alt="Accuracy"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Next.js_16-14163b?logo=nextdotjs&logoColor=white" alt="Next.js 16">
  <img src="https://img.shields.io/badge/React_19-14163b?logo=react&logoColor=61dafb" alt="React 19">
  <img src="https://img.shields.io/badge/TypeScript-14163b?logo=typescript&logoColor=3178c6" alt="TypeScript">
  <img src="https://img.shields.io/badge/Tailwind_4-14163b?logo=tailwindcss&logoColor=38bdf8" alt="Tailwind 4">
  <img src="https://img.shields.io/badge/Python_3.12-14163b?logo=python&logoColor=ffe14d" alt="Python 3.12">
  <img src="https://img.shields.io/badge/FastAPI-14163b?logo=fastapi&logoColor=009688" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL_+_pgvector-14163b?logo=postgresql&logoColor=8ab4f8" alt="PostgreSQL and pgvector">
  <img src="https://img.shields.io/badge/Docker-14163b?logo=docker&logoColor=2496ed" alt="Docker">
</p>

---

## 💡 Why it exists

A health policy is about 50 pages long. The good news is on page 11, and the waiting period that cancels it is
on page 28. Most people find that second page when a claim is refused.

A normal chatbot makes this worse: it sounds sure even when it is wrong. **PolicyPadho has to prove every point.**
Code looks up each quote in the policy itself. No matching quote, no point.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/answer-dark.png">
    <img src="assets/answer-light.png" alt="A question about knee surgery, with the answer on the left and the highlighted clause in the policy on the right" width="100%">
  </picture>
</p>

## ✨ What you can do with it

| | |
|---|---|
| 🔎 **Ask a listed policy** | Health and term policies of Indian insurers, with the version number (UIN) shown |
| 🖍️ **See the proof** | The PDF opens at the right page with the exact words highlighted |
| ⚠️ **Find the catch** | Waiting periods, exclusions, limits and co-payments are searched for every time, even if you don't ask |
| 🔒 **Upload your own policy** | Private, readable for 60 minutes, and you can delete it at once. Files that aren't about insurance are refused |
| ⚡ **Watch it think** | Searching, reading, then each checked point appears as it is confirmed |
| 🔑 **Bring your own key** | 2 free questions a day, 5 with an account, then your own free Groq or Google key. It is never stored |
| ⭐ **Keep favourites** | Accounts, favourites, and official contacts of each insurer |
| 🌗 **Light, dark, system** | Works on phones too |

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/home-dark.png">
    <img src="assets/home-light.png" alt="The PolicyPadho home page" width="100%">
  </picture>
</p>

## 🚀 Run it in 4 steps

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/), [uv](https://docs.astral.sh/uv/) and a
free API key from [Groq](https://console.groq.com/keys).

**1. Get the code**

```bash
git clone https://github.com/Shashi5657/clausewise.git
cd clausewise
```

**2. Add your key.** Copy `backend/.env.example` to `backend/.env` and put your key after `LLM_API_KEY=`

**3. Start everything**

```bash
docker compose --profile full up -d --build
```

**4. Add the sample policy, then open <http://localhost:3000>**

```bash
cd backend
uv run policypadho add samples/sample-policy.pdf --insurer "Example General" --title "Sample Shield"
```

Try: *"Is knee surgery covered?"* or *"My father is 65. What will he pay?"*

<details>
<summary><b>Run it without Docker for the website and API</b> (for changing the code)</summary>

You also need Node.js 22. Use three terminals:

```bash
docker compose up -d --wait                            # 1. only the database

cd backend                                             # 2. API
uv run uvicorn policypadho.api:app --port 8000

cd frontend                                            # 3. website, http://localhost:3000
npm install
npm run dev
```

</details>

<details>
<summary><b>Add real policies, open the admin page, switch the AI model</b></summary>

**Add a policy.** Download the policy wording from the insurer's own website, then:

```bash
cd backend
uv run policypadho add path/to/policy.pdf --insurer "Insurer" --title "Plan" --source-url "https://..."
```

Policy PDFs belong to the insurers, so they are not in this repository.

**Admin page.** Create an account on the website, then run `uv run policypadho make-admin your@email` and open
<http://localhost:3000/admin>.

**Another AI model.** Change these lines in `backend/.env` and restart. No code changes:

```ini
LLM_PROVIDER=groq            # or gemini, or ollama for a local model
LLM_MODEL=openai/gpt-oss-120b
LLM_BACKUP_MODEL=openai/gpt-oss-20b
```

</details>

## 🧠 How it works

```mermaid
flowchart LR
    Q([Your question]) --> S1[Search by<br/>meaning]
    Q --> S2[Search by<br/>rare words]
    Q --> S3[Search for<br/>the catch]
    S1 --> M{{Merge}}
    S2 --> M
    S3 --> M
    M --> AI[AI writes points<br/>with exact quotes]
    AI --> C{Is the quote<br/>really in the policy?}
    C -- yes --> A([Shown with page<br/>and highlight])
    C -- no --> X([Removed])

    style Q fill:#ffe14d,stroke:#14163b,color:#14163b
    style A fill:#0b8059,stroke:#0b8059,color:#fff
    style X fill:#d42650,stroke:#d42650,color:#fff
    style C fill:#14163b,stroke:#ffe14d,color:#fff
```

This is RAG (retrieval-augmented generation): *find* the right pieces first, then let the AI answer from them only.

**The parts I'm most proud of**

- **The quote check.** The AI can invent a convincing sentence, so code searches for its words in the policy. The page
  number comes from the database, never from the AI.
- **Three searches, not one.** *Meaning* finds "childbirth" when you ask about "delivery". *Rare words* finds
  "cataract" in a long list. The third looks for exclusions and waiting periods of the same topic. On a real 53-page
  policy, this raised the questions with the right pages found from 4 to 12 out of 12.
- **Streaming that stays honest.** The AI's reply is read while it is still being written, but each point is shown only
  after its quote is confirmed.
- **Plans that differ.** Some tables have one column for each plan, and an AI easily picks the wrong one. If the values
  differ, code tells you to check your own plan's column instead of guessing.
- **Broken PDFs.** Some insurers' files read as "speci�ed". Code repairs such words, but only when it recognises them.

<details>
<summary><b>More decisions: privacy, limits, accounts and keys</b></summary>

- **Uploads.** You get a random token, and only its hash is stored. Without it, the document looks as if it doesn't
  exist. The PDF is never saved. Its text is, until it expires.
- **Document check.** Counting insurance words is free and stops CVs and recipes. The AI then decides on harder cases,
  such as a news article about insurance. If the AI is unavailable, the file is refused.
- **Free questions.** One SQL statement adds one *only if* the counter is below the limit, so two requests at the same
  moment can't both take the last question. A question that fails is given back.
- **Your own key.** It stays in the browser tab, travels with each question, and is never saved or logged. The provider
  comes from a fixed list, so nobody can make the server call another address.
- **Accounts.** Argon2 password hashes, an `httpOnly` and `SameSite` session cookie, and every admin route is checked on
  the server.

</details>

<details>
<summary><b>What each backend file does</b></summary>

| File | Job | Like this in JavaScript |
|---|---|---|
| `pdf_reader.py`, `repair.py` | PDF to pages, broken words repaired | A parser that returns an array of pages |
| `guard.py` | Refuses other documents | Validation middleware |
| `clauses.py` | Cuts pages into clauses | `pages.flatMap(splitIntoClauses)` |
| `embeddings.py` | Text to 384 numbers that hold its meaning | `text => number[]` |
| `store.py`, `library.py` | Database queries | A data-access module |
| `search.py` | Finds the right pieces | A `filter()` that compares meaning |
| `llm.py` | Calls the AI chosen in `.env` | An axios client with a changeable `baseURL` |
| `answers.py` | Builds and checks the answer | A service function with a zod-style check |
| `limits.py`, `accounts.py` | Free questions, sign-in | `express-rate-limit`, `express-session` |
| `api.py` | HTTP routes | An Express router |

</details>

## 🎯 Does it get the answers right?

**10 of 12 questions passed** on a real 53-page health policy. An answer passes only if it has the right facts **and**
cites the right pages.

| | |
|---|---|
| Model and date | `gemini-3.5-flash-lite`, 24 December 2026, one run |
| New questions, never used to improve the app | 3 of 4 |
| Older questions, some used to improve the app | 7 of 8 |
| What failed | One answer said "high BMI" instead of the numbers. One didn't warn that plans differ, a bug that is now fixed |

It's a small test on one policy, so it's a check, not a promise for every policy or model.

**Search alone:** for 72 of 72 test questions across 15 real policies (8 health, 7 term), the right text reaches the AI.
Two of them failed at first and led to a fix.

```bash
cd backend
uv run pytest                                                  # tests, free
uv run python evals/search_check.py evals/library.json         # does search find the right text? free
uv run python evals/run.py evals/optima_secure_unseen.json     # are the answers right? uses the AI
```

**Known limits:** scanned PDFs are refused because they hold pictures of text. The app sends no email, so a forgotten
password can't be reset. Small AI models make more mistakes than large ones.

## 🌍 Put it online

Free on [Vercel](https://vercel.com) (website and API) and [Neon](https://neon.com) (database).

1. **Database.** Create a project on Neon. Put its connection string in `backend/.env` as `ONLINE_DATABASE_URL=...`, then
   copy your policies there: `cd backend` and `uv run python copy_policies.py`
2. **API.** On Vercel, import this repository with **`backend`** as the root directory. Set `DATABASE_URL`, `LLM_PROVIDER`,
   `LLM_MODEL`, `LLM_BACKUP_MODEL`, `LLM_API_KEY` and `PRODUCTION=1`.
3. **Website.** Import the same repository again with **`frontend`** as the root directory. Set `API_URL` to the address of
   the API.

Type keys into the host's own settings page, never into the code.

---

<p align="center">
  <b>PolicyPadho explains documents. It doesn't sell, rank or recommend insurance.</b><br>
  It isn't connected to any insurer, and an answer is not a final coverage decision.
</p>

<p align="center">
  More of my work: <a href="https://shashis-portfolio.netlify.app">Portfolio</a> · <a href="https://github.com/Shashi5657/tic-tac-toe">Game Hub</a>
</p>
