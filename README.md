# mcp-research-agent

A zero-cost autonomous research agent: **local MCP tools** (PyreCrawl) + **free cloud LLM** (Groq / Gemini). No paid API keys for web search, scraping, or the brain.

The agent searches the web, scrapes pages to LLM-ready markdown, and chains tool calls in a loop until it has enough evidence — then answers with citations.

---

## How it works

```
User task
   │
   ▼
LLM (Groq openai/gpt-oss-120b, free tier)
   │  emits tool_calls
   ▼
PyreCrawl MCP server (search, scrape, deep_research)
   │  returns evidence
   ▼
LLM sees results → decides next step → ...
   │
   ▼
Final answer (grounded, with URLs)
```

- **Brain** — free-tier cloud LLM with native tool calling
- **Hands** — PyreCrawl MCP server: DuckDuckGo search, page scraping, deep research (no API keys)
- **Glue** — Python + `mcp` SDK + `openai` SDK

---

## Stack

| Component | Choice | Cost |
|---|---|---|
| LLM | Groq `openai/gpt-oss-120b` (or Gemini free tier) | Free tier |
| Web tools | PyreCrawl MCP server | Free, no keys |
| Protocol | MCP (Model Context Protocol) | — |
| Language | Python 3.13 | — |

---

## Setup

### 1. Install Python dependencies

```bash
pip install mcp openai
```

### 2. Install PyreCrawl and its browser engines

```bash
uv tool install pyrecrawl
pyrecrawl setup
```

If `pyrecrawl` isn't found after install, add `~/.local/bin` to your PATH (or run `uv tool update-shell` and reopen your terminal).

### 3. Get a free LLM key

- **Groq** — https://console.groq.com/keys (no credit card)
- **Gemini** — https://aistudio.google.com/apikey (no credit card, larger free quota)

### 4. Set the key

PowerShell:
```powershell
$env:GROQ_API_KEY = "gsk_your_key_here"
```

CMD:
```cmd
set GROQ_API_KEY=gsk_your_key_here
```

### 5. Run

```bash
python agent.py
```

---

## Usage

Edit the `task` string at the bottom of `agent.py`:

```python
if __name__ == "__main__":
    task = "What is the current version of the 'mcp' Python package on PyPI, and when was it last released? Cite the URL."
    asyncio.run(run_agent(task))
```

Then run `python agent.py`. The agent will print each turn, each tool call, and the final answer.

---

## What's verified working

-  Tool calling with native `tool_calls` (no plain-text fallback)
-  2-step chain: `search` → `scrape` → grounded answer with source URL
-  Grounded answers: version number, release date, and `pypi.org` citation from real page content
-  MCP stdio connection to PyreCrawl (13 tools exposed; 3 filtered for the model)

## Known limitations

- **Daily token quota** — Groq free tier caps at ~100 requests/day and ~200K tokens/day for `openai/gpt-oss-120b`. Multi-step tasks can exhaust this quickly.
- **Small-model quirks** — tool schemas can be confused (e.g. passing `scrape_top` to `search`). Arg cleaning helps but doesn't fully eliminate this.
- **Over-researching** — the model sometimes keeps calling tools when it already has enough evidence; `max_turns` caps this.
- **No persistence** — each run is stateless. No memory across tasks, no run log yet.

## Roadmap

- [ ] Multi-step comparison tasks (3+ chained calls)
- [ ] CLI wrapper: `python agent.py "any task"`
- [ ] Run logging to JSONL (task, tool calls, answer, elapsed)
- [ ] JSON-aware result trimming (cut token usage on JSON endpoints)
- [ ] Gemini free-tier fallback when Groq quota is exhausted

---

## Security notes

- Never commit API keys. The code reads `os.environ["GROQ_API_KEY"]`; keep keys out of the repo.
- Add a `.gitignore` covering `.env`, `*.key`, `__pycache__/`, `.venv/`.
- If a key is ever exposed, rotate it in the provider console immediately.

---

