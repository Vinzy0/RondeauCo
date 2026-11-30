# Rondeau & Co. study notes

## Main data flow

1. [Ingestion](../backend/ingest.py) reads the six PDFs in `data/`, splits the extracted text into overlapping chunks, and attaches a source name and page index to each chunk. MiniLM turns the chunks into vectors, which are lists of numbers that represent their text. FAISS saves a searchable index in `vector_store/`. Run ingestion before the first API startup and again when the PDFs change.
2. The [chat widget](../frontend/chat.js) sends a question and the earlier messages from the open page to `POST /ask`. The [FastAPI handler](../backend/main.py) checks the question and, if history is present, asks Llama 3.1 8B via OpenRouter to rewrite it as a standalone search query.
3. The backend embeds the search query with the same MiniLM model and asks FAISS for up to four of the closest chunks. It sends their text, the conversation, and the original question to the model in the answer prompt.
4. The backend sends a `sources` event with the retrieved PDF filenames without their extensions, then `token` events with answer text, and finally a `done` event. The widget updates the answer as text arrives and adds the source labels when it gets `done`.

## Three hardest parts

1. **Keeping useful context when splitting PDFs.** Ingestion targets 600-character chunks with up to 100 characters of overlap. Overlap helps preserve details near a split, and source metadata lets the backend show which PDFs it retrieved.
2. **Searching for a follow-up with an implied topic.** After a question about the dining room's Friday hours, “What about Saturday?” needs the dining room context for retrieval. The rewrite makes that context explicit. It adds a model call, and a bad rewrite can pull in the wrong excerpts.
3. **Handling partial data in a streamed reply.** A network read can end in the middle of an event line. The widget saves the incomplete line and joins it with the next read before parsing the JSON.

## Ten interview questions

1. **What did you build yourself?** I built the website and chat widget, the PDF ingestion and retrieval pipeline, and the FastAPI backend.
2. **What makes this retrieval-augmented generation (RAG)?** The app searches the restaurant PDFs for relevant excerpts and supplies them to the language model before it writes an answer.
3. **What does MiniLM do, and what does FAISS do?** MiniLM converts passages and queries into vectors. FAISS searches for the stored vectors closest to the query vector.
4. **Why are there two commands to start the backend on a fresh clone?** `python ingest.py` builds the index files. Uvicorn then starts the app, which loads those files when it imports.
5. **Why keep the PDF name with each chunk?** The search returns pieces of text, and the metadata lets the app show the document each piece came from.
6. **Which question reaches the answer prompt after a rewrite?** The rewritten question drives retrieval. The answer prompt gets the original question, chat history, and retrieved excerpts.
7. **Why stream the reply?** The browser can start displaying text while the model is still generating it.
8. **Where is the conversation stored?** The widget holds it in a JavaScript array on the open page and sends previous messages with each request. Reloading the page clears that array.
9. **What do the source labels tell you?** They identify the PDFs retrieved for the prompt. The model can still misread an excerpt or make a claim the excerpts fail to support.
10. **How would you debug a wrong answer?** Inspect the rewritten query and the returned excerpts first. If they contain the needed fact, inspect how the prompt and model used that context.
