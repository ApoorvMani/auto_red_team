# AutoRedTeam — Refined Build Roadmap

**Pace assumption:** ~24 hours/week, structured as 4–5 sessions of ~5 hours each.
**Style:** Build our own framework from scratch. No LangChain, no LangGraph, no CrewAI. Every line understood.
**Total estimate:** 9 phases, ~19 weeks (≈4.5 months) for the core product. Phase 8 is portfolio polish and can stretch to taste.

This roadmap is grounded in `RESEARCH-REPORT.md` — every phase cites the research idea it's implementing.

---

## How to Read This Doc

Each phase has:
- **Why this phase, why now** — the learning/architectural reason it comes here.
- **Sessions** — concrete ~5-hour units of work with deliverables.
- **Phase exit criteria** — what "done" looks like before moving on.
- **Commit tag** — git tag we'll cut at the end.
- **Estimated time** — calibrated to your 24hrs/week.

Each session includes a **deliberate breakage** step where we break what we built and watch it fail. This is how the lesson lands.

---

## Phase 0 — Foundations & Skeleton

**Why this phase, why now:** Every project lives or dies by its scaffolding. We're going to be running this code for ~5 months. Spending one week getting the skeleton right saves dozens of hours later. Critical: the **MockLLM + call-budget tracker** are foundational, not nice-to-have, given your Colab budget.

**Estimated time:** 1 week (4 sessions, ~20 hours).

### Session 0.1 — Project structure & git
- Decide directory layout (`src/`, `tests/`, `engagements/`, `knowledge_base/`, `data/`, `docs/`).
- Init git repo, write a meaningful first README.md, make .gitignore.
- venv, `pip-tools` for reproducible deps, pyproject.toml stub.
- Commit: `chore: initial skeleton`.

### Session 0.2 — Ollama client + .env config
- Write `src/llm/ollama_client.py` — a thin wrapper over the Ollama HTTP API. Streaming support. Retries with exponential backoff. Timeout handling.
- `.env` for OLLAMA_URL, OLLAMA_MODEL.
- Test it talks to your Colab tunnel.
- **Deliberate breakage:** unplug the tunnel mid-call, observe the retry behaviour.

### Session 0.3 — MockLLM + call-budget tracker
This is the unsung hero of the entire project. Borrowed from CAI's cost-cap idea, adapted for your situation.

- `src/llm/mock_llm.py` — same interface as the Ollama client, returns canned responses keyed by prompt hash. Lets you run the entire agent loop offline for debugging.
- `src/llm/budget_tracker.py` — wraps any LLM client, counts calls + tokens, persists to SQLite, warns at 75% of daily budget, raises at 100%.
- Make the LLM client a thin abstraction: `get_llm(mode='real'|'mock')`.

### Session 0.4 — SQLite skeleton + engagement folders
- `src/storage/db.py` — SQLite schema for sessions, llm_calls, tool_calls, findings, approvals. Use SQLAlchemy core (not ORM — overkill).
- `src/storage/engagement.py` — engagement folder pattern (Nebula-inspired): `engagements/<target-name>/{logs,scans,evidence,reports}/`.
- Write a tiny demo script that creates an engagement, makes one LLM call (real or mock), logs it.
- Commit + tag: `phase-0-complete`.

**Phase 0 exit criteria:**
- You can spin up the project from a fresh venv in under 5 min.
- You can call the Ollama-via-Colab endpoint and get a response back.
- You can run the same script with `LLM_MODE=mock` and it works without burning Colab time.
- A test engagement creates the right folder structure and a valid SQLite row.

---

## Phase 1 — Single ReAct Agent (from scratch)

**Why this phase, why now:** The ReAct loop is the foundation. Everything else is variations on it. Build it once, deeply, in pure Python, and you understand 90% of every agent framework on the market. This is the phase where most "AI agent" tutorials hand-wave with LangChain — we're not doing that.

**Estimated time:** 2 weeks (6 sessions, ~30 hours).

**Pre-reading (~1 hour):** Simon Willison's TIL post on ReAct. Skim `mattambrogi/agent-implementation`.

### Session 1.1 — The conversation history (manually)
- Write `src/agent/history.py`. A `ConversationHistory` class. List of typed messages (system/user/assistant/tool_call/tool_result).
- Token counting via tiktoken (approximate but good enough).
- A `to_prompt()` method that renders history as the prompt format your model expects.
- **Deliberate breakage:** stuff history with junk until the model forgets your name. Feel the pain experientially (you've already done this once with the old project — this is the rebuild with proper structure).

### Session 1.2 — The system prompt as a discipline
- Write `src/agent/prompts/` directory. One file per prompt template.
- The "agent_react.txt" prompt: defines the ReAct format the model must produce (Thought / Action / Observation / Answer).
- Include the legal/academic framing language from your old project.
- Include strict output-format examples (because 4B models are bad at format adherence without examples).

### Session 1.3 — The ReAct loop, minimal
- Write `src/agent/react_loop.py`.
- Pseudocode:
  ```
  while not done and step < max_steps:
      response = llm.call(history + react_prompt)
      parsed = parse_react_output(response)
      if parsed.is_final_answer: break
      observation = "tool not implemented yet"  # placeholder
      history.append_tool_result(observation)
  ```
- Even though we have no real tools yet, the loop should run. Test it with a question that *would* need a tool ("what files are in /tmp?") and watch it loop until max_steps.

### Session 1.4 — A first fake tool
- Add a `time_now` tool — returns current datetime.
- Add a tool registry pattern: dict of `name → callable + JSON schema`.
- Wire it into the ReAct loop. The agent now actually completes a task.
- **Deliberate breakage:** ask it for a tool that doesn't exist. Watch it hallucinate the tool name. This motivates Session 1.5.

### Session 1.5 — Robust tool-call parsing
- Tighten the parser. Handle:
  - Malformed JSON (regex-extract, retry)
  - Hallucinated tool names (whitelist + fuzzy match + corrective re-prompt)
  - Loop detection (same tool + same args twice in a row = abort step)
- Each defensive measure should be triggered by an actual failure you observed.

### Session 1.6 — Full tracing to SQLite + offline test suite
- Every LLM call, every tool call, every parse outcome → SQLite (we built the schema in 0.4).
- Build a small test suite using MockLLM that exercises the full loop deterministically.
- Commit + tag: `phase-1-complete`.

**Phase 1 exit criteria:**
- You can describe the ReAct loop on a whiteboard in 30 seconds.
- You can list three failure modes you've personally hit and shown how each is handled.
- The agent completes a multi-step fake task end-to-end without exceeding 10 turns.
- The full test suite runs against MockLLM in <5 seconds and burns zero Colab time.

---

## Phase 2 — First Real Tools (Kali subprocess wrappers)

**Why this phase, why now:** Now we put a knife in the agent's hand. Critical lesson: subprocess calls to security tools are *the* most dangerous primitive in the entire project. We build them carefully. This is also where CEH Modules 2, 3, 4 land naturally — we're teaching the agent to use nmap, so we have to learn it ourselves first.

**Estimated time:** 2 weeks (6 sessions, ~30 hours).

### Session 2.1 — The safe subprocess primitive
- Write `src/tools/_subprocess.py` — *the* low-level wrapper. Required features:
  - Argument list only (never shell=True).
  - Hard timeout (default 60s).
  - Captured stdout + stderr + return code.
  - Working directory pinned to the engagement folder.
  - Optional resource limits (memory cap via setrlimit).
- Write tests with deliberately-malicious inputs (`; rm -rf /`, backtick injection, etc.) — verify they're inert.

### Session 2.2 — First tool: `whois_lookup`
- The "hello world" of recon tools. Pure read-only, public data.
- Wraps `whois target.com`, parses the output into structured fields (registrar, creation_date, name_servers, etc.).
- Wire into the agent. Now it can answer "who owns example.com?"

### Session 2.3 — `nmap_scan` (the big one)
- This deserves its own session because nmap output parsing is fiddly.
- Use `nmap -oX -` (XML output) and parse with `xml.etree`.
- Tool exposes a constrained interface: `nmap_scan(target: str, ports: str, scan_type: Literal['syn','version','script'])`. The LLM doesn't get to pass arbitrary nmap flags — this is the safety boundary.
- Output: structured `[{port, protocol, state, service, version}, ...]`.
- This session = also CEH Module 3 deep-dive. Run nmap manually against your DVWA box first, then automate.

### Session 2.4 — `subfinder` + `httpx` (passive recon chain)
- Subfinder for subdomain enum.
- Httpx to probe which subdomains are live.
- Establishes the pattern: small focused tools that the agent can chain.

### Session 2.5 — The tool registry, formalised
- Refactor: every tool is a class implementing a `Tool` interface with: `name`, `description`, `input_schema`, `intent_class` (for Phase 6 safety), `execute()`.
- Tool registry auto-discovers tool modules.
- The agent's system prompt now dynamically lists available tools from the registry.

### Session 2.6 — Real end-to-end against DVWA
- Set up DVWA in a Docker container on your Windows host.
- Point the agent at it: "scan this target and tell me what's interesting."
- Watch it run nmap → see services → suggest next steps.
- **Deliberate breakage:** the agent will probably try to do something stupid like scan a service it doesn't have a tool for. Note what fails. Don't fix it yet — Phase 6 will.
- Commit + tag: `phase-2-complete`.

**Phase 2 exit criteria:**
- You can `agent.run("scan localhost and report open services")` and get a real, accurate, structured result.
- The subprocess wrapper has rejected at least one injection attempt in tests.
- You've personally run all four tools (whois, nmap, subfinder, httpx) by hand and understand their output.

---

## Phase 3 — RAG (the dense AI/ML phase)

**Why this phase, why now:** Now the agent feels its own ignorance. It knows tools but doesn't know *what to do* in many situations. RAG is the answer: give it reference knowledge from HackTricks, CVE descriptions, OWASP. We build the RAG pipeline from scratch first (toy vector store, ~50 lines, the "aha moment") then swap to ChromaDB. This is also the densest learning phase — embeddings, cosine sim, chunking strategies all land here.

**Estimated time:** 3 weeks (8 sessions, ~40 hours).

**Pre-reading (~2 hours):** Snyk's "What is RAG and how to secure it" article. Skim `lyonzin/knowledge-rag` for a clean reference impl.

### Session 3.1 — What is an embedding, really
- Use `sentence-transformers` with `all-MiniLM-L6-v2` (~80MB, runs on CPU).
- Embed five sentences, print their vectors, compute pairwise cosine similarity.
- Watch "the cat sat on the mat" be closer to "a feline rested on the rug" than to "the stock market fell." Internalise.
- No agent integration yet — this is pure feel.

### Session 3.2 — Toy vector store from scratch
- `src/rag/toy_store.py`. ~60 lines. List of `(vector, text, metadata)` tuples + a `search(query, k)` that does cosine sim against everything.
- Slow but transparent. You should be able to print the entire store and trace exactly why a search returned what it did.
- This is the "aha" implementation. **Don't skip it.**

### Session 3.3 — Chunking strategies, head-on
- Take a HackTricks markdown page. Try three chunking strategies on it:
  1. Fixed 500-char chunks. Show how it cuts mid-sentence.
  2. Sliding window with 100-char overlap. Show how it preserves context.
  3. Structure-aware (split on `##` headers). Show how it preserves semantic units.
- Decide on structure-aware as the default for markdown sources.
- Decide on a different strategy (per-CVE) for NVD JSON.

### Session 3.4 — Swap toy store for ChromaDB
- `src/rag/store.py` — same interface as the toy store, ChromaDB underneath.
- Now you have a real vector DB but you understand exactly what it's doing.
- Re-run the same searches from 3.2 and compare results — ChromaDB should be faster and indistinguishable in quality.

### Session 3.5 — KB ingestion: HackTricks + GTFOBins
- Write `src/rag/ingest.py` — markdown crawler, chunker, embedder, persister.
- Ingest HackTricks (clone the repo, walk markdown files).
- Ingest GTFOBins.
- ~thousands of chunks. Verify with searches like "linux suid binary exploitation" → returns relevant HackTricks pages.

### Session 3.6 — KB ingestion: NVD CVEs
- Different data shape (JSON, structured). Per-CVE chunking.
- Ingest a year of CVE data. Verify with searches like "Apache Struts RCE 2023" → returns matching CVEs.

### Session 3.7 — Wire RAG into the agent
- Add a `rag_search` tool. The agent can now look up context before deciding what to do.
- Update the system prompt to explicitly mention this tool is available for "looking up CVE info, attack techniques, payloads."
- **Deliberate breakage:** ask the agent something it should RAG for ("how do I exploit CVE-2024-1234?") and check it actually uses the tool. If it doesn't, this is a prompt-engineering problem, not a RAG problem.

### Session 3.8 — Retrieval quality + reranking
- Add a simple reranker: retrieve top 20, score each by a more expensive method (cross-encoder or LLM-as-judge), keep top 5.
- Measure: pick 10 sample queries, judge retrieved chunks for relevance manually, compute precision@5 before and after reranking.
- This is your first taste of evals, which is the right way to think about ML systems.
- Commit + tag: `phase-3-complete`.

**Phase 3 exit criteria:**
- You can explain in writing: what an embedding is, what cosine sim does, why chunking matters, when RAG fails.
- The agent successfully uses `rag_search` on at least 3 different query types.
- You have an evals notebook with measured P@5 numbers.

---

## Phase 4 — CLI + Pentesting Task Tree (PTT) + Persistence

**Why this phase, why now:** The agent is functional but stateless across sessions. We need (a) a real interface for humans to drive it, (b) a persistent state for long engagements. The PTT (PentestGPT's idea) is the structural answer to "how does the agent stay coherent across hours of work."

**Estimated time:** 2 weeks (6 sessions, ~30 hours).

### Session 4.1 — Typer CLI skeleton
- `src/cli/main.py` with Typer.
- Commands: `engagement new <target>`, `engagement list`, `engagement load <name>`, `agent run "<task>"`, `agent interactive`.
- All commands route to the engagement folder + SQLite session machinery from Phase 0.

### Session 4.2 — The PTT data model
- `src/agent/ptt.py` — a tree data structure. Nodes have: id, title, status (pending/in_progress/done/blocked/skipped), parent_id, evidence_refs.
- Persistence to SQLite (one row per node).
- Render method: nice indented text representation (this is what goes into the LLM prompt).

### Session 4.3 — PTT mutation tools
- Add agent tools: `ptt_view`, `ptt_add_node`, `ptt_update_status`, `ptt_attach_evidence`.
- The agent now explicitly maintains its own task tree as it works.
- This is direct from PentestGPT's paper, adapted for our schema.

### Session 4.4 — Findings as first-class data
- `src/findings/` module. A `Finding` is: title, severity, description, target, evidence (list of refs), poc (text/script), status (suspected/confirmed/false_positive).
- Tools: `finding_create`, `finding_update`, `finding_attach_poc`.
- Findings persist to SQLite, link back to the action(s) that produced them.

### Session 4.5 — Interactive mode
- `agent interactive` — REPL where you can chat with the agent, ask it to take steps, ask it to show the PTT, ask it to summarise findings.
- Mode commands borrowed from PentestAgent: `/ptt`, `/findings`, `/last`, `/clear`, `/quit`.

### Session 4.6 — Replay & resume
- An engagement can be resumed: load the PTT, load the findings, load the conversation history, continue.
- A trace can be replayed deterministically using MockLLM with recorded responses (great for debugging).
- Commit + tag: `phase-4-complete`.

**Phase 4 exit criteria:**
- You can run `autoredteam engagement new dvwa-test`, `autoredteam agent interactive`, do some work, kill the process, restart it, and pick up exactly where you left off.
- The PTT shows a coherent, growing structure over a multi-step engagement.
- You have at least one engagement with multiple findings, each with a PoC.

---

## Phase 5 — Hierarchical Agents (Orchestrator + Workers)

**Why this phase, why now:** Up to here, one agent does everything. Now we split it into specialists. This is where the project actually starts to feel like a real red-team system. We're implementing PentestGPT's role separation but adapted for a single 4B model: not three concurrent LLM sessions, but one model with strict prompt-switching and context isolation per worker.

**Estimated time:** 3 weeks (8 sessions, ~40 hours).

### Session 5.1 — Architecture decision session
- Whiteboard time. Sketch:
  - Orchestrator: owns PTT, decides which worker to call next, never runs tools directly.
  - Workers: ReconWorker, ScanWorker, WebExploitWorker, ReportWorker. Each has its own focused prompt + tool whitelist.
  - "Agents as tools" pattern: orchestrator sees workers as callable tools.
- Document the design in `docs/architecture.md`.
- No code yet. This session is design, not build.

### Session 5.2 — Worker base class
- `src/agents/worker.py`. Abstract: name, prompt_template, allowed_tools, success_criteria.
- Each worker is its own ReAct loop with a constrained tool set.
- Testable in isolation with MockLLM.

### Session 5.3 — ReconWorker
- Tools: whois, subfinder, httpx, dns lookups.
- Prompt: focused on enumeration, not exploitation.
- Tested against DVWA + a public scope-allowed target (e.g. one of your own VPS instances).

### Session 5.4 — ScanWorker
- Tools: nmap, nuclei (read-only templates only at this stage).
- Prompt: focused on identifying services, versions, known vulns.

### Session 5.5 — WebExploitWorker (read-only first)
- Tools: ffuf for content discovery, curl for manual probing, sqlmap with `--dry-run` initially.
- Prompt: strictly hypothesis-generation, not exploitation. Output is "interesting endpoints + suspected vulns."
- Real exploitation comes after Phase 6 safety layer is in place.

### Session 5.6 — Orchestrator
- Implements the high-level loop: read PTT → decide which phase needs work → dispatch the appropriate worker → integrate results → update PTT → repeat.
- This is the "Reasoning Module" of PentestGPT, in our shape.
- Critical: the orchestrator never runs tools directly. It dispatches.

### Session 5.7 — Inter-agent communication & summarisation
- Workers return structured results, not raw conversation history.
- Each worker summarises its work into ~500 tokens before returning to the orchestrator (context budget protection).
- The orchestrator's prompt template includes the PTT + the latest worker results + nothing else (no full conversation history).

### Session 5.8 — End-to-end test
- Point the full system at DVWA: `autoredteam agent run "Pentest target dvwa.local"`.
- Watch the orchestrator dispatch ReconWorker → ScanWorker → WebExploitWorker.
- The PTT grows. Findings accumulate. Each finding has a clean trail.
- **Deliberate breakage:** introduce a worker that loops forever. Verify the orchestrator's circuit breaker stops it.
- Commit + tag: `phase-5-complete`.

**Phase 5 exit criteria:**
- A single command runs an end-to-end pentest with multiple specialised agents, against a deliberately vulnerable target.
- You can read the PTT after the run and tell the story of the engagement from it alone.
- All workers are independently testable with MockLLM.

---

## Phase 6 — Safety Layer + HITL + Audit

**Why this phase, why now:** Up to now, "exploitation" has meant "read-only probing." Now we want to actually exploit things — but only with a human's explicit permission, only within scope, and with a complete audit trail. This is the phase that makes the project portfolio-worthy. It's also genuinely hard and worth doing right.

This phase comes BEFORE we run against any real bug bounty target. No exceptions.

**Estimated time:** 2 weeks (6 sessions, ~30 hours).

### Session 6.1 — Intent classification on tools
- Every existing tool gets an `intent_class`: READ_PASSIVE, SCAN_PASSIVE, SCAN_ACTIVE, RUN_EXPLOIT, WRITE_FILE, EGRESS_CALL.
- Default policy: READ_PASSIVE auto-approves. Everything else requires explicit approval.
- Document the classification in `docs/safety-model.md`.

### Session 6.2 — Scope enforcement
- `src/safety/scope.py` — every engagement has a scope file: `{in_scope: [domains/IPs/CIDRs], out_of_scope: [exclusions], rate_limits: {per_target_rps: 5}}`.
- Every tool call gets validated: target must match in_scope AND not match out_of_scope.
- Out-of-scope calls hard-fail with a logged refusal.
- Test: try to make the agent scan google.com when scope is `dvwa.local`. Verify it's blocked.

### Session 6.3 — The approval primitive
- `src/safety/approval.py`. A `request_approval(intent, tool, args, justification, scope, rate, stop_condition)` function.
- In CLI mode, this prints a structured prompt and waits for `y/n/explain`.
- Approvals are logged with: who (you, by username from env), when, what (full structured record).
- `n` = abort the action. `explain` = the agent must justify further.

### Session 6.4 — Audit log integrity
- Every approval, every tool call, every finding gets a hash-chained log entry (hash of previous entry + this entry).
- This makes the audit log tamper-evident — you can verify the chain end-to-end.
- Borrowed from Penligent's published design language.

### Session 6.5 — Real exploitation, gated
- Now we add the dangerous-but-useful tools: `sqlmap_run`, `nuclei_active`, etc.
- Each is wired through the approval gate.
- Test the full loop on DVWA: agent finds suspected SQLi, requests approval, you approve, sqlmap runs, finding is upgraded from "suspected" to "confirmed" with PoC.

### Session 6.6 — Round limits, kill switches, panic stop
- Per-engagement: max LLM calls, max tool calls, max wall-clock time. Hard-stop on any.
- Global panic key: Ctrl+C in interactive mode aborts the current step cleanly (not mid-tool-execution but at the next decision point).
- Resource caps documented and tested.
- Commit + tag: `phase-6-complete`.

**Phase 6 exit criteria:**
- You can demo the full safety story to a non-technical observer in 5 minutes: scope, intents, approval, audit, hash chain.
- An attempt to act out of scope is blocked with a logged refusal.
- An attempt to run an exploitative tool prompts for approval.
- Every action in your last engagement can be traced from finding back to approval back to the user input that initiated it.

---

## Phase 7 — End-to-end on Authorised Target + Reporting

**Why this phase, why now:** All the parts work in isolation. Now we run the system on a real (authorised) target and produce a real report. This is the moment where the system stops being a learning project and becomes a real tool. We also build the reporting module that makes the output presentable.

**Estimated time:** 2 weeks (6 sessions, ~30 hours).

### Session 7.1 — Pick targets, set up legally
- Authorised targets in priority order: HackTheBox (signed up account, retired boxes are fine), TryHackMe, OWASP Juice Shop (self-hosted), then a HackerOne public bug bounty program with a clearly-defined scope.
- For HackerOne: read the program's scope page carefully, make a scope file, document the legal basis.
- This session is mostly admin + a dry run on Juice Shop.

### Session 7.2 — Run against retired HTB box
- Pick an "easy" retired box.
- Run the system. Watch it work.
- Take notes on every failure mode you see. (You will see many.)

### Session 7.3 — Iteration on failure modes
- For each failure observed in 7.2: is it a prompt issue, a tool issue, an architecture issue, a model-capability issue?
- Fix the prompt and tool issues. Document the architecture and model issues for later.
- Re-run, observe improvements.

### Session 7.4 — Reporting module: ReportWorker
- New worker, runs at the end of an engagement.
- Tools: read PTT, read findings, generate markdown.
- Output: `engagements/<name>/reports/report.md` with: executive summary, scope, methodology, findings (per finding: severity, description, evidence, PoC, remediation), appendix with raw tool logs.
- Severity scoring: simple CVSS-inspired scale, agent justifies its score.

### Session 7.5 — Templated outputs
- Use Jinja2 templates for the report.
- Two templates: technical (everything) and executive (just findings + impact).
- Optional: Pandoc-based PDF export.

### Session 7.6 — End-to-end with a HackerOne public scope
- Pick a program. Run. Generate report. Compare your output against publicly disclosed write-ups for the same program.
- This is your "would I actually submit this?" check.
- Commit + tag: `phase-7-complete`. **This is the MVP.**

**Phase 7 exit criteria:**
- You have completed at least three full engagements end-to-end, with reports.
- You have a personal "things AutoRedTeam currently can't handle" list — this is your Phase 8+ backlog.
- The MVP works.

---

## Phase 8 — TUI + Polish + Portfolio

**Why this phase, why now:** The MVP is built. Now we make it presentable and learnable. The TUI gives the system a "real product" feel without the time-sink of a full GUI. Portfolio polish is the difference between "I built a thing" and "this thing got me a job."

**Estimated time:** 2 weeks for the basics, can stretch indefinitely. (6 sessions for the core work.)

### Session 8.1 — Textual TUI scaffold
- `src/tui/app.py` using Textual.
- Layout: PTT panel (left), conversation panel (centre), findings panel (right), command bar (bottom).
- Live-updates as the agent works.

### Session 8.2 — Approval gates in the TUI
- Modal popups for approvals — much nicer UX than CLI prompts.
- Quick-approve, deny, edit-and-approve.

### Session 8.3 — Run history & engagement browser
- TUI screen for browsing past engagements.
- Click into an engagement → see PTT, findings, conversation, audit log.

### Session 8.4 — README + diagrams
- Big, clear README.md with: what it is, what makes it different, install, quickstart, architecture diagram (Mermaid is fine).
- Architecture doc explaining the orchestrator-worker pattern, the PTT, the safety model.
- Demo GIF/asciinema recording.

### Session 8.5 — Docker packaging (optional)
- A `Dockerfile` + `docker-compose.yml` that brings up the system + ChromaDB.
- Makes it trivially runnable for anyone reviewing the project.

### Session 8.6 — Public release
- Move repo to public visibility.
- Polish commit history (interactive rebase the messiest bits).
- Tag a `v1.0.0` release.
- Write a Medium / personal blog post: "What I learned building an agentic AI red-team system from scratch." This is the portfolio piece.
- Commit + tag: `v1.0.0`.

**Phase 8 exit criteria:**
- You'd hand the GitHub URL to a recruiter without flinching.
- A new user can clone the repo, follow the README, and have a working system in <30 minutes.
- You have a written reflection (blog post or design doc) explaining the architectural choices.

---

## Optional Phase 9 — The "Down to the Metal" Dessert

(Carried forward from your original roadmap, unchanged in spirit.)

If after 5+ months of building you still want the ML internals: tokenizers from scratch, transformer from scratch (Karpathy nanoGPT-style), tiny model trained on pentest text, optional fine-tune of Qwen 0.5B on your own engagement data.

This is genuinely optional and skippable. Most engineers who use LLMs never go here. Going here is a flex, not a requirement.

**Estimated time:** 4–8 weeks if pursued.

---

## Summary Timeline

| Phase | Theme | Sessions | Weeks |
|---|---|---|---|
| 0 | Foundations & skeleton | 4 | 1 |
| 1 | Single ReAct agent | 6 | 2 |
| 2 | Real Kali tool wrappers | 6 | 2 |
| 3 | RAG (toy → Chroma → KB) | 8 | 3 |
| 4 | CLI + PTT + persistence | 6 | 2 |
| 5 | Hierarchical agents | 8 | 3 |
| 6 | Safety + HITL + audit | 6 | 2 |
| 7 | E2E + reporting (MVP) | 6 | 2 |
| 8 | TUI + polish + portfolio | 6 | 2 |
| **Total to v1.0.0** | | **56** | **~19 weeks** |
| 9 (optional) | ML internals | — | +4–8 |

At 24 hours/week and ~5-hour sessions: ~5 months to MVP, ~5.5 months to v1.0.0 with polish.

## CEH Module Coverage

| CEH Module | Where it lands |
|---|---|
| 1. Intro to Ethical Hacking | Phase 0–1 (terminology, methodology) |
| 2. Footprinting & Recon | Phase 2.4 (subfinder), Phase 5.3 (ReconWorker) |
| 3. Scanning Networks | Phase 2.3 (nmap deep dive), Phase 5.4 (ScanWorker) |
| 4. Enumeration | Phase 5.4 (ScanWorker) |
| 5. Vulnerability Analysis | Phase 3.6 (CVE RAG), Phase 5.4 (ScanWorker) |
| 6–7. System Hacking, Malware | Side reading during Phase 5–6 |
| 8. Sniffing | Side reading |
| 9. Social Engineering | Out of scope (too human-centric) |
| 10. DoS | Explicitly out of scope (project is non-destructive) |
| 11. Session Hijacking | Phase 5.5 (WebExploitWorker) |
| 12. Evading IDS | Phase 6 (rate limiting, scope) — touches it lightly |
| 13–14. Web Servers / Apps | Phase 5.5 (WebExploitWorker), Phase 7 (real targets) |
| 15. SQL Injection | Phase 6.5 (sqlmap behind approval gate) |
| 16–17. Wireless / Mobile | Side reading |
| 18–20. IoT / Cloud / Crypto | Beyond MVP scope |

## Guiding Principles (carried from your original roadmap, refined)

1. **Always have something that runs.** Every phase ends with a working artifact, even if ugly.
2. **Understand every meaningful chunk.** Medium-grain explanations, not character-by-character.
3. **Break things on purpose.** Each session has a deliberate-breakage step.
4. **CEH theory lands when needed.** No pre-study; theory + practice reinforce.
5. **Build our own framework.** No LangChain/LangGraph/CrewAI for the agent layer. Reading their code for ideas is fine; depending on them is not.
6. **Safety is not a phase, it's a discipline.** Phase 6 makes it explicit but the seeds (scope file, intent classes, MockLLM) are planted from Phase 0.
7. **Offline-first.** MockLLM and call-budget tracker are foundational, not optional. Your Colab budget demands it.
8. **Evidence is product.** Every finding has a chain: input → reasoning → tool call → output → approval → PoC. This is what makes the system real.

## What "Done with a Phase" Looks Like

Each phase ends with:
1. You explain the phase back in your own words (verbal whiteboard).
2. You modify a piece of code from that phase without help.
3. We deliberately break something and you fix it.
4. We commit clean code and cut a git tag (`phase-N-complete`).
5. We update this roadmap with notes/lessons learned in a `LESSONS.md` file.

## Next Action

**Phase 0, Session 0.1 — Project structure & git.**

Topics to confirm before we start:
1. Repo location (local-only, GitHub private, GitHub public from start?).
2. Final project name (AutoRedTeam, or a codename you prefer?).
3. License (MIT recommended for portfolio visibility).

When you're ready, just say "let's start Phase 0, Session 0.1" and we go.
