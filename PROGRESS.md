# auto_red_team — Progress Log

## What this is
A local, offline, free agentic AI assistant for web CTFs (then bug bounty).
Small local LLM + tools + (later) RAG + a learning brain. Every line understood.
Web-first. Build-from-scratch ethos: no LangChain/LangGraph/CrewAI.

## Current state (Milestone 1 complete)
- **Model:** qwen3-nothink (custom no-think build of qwen3:4b, keeps tool calling)
  - Built via project-root `Modelfile`. Fallback: qwen3:4b.
  - phi4-mini rejected — broken tool-call parsing in Ollama.
- **Runtime:** Ollama native on Windows. think disabled, num_ctx 8192, temp 0.3.
- **Package layout:**
  - `redteam/config.py` — settings
  - `redteam/llm.py` — only code that talks to Ollama
  - `redteam/tools.py` — tools + registry
  - `redteam/loop.py` — the ReAct loop (native tool calling, + _strip_think guard)
  - `main.py` — entry point
- **Tools:** http_request, transform (b64/url/hex/jwt), search_response, get_current_time
- **Docker:** Docker sandbox boundary complete — argv-only, positional injection guard, timeout + force-remove cleanup all verified.
- **Tools:** httpx_probe output is a condensed dict — readable enough for the model. Terminal display wraps awkwardly but that's cosmetic. Revisit output formatting (for human-facing CLI) after loop integration shows what the model actually needs.

## Milestone 2 complete — Docker sandbox + first scanner.

redteam/sandbox.py: the security boundary. argv-only (no shell=True), untrusted args land strictly after image name (can't inject docker flags), --rm --read-only --cap-drop ALL --no-new-privileges, memory/cpu caps, hard timeout with force-remove cleanup of orphaned container, UTF-8 decode with errors=replace. Injection inertness + timeout cleanup verified against alpine.
httpx_probe tool: constrained argv (LLM controls only the url, all flags fixed), -json output condensed from ~25 fields to a ≤13-key whitelist. Wired into the ReAct loop via the existing TOOLS registry — no schema code needed, Ollama derives it from signature+docstring.
Five-tool selection verified: qwen3-nothink correctly disambiguates httpx_probe (fingerprint) vs http_request (raw, no-redirect) vs search_response (grep). The 301/Location-without-follow case routed correctly — model understood the boundary, not just keywords.
Lesson: cross-referencing docstrings ("use X for this, Y for that") is what makes overlapping tools select cleanly on a 4B model. Reuse for ffuf/nuclei.

## Key lessons
- Small-model tool calling depends on the RUNTIME parsing the model's format,
  not on our code. phi4/gemma leaked tool calls into text; qwen3 parses clean.
- qwen3 thinks by default; the closing </think> leaks into content. Fixed by
  editing the chat template to pre-fill an empty <think></think> block.
- Low-context discipline: never feed raw tool output to a 4B model. Condense
  everything (headers only, capped body, grep-not-dump).

## Next up
- Verify transform + search_response tool selection across the 4-tool set.
- Docker + safe subprocess wrapper + first scanner (httpx → ffuf → nuclei).
- Then: RAG (HackTricks/CVEs), then the learning brain.

## Open questions / watchlist
- Does the 4B model reliably pick the right tool as the toolset grows?
- (add misfires here as you see them)
- add cache or memory like what already searched or probed like grounded truths per search even when testing
