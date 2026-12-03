# Clinic Assistant: Agentic RAG Telegram Bot

A Telegram bot that answers a clinic's customer questions in Egyptian Arabic, using only the clinic's own policies. It's a small **agentic RAG** system: the model decides when it needs to search the knowledge base and what to search for.

**Stack:** Python · OpenAI (`gpt-5.4-mini`, `text-embedding-3-small`) · Supabase + pgvector · python-telegram-bot

## How it works

**Ingestion** (`ingest.py`)

```
policies.txt → paragraph chunks → embeddings → Supabase (pgvector)
```

**Answering** (`answer.py`)

```
message → model decides:
  ├─ greeting / small talk       → replies directly
  ├─ off-topic                   → politely declines
  └─ clinic question             → calls search_policies(query)
                                    → vector search in Supabase
                                    → answers only from the results
                                      (or a fixed "I don't know" reply)
```

The model rewrites the user's message into a focused search query, which helps with follow-ups ("and the follow-up visit?" → `سعر المتابعة`) and with questions that need more than one search.

### Plain RAG vs. agentic RAG

| | Plain RAG | Agentic RAG (this project) |
|---|---|---|
| Who decides to search | The code, on every message | The model, when needed |
| Small talk | Searches anyway | Replies naturally |
| Follow-up questions | Weak retrieval | Model writes a clear query |
| Multi-part questions | One search | Multiple searches |
| Cost | Lower | Every message calls the LLM; questions take 2 calls |

### Guardrails

- `business_id` comes from server config, never from the model.
- The model must answer only from tool results; otherwise it returns a fixed reply.
- Chunks below `MIN_SIMILARITY` are dropped before reaching the model.
- `MAX_TOOL_ROUNDS` caps the agent loop.
- Row Level Security is enabled on `documents`; all secrets live in `.env`.

## Project structure

| File | Purpose |
|---|---|
| `setup.sql` | `documents` table, RLS, and the `match_documents` search function |
| `config.py` | Models, thresholds, secrets, fixed replies |
| `rag.py` | Chunking, embeddings, vector search |
| `ingest.py` | Loads `policies.txt` into Supabase (replaces the previous version) |
| `answer.py` | The agent: system prompt, tool definition, tool loop |
| `bot.py` | Telegram bot (long polling) |
| `policies.txt` | Sample clinic policies |

## Setup

1. **Install**

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Database.** In the Supabase SQL Editor, run `setup.sql`. It expects an existing `businesses` table.

3. **Environment.** Copy `.env.example` to `.env` and fill it in:

   | Variable | Where to get it |
   |---|---|
   | `OPENAI_API_KEY` | platform.openai.com → API keys |
   | `SUPABASE_URL` | Project Settings → Data API → Project URL (no `/rest/v1/`) |
   | `SUPABASE_KEY` | `service_role` / secret key (backend only) |
   | `TELEGRAM_BOT_TOKEN` | @BotFather → `/newbot` |
   | `ADMIN_TELEGRAM_ID` | Start the bot and send `/myid` |
   | `BUSINESS_ID` | The clinic's row in `businesses` |

4. **Run**

   ```bash
   python ingest.py
   python bot.py
   ```

## Bot commands

| Command | Description |
|---|---|
| `/start` | Welcome message |
| `/reset` | Clear your conversation history |
| `/myid` | Show your Telegram ID |
| `/reload` | Re-ingest `policies.txt` (admin only) |

## Example

| Message | Agent action | Reply |
|---|---|---|
| هاي | no search | أهلاً بيك 😊 تحب تعرف إيه عن العيادة؟ |
| الكشف بكام؟ | `search: سعر الكشف` | الكشف 300 جنيه. |
| طب والمتابعة؟ | `search: سعر المتابعة` | المتابعة بـ 200 جنيه. |
| ينفع ادفع فودافون كاش وأجي يوم الجمعة؟ | 3 searches | Payment: yes. Friday: closed. |
| مين كسب كاس العالم؟ | no search | Declines (clinic questions only) |

The console logs every search with its similarity scores, which makes tuning straightforward.

## Tuning (`config.py`)

- `MIN_SIMILARITY` (0.3): raise it if irrelevant chunks get through, lower it if known answers are missed.
- `MATCH_COUNT` (3): chunks per search.
- `MAX_TOOL_ROUNDS` (3): max searches per message.
- `REASONING_EFFORT` (`low`): speed and cost vs. reasoning depth.

> GPT-5 models only accept `temperature` with reasoning effort `none`, so it isn't sent. Output length uses `max_output_tokens` (Responses API).

## Possible next steps

- More tools (book, cancel, or check appointments)
- Persistent chat history in Supabase
- Multiple clinics routed by `business_id`
- An evaluation set for retrieval and answer quality
