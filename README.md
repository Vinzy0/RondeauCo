# Rondeau & Co.

A fictional restaurant website with a chatbot that answers menu, FAQ, and private-event questions using six bundled PDFs.

**Role** · Solo portfolio project. Vince built the website, PDF ingestion, retrieval, FastAPI backend, and chat widget.

**Stack** · HTML, CSS, and vanilla JavaScript, plus Python, FastAPI, LangChain, MiniLM embeddings, FAISS, and Llama 3.1 8B Instruct via OpenRouter.

## Key decisions

- **Retrieval-augmented generation (RAG).** FAISS finds relevant PDF excerpts, and the answer prompt asks the model to use those excerpts as its source.
- **Rewrite follow-ups before searching.** The model uses chat history to turn a question like “What about Saturday?” into a search that includes the topic.
- **Stream the reply.** FastAPI sends source names and answer text as server-sent events so the widget can show the reply as it arrives.

For the data flow and interview practice, see the [study notes](docs/STUDY_NOTES.md).

## Run locally

You need Python and an OpenRouter API key with access to the configured model. From the repository root, create a virtual environment.

```sh
cd backend
python -m venv venv
```

Activate it with `.\venv\Scripts\Activate.ps1` in Windows PowerShell or `source venv/bin/activate` on macOS or Linux. Then install the dependencies.

```sh
python -m pip install -r requirements.txt
```

Create `backend/.env` with these values and keep your API key private.

```dotenv
OPENROUTER_API_KEY=your_api_key_here
VECTOR_STORE_PATH=../vector_store
```

From `backend/`, **build the FAISS index before starting the API**. A fresh clone needs this step because FastAPI loads the generated index at startup.

```sh
python ingest.py
python -m uvicorn main:app --reload
```

The widget points to Render by default. Use this `API_BASE` line in your local copy of [frontend/chat.js](frontend/chat.js).

```js
const API_BASE = 'http://127.0.0.1:8000';
```

From the repository root in a second terminal, serve the website.

```sh
cd frontend
python -m http.server 5500
```

Open [localhost:5500](http://localhost:5500) and ask “What are the main dining room hours on Friday?”

## What the AI got wrong

TODO for Vince to add an example he can verify.
