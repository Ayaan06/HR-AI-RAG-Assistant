# Retrieval and citations

The API authenticates the caller and obtains employee scope from the database.
Only approved, indexed, effective policies in that scope are eligible. The newest
effective version is selected per policy; employees cannot read superseded versions.
Administrators can request authorized historical versions through the tools.

PostgreSQL retrieves keyword matches and cosine vector matches. Reciprocal rank
fusion uses `1 / (60 + rank)`; lexical overlap adds a configurable-stage reranking
signal. The default candidate limit is 20 and context limit six. SQLite uses a
Python lexical/cosine reference path for tests. Default vectors use deterministic
256-dimensional feature hashing. This is **not semantic retrieval**.

Offline eligibility also requires a meaningful title term match to reduce false
positives from hash collisions. This can miss paraphrases and synonyms. A follow-up
with a pronoun incorporates the most recent question, capped at 500 characters.
This is a basic context heuristic, not comprehensive conversational understanding.

Offline responses copy source excerpts. External LLMs are asked to return source
identifiers and verbatim quotes; quotes and identifiers are checked against the
retrieved evidence. Provider errors produce an abstention. Sources expose document,
version, chunk, section, page where available, date, excerpt and a server-built URL.
Document access is reauthorized on download. Stored responses are withdrawn after
their source version becomes inaccessible.

Provider settings: `LLM_PROVIDER` = extractive / openai / ollama / azure;
`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`; Azure additionally uses `AZURE_ENDPOINT`
and `AZURE_API_VERSION`. `EMBEDDING_PROVIDER=local` is offline; other values call
the configured provider's embeddings endpoint. This schema requires 256 dimensions.
Safe multi-model index migration is not yet implemented. Live calls are unverified.
