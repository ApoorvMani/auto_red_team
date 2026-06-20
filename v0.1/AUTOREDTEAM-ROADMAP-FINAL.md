# AutoRedTeam — Final Unified Roadmap

> The agent you're actually going to build. From-scratch Python, no heavy frameworks, offline-first, safety-first, designed to earn bounties *and* pass as a portfolio/research artifact.

**Pace assumption:** ~24 hours/week, structured as 4–5 sessions of ~5 hours each.
**Style:** Build our own framework from scratch. No LangChain, no LangGraph, no CrewAI. Every line understood. Read other frameworks for *ideas*, depend on none.
**Total estimate:** 10 phases, ~22 weeks (~5 months) to v1.0.0. Phase 9 is portfolio polish. Phase 10 is the "earning edge" layer that turns the artifact into something that actually makes money.

**Sources this plan distills:**
- Your original AutoRedTeam roadmap (learning pedagogy, from-scratch discipline, MockLLM/budget-tracker foundation, deliberate breakage).
- BugHunter architecture plan (earning-focused layers — patch-diff mining, variant analysis, counterfactual memory, verification, always-on steering, Langfuse, escalation bridge).
- Decepticon (kill-chain agent boundaries, hardened per-tool sandboxing, ConOps plan-first workflow, clean-context-per-objective, Docker-first install).
- PentestGPT (PTT, role separation, three-module reasoning pattern).
- Project Glasswing research signals (verification and vulnerability chaining as the real frontier).

---

## How to Read This Doc

Each phase has:
- **Why this phase, why now** — learning/architectural reason it comes here.
- **Sessions** — concrete ~5-hour units with deliverables.
- **Phase exit criteria** — what "done" looks like.
- **Commit tag** — git tag to cut at the end.
- **Estimated time** — calibrated to your 24hrs/week.

Each session includes a **deliberate breakage** step where we break what we built and watch it fail.

---

## Guiding Principles

1. **Always have something that runs.** Every phase ends with a working artifact.
2. **Understand every meaningful chunk.** Medium-grain explanations, not character-by-character.
3. **Break things on purpose.** Each session has a deliberate-breakage step.
4. **CEH theory lands when needed.** No pre-study; theory + practice reinforce.
5. **Build our own framework.** No LangChain/LangGraph/CrewAI for the agent layer. Read their code for ideas; don't depend on them.
6. **Safety is not a phase, it's a discipline.** Phase 6 makes it explicit; the seeds (scope file, intent classes, MockLLM) are planted from Phase 0.
7. **Offline-first.** MockLLM and call-budget tracker are foundational. Your Colab budget demands it.
8. **Evidence is product.** Every finding has a chain: input → reasoning → tool call → output → approval → PoC → verification.
9. **Steering is continuous, not gated.** You can inject hints/directives/vetoes at any time; the agent consumes them at the next planning cycle.
10. **Verify before you believe.** No finding is "real" until a separate agent independently reproduces it.

---

## Phase 0 — Foundations & Skeleton

**Why this phase, why now:** Every project lives or dies by its scaffolding. We're running this code for ~5 months. One week on scaffolding saves dozens of hours later. **MockLLM + call-budget tracker are foundational**, not nice-to-have, given your Colab budget.

**Estimated time:** 1 week (4 sessions, ~20 hours).

### Session 0.1 — Project structure & git
- Directory layout: `src/`, `tests/`, `engagements/`, `knowledge_base/`, `data/`, `docs/`, `skills/` (Voyager-style skill library, later).
- Init git, meaningful first README.md, .gitignore.
- venv, `uv` for reproducible deps, `pyproject.toml` stub.
- Commit: `chore: initial skeleton`.

### Session 0.2 — LLM abstraction + router skeleton
- `src/llm/base.py` — abstract `LLMClient` interface (generate, stream, count_tokens).
- `src/llm/ollama_client.py` — thin wrapper over Ollama HTTP API. Streaming, retries with exponential backoff, timeouts.
- `src/llm/free_api_client.py` — stub for later (Groq/Cerebras/Gemini/Kimi cascade via OpenAI-compatible endpoints).
- `src/llm/router.py` — **skeleton** router that picks client by task type. Start with "always route to local." Real routing logic lands Phase 5.
- `.env` config: `OLLAMA_URL`, `OLLAMA_MODEL`, free API keys.
- **Deliberate breakage:** unplug the tunnel mid-call, observe retry behaviour.

### Session 0.3 — MockLLM + call-budget tracker
The unsung heroes.

- `src/llm/mock_llm.py` — same interface, returns canned responses keyed by prompt hash. Runs the entire agent loop offline for debugging.
- `src/llm/budget_tracker.py` — wraps any client, counts calls + tokens, persists to SQLite, warns at 75% of daily budget, raises at 100%.
- `get_llm(mode='real'|'mock')` selector.
- Test: run a loop 1000 times against MockLLM, verify zero Colab tokens consumed.

### Session 0.4 — SQLite skeleton + engagement folders + Langfuse hook
- `src/storage/db.py` — SQLite schema for sessions, llm_calls, tool_calls, findings, approvals, **reflections, skills, steering_messages**. SQLAlchemy core (not ORM).
- `src/storage/engagement.py` — engagement folder pattern: `engagements/<target-name>/{logs,scans,evidence,reports,reflections}/`.
- `src/observability/langfuse_hook.py` — optional `@observe()` decorator; no-op if Langfuse unreachable. Later you self-host Langfuse (Phase 9); now you just add the decorators so you don't retrofit.
- Tiny demo: create engagement, make one LLM call (real or mock), log it.
- Commit + tag: `phase-0-complete`.

**Phase 0 exit criteria:**
- Fresh-venv setup under 5 minutes.
- Real Ollama call works (via Colab tunnel or local).
- `LLM_MODE=mock` runs same script without Colab tokens.
- Test engagement creates correct folder structure and SQLite rows.
- Every LLM call tagged for future Langfuse aggregation.

---

## Phase 1 — Single ReAct Agent (from scratch)

**Why this phase, why now:** The ReAct loop is the foundation. Everything else is variations on it. Build it once, deeply, in pure Python.

**Estimated time:** 2 weeks (6 sessions, ~30 hours).

**Pre-reading (~1 hour):** Simon Willison's TIL on ReAct. Skim `mattambrogi/agent-implementation`.

### Session 1.1 — Conversation history, manually
- `src/agent/history.py`. `ConversationHistory` class, typed messages (system/user/assistant/tool_call/tool_result).
- Token counting via tiktoken.
- `to_prompt()` renders history in your model's prompt format.
- **Deliberate breakage:** stuff history until the model forgets your name.

### Session 1.2 — System prompt as discipline
- `src/agent/prompts/` dir, one file per template.
- `agent_react.txt`: defines ReAct format (Thought/Action/Observation/Answer).
- Legal/academic framing language.
- Strict output-format examples (4B models need these).

### Session 1.3 — Minimal ReAct loop
- `src/agent/react_loop.py`.
- Pseudocode:
  ```
  while not done and step < max_steps:
      response = llm.call(history + react_prompt)
      parsed = parse_react_output(response)
      if parsed.is_final_answer: break
      observation = "tool not implemented yet"
      history.append_tool_result(observation)
  ```
- Test with a question needing a tool ("what files in /tmp?"), watch max_steps hit.

### Session 1.4 — First fake tool
- `time_now` tool.
- Tool registry: dict of `name → callable + JSON schema`.
- Wire into ReAct loop. Agent completes a task.
- **Deliberate breakage:** ask for a tool that doesn't exist. Watch it hallucinate the tool name.

### Session 1.5 — Robust tool-call parsing
- Tighten parser. Handle:
  - Malformed JSON (regex-extract, retry)
  - Hallucinated tool names (whitelist + fuzzy match + corrective re-prompt)
  - Loop detection (same tool + same args twice = abort step)
- Each defense triggered by an actual failure observed.

### Session 1.6 — Full tracing + offline test suite
- Every LLM call, tool call, parse outcome → SQLite.
- MockLLM-driven deterministic test suite exercising full loop.
- Tests run in <5 seconds, zero Colab tokens.
- Commit + tag: `phase-1-complete`.

**Phase 1 exit criteria:**
- Describe ReAct loop on a whiteboard in 30 seconds.
- List three personal failure modes and how each is handled.
- Agent completes multi-step fake task in <10 turns.
- Test suite runs in <5 seconds with MockLLM.

---

## Phase 2 — First Real Tools (safe subprocess wrappers)

**Why this phase, why now:** Now the agent gets a knife. Subprocess calls to security tools are *the* most dangerous primitive. CEH Modules 2, 3, 4 land here naturally.

**Estimated time:** 2 weeks (6 sessions, ~30 hours).

### Session 2.1 — The safe subprocess primitive
- `src/tools/_subprocess.py` — low-level wrapper:
  - Argument list only (never `shell=True`)
  - Hard timeout (default 60s)
  - Captured stdout + stderr + return code
  - Working dir pinned to engagement folder
  - Optional resource limits (setrlimit)
- Tests with malicious inputs (`; rm -rf /`, backtick injection) verify they're inert.
- **Decepticon-inspired refinement (queue for later):** in Phase 6 we'll wrap this in per-tool Docker containers for hardened isolation.

### Session 2.2 — `whois_lookup`
- The "hello world" recon tool. Pure read-only, public data.
- Wraps `whois target.com`, parses to structured fields.
- Wire into agent. Answers "who owns example.com?"

### Session 2.3 — `nmap_scan`
- Use `nmap -oX -` (XML), parse with `xml.etree`.
- Constrained interface: `nmap_scan(target: str, ports: str, scan_type: Literal['syn','version','script'])`. LLM doesn't get arbitrary flags — this is the safety boundary.
- Output: structured `[{port, protocol, state, service, version}, ...]`.
- CEH Module 3 deep-dive: run nmap manually on DVWA first, then automate.

### Session 2.4 — `subfinder` + `httpx` (passive recon chain)
- Subfinder for subdomain enum.
- Httpx to probe live subdomains.
- Pattern: small focused tools the agent chains.

### Session 2.5 — Tool registry, formalised
- Refactor: every tool is a class implementing `Tool`: `name`, `description`, `input_schema`, `intent_class` (Phase 6 safety), `execute()`.
- Registry auto-discovers tool modules.
- Agent's system prompt dynamically lists available tools.

### Session 2.6 — End-to-end against DVWA
- DVWA in Docker on Windows host.
- `agent.run("scan this target and tell me what's interesting")`.
- Watch nmap → services → suggested next steps.
- **Deliberate breakage:** agent tries something it lacks a tool for. Note what fails. Don't fix — Phase 6 does.
- **Reflection capture begins here:** after the run, LLM writes free-text reflection. No schema yet — that's Phase 4.
- Commit + tag: `phase-2-complete`.

**Phase 2 exit criteria:**
- `agent.run("scan localhost and report open services")` returns accurate structured result.
- Subprocess wrapper has rejected at least one injection attempt in tests.
- You've personally run all four tools (whois, nmap, subfinder, httpx) by hand.

---

## Phase 3 — RAG (the dense AI/ML phase)

**Why this phase, why now:** The agent feels its ignorance. It knows tools but not what to do in many cases. RAG answers: reference knowledge from HackTricks, CVE, OWASP. Build from scratch (toy vector store, ~50 lines) then swap to ChromaDB or LanceDB.

**Estimated time:** 3 weeks (8 sessions, ~40 hours).

**Pre-reading (~2 hours):** Snyk's RAG security article. Skim `lyonzin/knowledge-rag`.

### Session 3.1 — What is an embedding, really
- `sentence-transformers` with `all-MiniLM-L6-v2` (~80MB, CPU-runnable).
- Embed five sentences, print vectors, compute pairwise cosine similarity.
- Internalise: "cat sat on mat" closer to "feline on rug" than "stock market fell."

### Session 3.2 — Toy vector store from scratch
- `src/rag/toy_store.py`. ~60 lines. List of `(vector, text, metadata)` tuples + `search(query, k)` cosine sim.
- Slow, transparent. Print the whole store and trace why a search returns what it does.
- **Don't skip this.** This is the "aha" moment.

### Session 3.3 — Chunking strategies, head-on
- Take a HackTricks markdown page. Try three strategies:
  1. Fixed 500-char — cuts mid-sentence
  2. Sliding window with 100-char overlap — preserves context
  3. Structure-aware (split on `##`) — preserves semantic units
- Structure-aware default for markdown; per-CVE chunking for NVD JSON.

### Session 3.4 — Swap toy store for ChromaDB (or LanceDB)
- `src/rag/store.py` — same interface, real DB underneath.
- LanceDB recommended: file-based, Windows-native, no server.
- Re-run Session 3.2 searches. Compare speed (much faster) and quality (indistinguishable).

### Session 3.5 — KB ingestion: HackTricks + GTFOBins + PayloadsAllTheThings
- `src/rag/ingest.py` — markdown crawler, chunker, embedder.
- Ingest HackTricks (clone repo, walk markdown).
- Ingest GTFOBins.
- **New:** Ingest PayloadsAllTheThings (one of the highest-value corpora for payloads).
- ~thousands of chunks. Verify: "linux suid binary exploitation" → relevant HackTricks pages.

### Session 3.6 — KB ingestion: NVD CVEs + MITRE ATT&CK
- Per-CVE JSON chunking.
- Ingest a year of CVE data.
- **New:** Ingest MITRE ATT&CK STIX feed (techniques with tactic/ID/description). This becomes the vocabulary for planning in Phase 5.
- Verify: "Apache Struts RCE 2023" returns matching CVEs; "T1059" returns Command Execution.

### Session 3.7 — Wire RAG into agent
- Add `rag_search` tool. Agent looks up context before deciding.
- Update system prompt: explicitly mention tool is available for "CVE info, attack techniques, payloads, ATT&CK lookups."
- **Deliberate breakage:** ask the agent something it should RAG for ("exploit CVE-2024-1234?") and verify it actually uses the tool. If not, prompt-engineering problem, not RAG problem.

### Session 3.8 — Retrieval quality + reranking + P@5 evals
- Simple reranker: retrieve top 20, rescore (cross-encoder or LLM-as-judge), keep top 5.
- Measure: 10 sample queries, manual relevance judgments, compute P@5 before/after reranking.
- First taste of evals — the right way to think about ML systems.
- Commit + tag: `phase-3-complete`.

**Phase 3 exit criteria:**
- Write an explanation of: embeddings, cosine sim, chunking, when RAG fails.
- Agent uses `rag_search` on 3+ query types successfully.
- Evals notebook with measured P@5 numbers.

---

## Phase 4 — CLI + PTT + Persistence + Counterfactual Memory

**Why this phase, why now:** Functional but stateless. Need (a) a real interface, (b) persistent state across sessions, (c) structured memory of what worked *and what didn't*.

**Estimated time:** 2 weeks (7 sessions, ~35 hours).

### Session 4.1 — Typer CLI skeleton
- `src/cli/main.py` with Typer.
- Commands: `engagement new <target>`, `engagement list`, `engagement load <n>`, `agent run "<task>"`, `agent interactive`.
- All routing through engagement folder + SQLite.

### Session 4.2 — PTT data model + ConOps
- `src/agent/ptt.py` — tree structure. Nodes: id, title, status (pending/in_progress/done/blocked/skipped), parent_id, evidence_refs.
- Persist to SQLite (one row per node).
- Render method: indented text for LLM prompt.
- **Decepticon-inspired addition:** before PTT execution, agent generates a **ConOps document** — concept of operations, scope, rules of engagement, kill-chain outline. Stored in `engagements/<n>/conops.md`. Read-aloud at the top of every planning turn. Keeps high-level intent from drifting.

### Session 4.3 — PTT mutation tools
- Agent tools: `ptt_view`, `ptt_add_node`, `ptt_update_status`, `ptt_attach_evidence`.
- Agent maintains its own task tree as it works.

### Session 4.4 — Findings as first-class data
- `src/findings/`. `Finding`: title, severity, description, target, evidence (refs), poc, status (suspected/confirmed/false_positive/**contradicted**).
- Tools: `finding_create`, `finding_update`, `finding_attach_poc`.
- Findings persist, link back to actions that produced them.
- **Added status "contradicted"** — for the counterfactual layer.

### Session 4.5 — Counterfactual memory (critical addition, often missed)
- `src/memory/reflection.py` — structured reflection schema:
  - `action_taken`
  - `prior_belief` (why the agent expected this to work)
  - `actual_outcome`
  - `pattern_lesson` (generalizable takeaway)
  - `confidence_delta` (did this change confidence in a related skill/technique?)
- Written after every engagement. Stored in vector DB + SQLite.
- **Equal treatment of successes and failures.** Most agents log only successes; we log everything with equal care.
- Retrieved at the start of similar future engagements (by fingerprint — Phase 8).
- This is the foundation of continuous learning.

### Session 4.6 — Interactive mode + steering pane
- `agent interactive` — REPL. Chat with the agent, request PTT, summarise findings.
- Mode commands from PentestAgent: `/ptt`, `/findings`, `/last`, `/clear`, `/quit`.
- **New (BugHunter): steering messages from the start** — typed messages alongside prompts, tagged as `hint`/`directive`/`veto`/`fact`/`question`, queued for next planning turn. Simple version: a single-line prefix like `!hint:` or `!veto:`. Persistent pane comes in Phase 9 TUI.

### Session 4.7 — Replay & resume
- Engagement resumes: load PTT, findings, conversation, continue.
- Deterministic replay via MockLLM with recorded responses.
- Commit + tag: `phase-4-complete`.

**Phase 4 exit criteria:**
- `autoredteam engagement new dvwa-test`, interactive, kill, restart, pick up where you left off.
- PTT shows coherent growing structure over a multi-step engagement.
- At least one engagement with multiple findings + PoCs.
- Reflections written to disk with structured schema, retrievable by semantic search.

---

## Phase 5 — Hierarchical Agents (Orchestrator + Workers + Verifier)

**Why this phase, why now:** Up to here, one agent does everything. Now we split into specialists. PentestGPT's role separation + Decepticon's kill-chain boundaries, adapted for a single 4B model with strict prompt-switching and context isolation per worker.

**Estimated time:** 3 weeks (9 sessions, ~45 hours).

### Session 5.1 — Architecture decision session
Whiteboard:
- **Orchestrator (Decepticon-style):** owns PTT + ConOps, decides which worker next, never runs tools directly.
- **Workers aligned to kill chain:** ReconWorker, ScanWorker, WebExploitWorker, PostExploitWorker (later), ReportWorker.
- **VerifyWorker — new addition, critical.** Independent agent that re-runs findings against fresh context before they're promoted to "confirmed."
- "Agents as tools" pattern: orchestrator sees workers as callable tools.
- **Decepticon-inspired rule:** each worker spawns with a **clean context window** per objective — no accumulated noise, no degraded reasoning. Findings persist to disk, not context.
- Document in `docs/architecture.md`. No code yet.

### Session 5.2 — Worker base class
- `src/agents/worker.py`. Abstract: name, prompt_template, allowed_tools, success_criteria, **max_context_tokens** (enforced; drop oldest non-essential on overflow).
- Each worker is its own ReAct loop with constrained tools.
- Testable in isolation with MockLLM.

### Session 5.3 — ReconWorker
- Tools: whois, subfinder, httpx, dns lookups.
- Prompt: focused on enumeration, not exploitation.
- Tested against DVWA + your own VPS (scope-allowed).

### Session 5.4 — ScanWorker
- Tools: nmap, nuclei (read-only templates only).
- Prompt: focused on services, versions, known vulns.

### Session 5.5 — WebExploitWorker (read-only first)
- Tools: ffuf for content discovery, curl for manual probing, sqlmap with `--dry-run`.
- Prompt: strictly hypothesis-generation, not exploitation. Output: "interesting endpoints + suspected vulns."
- Real exploitation comes after Phase 6 safety layer.

### Session 5.6 — VerifyWorker (this is the frontier-level addition)
- Separate prompt, ideally routed to a **different LLM** than the finder (cascade independence).
- Input: one suspected finding + evidence bundle.
- Own minimal toolset: http request, curl, simple scripted probes.
- Task: reproduce the finding in isolation with fresh context, produce independent evidence.
- Output: `verified` / `contradicted` / `inconclusive` + evidence.
- **Rule: two independent confirmations (finder + verifier) required** before a finding is promoted to "confirmed." Disagreements → flag for human review via steering pane.
- This is probably the single most earnings-impactful component: bug bounty programs reward proven bugs, and most hobbyist agents report unverified noise.

### Session 5.7 — Orchestrator
- High-level loop: read PTT + ConOps → decide which phase needs work → dispatch worker → integrate results → **dispatch VerifyWorker on any suspected finding** → update PTT → repeat.
- PentestGPT's "Reasoning Module" in our shape.
- Orchestrator never runs tools directly. It dispatches.

### Session 5.8 — Inter-agent communication & summarisation
- Workers return structured results, not raw conversation history.
- Each summarises work into ~500 tokens before returning (context budget).
- Orchestrator prompt includes PTT + ConOps + latest worker results + active steering messages + nothing else.

### Session 5.9 — Router upgrade + end-to-end test
- Upgrade `src/llm/router.py` from Phase 0 stub: now task-type-aware.
  - Planner/orchestrator → free API cascade (Groq/Cerebras) — needs reasoning.
  - Verifier → different cascade tier than planner (for independence).
  - Code generation → free API cascade (frontier class, non-negotiable).
  - Summarisation, classification, formatting → local Gemma 4 E4B.
  - RAG query formulation → local.
- Fallback chain: Cerebras → Groq → Gemini → Mistral → Kaggle proxy (future) → local E4B → queue & retry.
- Point system at DVWA: `autoredteam agent run "Pentest target dvwa.local"`.
- Watch orchestrator dispatch Recon → Scan → WebExploit → Verify.
- PTT grows. Findings accumulate, each with clean verification trail.
- **Deliberate breakage:** introduce a worker that loops forever. Verify orchestrator's circuit breaker stops it.
- Commit + tag: `phase-5-complete`.

**Phase 5 exit criteria:**
- Single command runs end-to-end pentest with multiple specialised agents, against deliberately vulnerable target.
- You can read PTT after the run and tell the story from it alone.
- All workers (including Verifier) independently testable with MockLLM.
- Router correctly cascades across LLM tiers based on task type.

---

## Phase 6 — Safety Layer + HITL + Audit + Hardened Sandbox

**Why this phase, why now:** "Exploitation" has meant "read-only probing." Now we actually exploit things — with explicit human permission, strictly within scope, with complete audit trail. This phase makes the project portfolio-worthy. It's genuinely hard.

**This phase comes BEFORE any real bug bounty target. No exceptions.**

**Estimated time:** 2.5 weeks (7 sessions, ~35 hours).

### Session 6.1 — Intent classification on tools
- Every tool gets `intent_class`: READ_PASSIVE, SCAN_PASSIVE, SCAN_ACTIVE, RUN_EXPLOIT, WRITE_FILE, EGRESS_CALL.
- Default policy: READ_PASSIVE auto-approves; everything else requires approval.
- Document in `docs/safety-model.md`.

### Session 6.2 — Scope enforcement
- `src/safety/scope.py` — engagement scope file: `{in_scope: [domains/IPs/CIDRs], out_of_scope: [exclusions], rate_limits: {per_target_rps: 5}, forbidden_actions: [...]}`.
- Every tool call validated: target must match `in_scope` AND NOT `out_of_scope`.
- Out-of-scope → hard fail with logged refusal.
- Test: agent tries to scan google.com when scope is `dvwa.local`. Blocked.

### Session 6.3 — Approval primitive + always-on steering
- `src/safety/approval.py`. `request_approval(intent, tool, args, justification, scope, rate, stop_condition)`.
- CLI: structured prompt, wait for `y/n/explain`.
- Approvals logged: who (username from env), when, what (structured).
- `n` = abort. `explain` = agent must justify further.
- **Steering integration:** approval prompts queue alongside steering messages. If you send a `veto` via steering, it's treated as a standing denial for that action class in this engagement.

### Session 6.4 — Audit log integrity (hash-chained)
- Every approval, tool call, finding, reflection gets a hash-chained log entry (hash of previous + this entry).
- Tamper-evident: verify chain end-to-end.
- Borrowed from Penligent's published design language.
- **Legally significant artefact** — this is what you'd produce if an engagement ever got questioned.

### Session 6.5 — Hardened per-tool sandbox (Decepticon-inspired)
- Refactor `src/tools/_subprocess.py`: every tool optionally runs inside a per-tool Docker container (short-lived, purpose-built image).
- Each engagement mounts an isolated working dir as a volume. Container is destroyed after each tool call.
- Benefits: no tools touch host; no credentials leak; no accidental blast radius even if agent misbehaves.
- Start with ReconWorker tools in containers; scale outward.
- Later (Phase 10) this becomes SmolVM/Firecracker micro-VMs for code-as-action.

### Session 6.6 — Real exploitation, gated
- Add dangerous-but-useful tools: `sqlmap_run`, `nuclei_active`, etc.
- Each wired through approval gate + container sandbox.
- Test on DVWA: agent finds suspected SQLi → requests approval → you approve → sqlmap runs in container → VerifyWorker reproduces independently → finding upgraded from "suspected" to "confirmed" with PoC.

### Session 6.7 — Round limits, kill switches, panic stop, secret scrubbing
- Per-engagement: max LLM calls, max tool calls, max wall-clock time, max cost (for paid tiers). Hard-stop on any.
- Global panic: Ctrl+C aborts current step cleanly (at next decision point, not mid-tool).
- **Secret scrubbing pass** (new): regex-scrub API keys, session cookies, auth headers, AWS/GCP creds before writing to DB or logs. Agent will see these during engagements; don't let your memory become an exfil channel.
- Resource caps documented and tested.
- Commit + tag: `phase-6-complete`.

**Phase 6 exit criteria:**
- Demo the full safety story to a non-technical observer in 5 minutes: scope, intents, approval, audit, hash chain, sandbox.
- Out-of-scope attempt blocked with logged refusal.
- Exploitative tool attempt prompts for approval.
- Every action traceable from finding back to approval back to the user input that initiated it.
- Tools run inside hardened containers.

---

## Phase 7 — End-to-end on Authorised Target + Reporting

**Why this phase, why now:** All parts work in isolation. Now run on real (authorised) targets, produce real reports. This is the moment it stops being a learning project and becomes a real tool.

**Estimated time:** 2 weeks (6 sessions, ~30 hours).

### Session 7.1 — Pick targets, set up legally
- Authorised targets in priority: HackTheBox (retired boxes OK), TryHackMe, OWASP Juice Shop (self-hosted), **then** HackerOne/Bugcrowd public programs with clearly-defined scope.
- For HackerOne: read program scope carefully, make scope file, document legal basis.
- Session is mostly admin + dry run on Juice Shop.

### Session 7.2 — Run against retired HTB box
- Pick an Easy retired box.
- Run the system. Watch it work.
- Take notes on every failure mode (you'll see many).
- **Every failure writes a counterfactual reflection** (Session 4.5 pays off here).

### Session 7.3 — Iteration on failure modes
- Classify each failure: prompt issue, tool issue, architecture issue, or model-capability issue.
- Fix prompt + tool issues. Document architecture + model issues as Phase 8/10 backlog.
- Re-run, observe improvements.

### Session 7.4 — ReportWorker
- New worker, runs at end of engagement.
- Tools: read PTT, read findings, read ConOps, generate markdown.
- Output: `engagements/<n>/reports/report.md` with: exec summary, scope, methodology, findings (severity, description, evidence, PoC, remediation), appendix with raw logs.
- Severity: simple CVSS-inspired scale; agent justifies its score.
- **Triager-psychology formatting** (BugHunter Edge 16.5.8): scrape 100 accepted HackerOne public reports as labelled training. Prompt the reporter to match the accepted-report shape: impact-first, business risk quantified, minimum-viable repro, specific remediation, accurate CWE/CVSS.

### Session 7.5 — Templated outputs
- Jinja2 templates.
- Two templates: technical (everything), executive (findings + impact).
- Pandoc-based PDF export optional.

### Session 7.6 — First real HackerOne engagement
- Pick a program. Run. Generate report. Compare against publicly disclosed writeups for similar programs.
- "Would I actually submit this?" check.
- If yes, submit.
- Commit + tag: `phase-7-complete`. **This is the MVP.**

**Phase 7 exit criteria:**
- At least three full engagements end-to-end, with reports.
- Personal "things AutoRedTeam currently can't handle" list (Phase 8+ backlog).
- MVP works.
- At least one report submitted to a real program (outcome doesn't matter — the submission is the milestone).

---

## Phase 8 — Skill Library + Variant Analysis + Fingerprinting

**Why this phase, why now:** MVP exists. Now we make it *compound*. The three additions in this phase are what turns a static agent into one that gets smarter every engagement.

**Estimated time:** 2.5 weeks (7 sessions, ~35 hours).

### Session 8.1 — Skill library scaffolding (Voyager-inspired)
- `skills/` directory. Every successful verified exploit chain gets parameterized into a Python function.
- Schema: `skill_name`, `description`, `parameters`, `function_body`, `known_successful_cases`, `last_updated`.
- Registered as callable tools the planner can retrieve.
- Skill synthesis: after a verified finding, the cascade model (frontier class, not E4B) writes the skill function. Pre-verified by re-running against the original case.

### Session 8.2 — Skill retrieval
- Tool: `find_similar_skills(current_situation)` — vector search over skill descriptions + known cases.
- Planner calls it before choosing next action. "Have I solved anything like this before?"

### Session 8.3 — Variant analysis (BugHunter Edge 16.5.2, highest-ROI for earnings)
- After every verified finding, automatic post-step:
  1. Search same codebase (if public) for similar patterns (AST-grep, semantic code search)
  2. Search same vendor's other in-scope products for same pattern
  3. Search other codebases using same library with same antipattern
- One finding routinely becomes 3–10 findings.
- Humans skip this because it's tedious; the agent loves tedious.

### Session 8.4 — Target fingerprinting
- On engagement start: fingerprint target (tech stack, response headers, JS libs, framework markers, behavioural patterns).
- Store fingerprint with engagement.
- Cluster new targets against prior fingerprints.
- On engagement start: "This target is 87% similar to Cluster 12 (Rails 7 + Sidekiq + Devise) — here are 47 lessons from prior similar engagements, pre-loaded into context."
- Warm-starts dramatically outperform cold-starts.

### Session 8.5 — Success attribution scoring
- When a finding is verified, trace which RAG hits, skills, reflections contributed to the path.
- Score those memories upward.
- Contradicted memories scored downward.
- Over time, memory becomes *signal* not volume. Prevents memory rot at scale.

### Session 8.6 — Escalation bridge to external frontier models
- Keystroke `Ctrl+E` (or command `/stuck`) exports current state:
  - Goal, current PTT, last N actions, stuck-on description, top-k RAG hits, specific question
  - XML-tagged format (Claude handles these cleanly)
  - Copied to clipboard
- You paste into Claude.ai (Opus), Gemini, whatever. Get response.
- `/resume` parses response, injects as hint/directive/fact into planner.
- **Every escalation is logged as future fine-tuning data.** `(stuck_state → resolved_action)` pairs are exactly what you'd need for a LoRA later.

### Session 8.7 — Parallel role simulation (for authz-heavy programs)
- Spin up N browser sessions as different user types: admin, user, guest, API consumer, tenant-A user, tenant-B user.
- Browser-use (Playwright wrapper for LLM navigation) runs each in parallel inside containers.
- Cross-probe endpoints across roles.
- Agent compares responses for IDOR, tenant isolation failures, privilege escalation.
- Authorization bugs are one of the few classes where agents have structural advantage over humans.
- Commit + tag: `phase-8-complete`.

**Phase 8 exit criteria:**
- Skill library has 10+ skills from real verified runs.
- Variant analysis has produced at least one "one-finding-becomes-three" outcome.
- Target fingerprinting demonstrates warm-start improvement on a repeat engagement.
- Escalation bridge working end-to-end, at least 5 escalations logged.

---

## Phase 9 — TUI + Observability + Portfolio Polish

**Why this phase, why now:** The MVP is compounding. Now make it presentable + instrumented + shareable. This is "I built a thing" vs "this thing got me a job."

**Estimated time:** 2 weeks (7 sessions, ~35 hours).

### Session 9.1 — Textual TUI scaffold
- `src/tui/app.py` using Textual.
- Layout: PTT panel (left), conversation panel (centre), findings panel (right), command bar (bottom), **steering pane (always-focused, persistent)**, status bar (tokens/time/cost/budget/queue depth).
- Live updates as agent works.

### Session 9.2 — Always-on steering in the TUI
- Persistent input pane accepting messages at any time. Typed messages tagged by type (`hint`/`directive`/`veto`/`fact`/`question`) — either via prefix (`!hint:`) or a dropdown.
- Queue visible. "Will apply at next plan" indicator.
- "Apply now" flag on directive: interrupt current phase (drain tools cleanly), force immediate replan.
- Approvals as modal popups (quick-approve, deny, edit-and-approve).

### Session 9.3 — Run history & engagement browser
- TUI screen for browsing past engagements.
- Click into engagement → PTT, findings, conversation, audit log, **reflections, attribution scores**.

### Session 9.4 — Chat-with-memory retrospective mode
- New TUI mode. Three tools:
  - `search_knowledge(query)` — vector search over RAG
  - `query_history(natural_language)` — text2SQL against event log
  - `read_run(run_id)` — pull full trace of a specific engagement
- Routed to cascade (needs reasoning, not E4B).
- Questions: "what did we test 3 days ago", "every SSRF finding this month", "what worked last time we saw Apache 2.4 + mod_security".

### Session 9.5 — Self-hosted Langfuse
- Docker-compose with Postgres + ClickHouse + Langfuse web/worker.
- Your `@observe()` decorators from Phase 0 light up — every LLM call, retrieval, tool call becomes a traced span with inputs, outputs, tokens, latency, cost.
- This is the "Jaeger for LLM calls" layer. After 50 engagements, without this you're blind; with it, debugging is trivial.

### Session 9.6 — README + diagrams + architecture doc
- Big, clear README: what it is, what makes it different, install, quickstart, architecture diagram (Mermaid).
- Architecture doc: orchestrator-worker pattern, PTT, ConOps, verification layer, safety model, counterfactual memory, skill library.
- Demo GIF / asciinema recording.
- "Design decisions" section: *why* no frameworks, *why* counterfactual memory, *why* verification as separate worker. This is what recruiters and PhD admissions committees read.

### Session 9.7 — Docker packaging + public release
- `Dockerfile` + `docker-compose.yml` brings up system + LanceDB + Langfuse.
- Decepticon-inspired: install should be `docker-compose up -d` + one config command. Nothing else.
- Move repo to public.
- Interactive rebase messiest commit history.
- Tag `v1.0.0`.
- Medium / personal blog post: "What I learned building an agentic AI red-team system from scratch."
- Commit + tag: `v1.0.0`.

**Phase 9 exit criteria:**
- You'd hand the GitHub URL to a recruiter without flinching.
- New user clones, follows README, has working system in <30 min.
- Written reflection (blog post or design doc) explaining architectural choices.
- Langfuse dashboard shows all runs.

---

## Phase 10 — The Earning Edges (Post-MVP)

**Why this phase, why now:** v1.0.0 is live. Now layer the edges that actually move the earnings needle. These are the things that separate "an agent someone could build" from "an agent that finds bugs nobody else finds."

**Estimated time:** Ongoing — commit to one edge per 1–2 weeks. 8–12 weeks total for core set.

### Session 10.1 — Patch-diff mining (highest-ROI earning edge)
- Daily pipeline: ingest GitHub Security Advisories + CVE feeds.
- Extract patched code diffs — the diff *is* the vulnerability signature.
- Cascade model analyzes diff, produces detection signature (pattern, regex, behavioural probe).
- Signatures added to a "live vulnerability queue" with expiry (interest decays as public PoCs emerge).
- Continuous recon workers check in-scope targets against the queue.
- **This is the n-day speed edge:** CVE announced → signature generated → targets probed → PoC weaponized — all within hours. Humans take days.

### Session 10.2 — Continuous passive recon workers
- Background workers per in-scope program, 24/7:
  - Subdomain delta monitoring (new subdomains as they appear via CT logs)
  - JS bundle diffing (new endpoints leaking in client code)
  - Certificate transparency log watching
  - Wayback Machine monitoring for historical endpoints
  - GitHub code-search for leaked keys/configs mentioning target domains
- Delta detected → investigation triggered at next engagement slot.
- First person to find the new admin panel wins.

### Session 10.3 — SmolVM / Firecracker for code-as-action
- Upgrade Phase 6 Docker sandbox: for agent-generated code, use SmolVM (Firecracker micro-VM) for true hardware-level isolation.
- Each code execution runs in ephemeral VM with domain allowlist + resource caps.
- Code is untrusted by default *even when your agent wrote it*.
- Pre-flight critic (local E4B with thinking mode) scans generated code before execution.

### Session 10.4 — Tree search over plan space (Phase 2 research territory)
- Replace greedy ReAct with MCTS-style search over action sequences in planner.
- Generate N candidate next-action branches (frontier model).
- Cheap value function (E4B with thinking) scores branches by expected information gain.
- Top-k explored in parallel or sequentially.
- Failed branches inform pruning of related branches.
- Non-trivial (2–3 weeks), start only after core is stable.

### Session 10.5 — Kaggle 26B-A4B proxy
- Kaggle P100 notebook serving Gemma 4 26B-A4B via Cloudflare Tunnel, exposed OpenAI-compatible.
- 30h/week free. Near-31B quality at 4B speed.
- Router adds it as a cascade tier between local E4B and paid free APIs.
- Measure improvement on regression suite.

### Session 10.6 — Adversarial XAI on planner (dissertation gold)
- Apply SHAP / LIME / attention-attribution to planner's action selection at every turn.
- Explainable traces: why did agent try X over Y at this decision point?
- Debugging superpower: when benchmark scores regress, attribute to specific planner behaviours.
- Training signal: identifies where planner systematically makes bad choices.
- **Research angle:** directly extends your MSc XAI work. Paper target: USENIX Security / IEEE S&P / ACM CCS workshops (AI+Security).
- This is the unique-to-you edge nobody else is working on. Also an entire sub-project.

### Session 10.7 — Evaluation harness + regression suite
- Public benchmark: PentestEval (hardest, most honest), AutoPenBench, or XBOW validation. Pick one.
- Personal regression suite: 20 HTB/THM boxes you've solved manually with expected paths.
- Run weekly. Agent must solve these to catch regressions.
- If benchmark scores don't go up, your changes aren't helping. This kills vibes-driven development cold.

### Session 10.8+ — Discord / Jarvis via OpenClaw
- OpenClaw Gateway on Kali.
- Discord channel as control surface for all modes.
- Remote engagement kickoff, status, findings review.
- Same orchestrator, new surface.

---

## Phase 11 (Optional) — The "Down to the Metal" Dessert

If after 6+ months of building you still want ML internals: tokenizers from scratch, transformer from scratch (Karpathy nanoGPT style), tiny model on pentest text, optional LoRA fine-tune of Gemma 4 E2B on your accumulated reflection data.

**Estimated time:** 4–8 weeks if pursued. Genuinely optional. A flex, not a requirement.

---

## Summary Timeline

| Phase | Theme | Sessions | Weeks |
|---|---|---|---|
| 0 | Foundations & skeleton | 4 | 1 |
| 1 | Single ReAct agent | 6 | 2 |
| 2 | Real Kali tool wrappers | 6 | 2 |
| 3 | RAG (toy → Chroma/LanceDB → KB) | 8 | 3 |
| 4 | CLI + PTT + counterfactual memory | 7 | 2 |
| 5 | Hierarchical agents + Verifier | 9 | 3 |
| 6 | Safety + HITL + hardened sandbox | 7 | 2.5 |
| 7 | E2E + reporting (MVP) | 6 | 2 |
| 8 | Skill library + variant + fingerprint | 7 | 2.5 |
| 9 | TUI + Langfuse + polish | 7 | 2 |
| **Total to v1.0.0** | | **67** | **~22 weeks** |
| 10 | Earning edges (ongoing) | 8+ | 8–12 |
| 11 (optional) | ML internals | — | +4–8 |

**At 24 hrs/week:** ~5.5 months to v1.0.0. Earning edges layer in continuously afterward.

---

## CEH Module Coverage

| CEH Module | Where it lands |
|---|---|
| 1. Intro to Ethical Hacking | Phase 0–1 (terminology, methodology) |
| 2. Footprinting & Recon | Phase 2.4 (subfinder), Phase 5.3 (ReconWorker) |
| 3. Scanning Networks | Phase 2.3 (nmap deep dive), Phase 5.4 (ScanWorker) |
| 4. Enumeration | Phase 5.4 (ScanWorker) |
| 5. Vulnerability Analysis | Phase 3.6 (CVE RAG), Phase 5.4 (ScanWorker), Phase 10.1 (patch-diff mining) |
| 6–7. System Hacking, Malware | Side reading during Phase 5–6 |
| 8. Sniffing | Side reading |
| 9. Social Engineering | Out of scope |
| 10. DoS | Explicitly out of scope |
| 11. Session Hijacking | Phase 5.5 (WebExploitWorker), Phase 8.7 (parallel roles) |
| 12. Evading IDS | Phase 6 (rate limiting, scope) — lightly |
| 13–14. Web Servers / Apps | Phase 5.5, Phase 7 (real targets), Phase 8.3 (variant analysis) |
| 15. SQL Injection | Phase 6.6 (sqlmap behind approval gate) |
| 16–17. Wireless / Mobile | Side reading |
| 18–20. IoT / Cloud / Crypto | Beyond MVP scope |

---

## What "Done with a Phase" Looks Like

Each phase ends with:
1. Explain the phase back in your own words (verbal whiteboard).
2. Modify a piece of code from that phase without help.
3. Deliberately break something and fix it.
4. Commit clean code, cut git tag (`phase-N-complete`).
5. Update `LESSONS.md` with notes/lessons learned.

---

## What's Borrowed From Where (For Your Own Reference)

| Idea | Origin | Phase where it lands |
|---|---|---|
| MockLLM + budget tracker | Original AutoRedTeam | 0.3 |
| Pure-Python, no-framework ReAct | Original AutoRedTeam | 1 |
| Safe subprocess primitive | Original AutoRedTeam | 2.1 |
| PTT (Pentesting Task Tree) | PentestGPT paper | 4.2 |
| **ConOps / ops plan first** | **Decepticon** | **4.2** |
| **Counterfactual reflection schema** | **BugHunter plan** | **4.5** |
| Always-on steering (hints/directives/vetoes) | BugHunter plan | 4.6, 9.2 |
| **Clean context per objective** | **Decepticon** | **5.1, 5.2** |
| **VerifyWorker (independent verification)** | **BugHunter plan** | **5.6** |
| Role separation / orchestrator-worker | PentestGPT + Decepticon | 5 |
| **Kill-chain-aligned workers** | **Decepticon** | **5.1** |
| Free-API cascade router | BugHunter plan | 5.9 |
| Intent classes on tools | Penligent design language | 6.1 |
| Hash-chained audit log | Penligent design language | 6.4 |
| **Per-tool Docker sandbox** | **Decepticon** | **6.5** |
| Triager-psychology report format | BugHunter Edge 16.5.8 | 7.4 |
| Skill library (Voyager-style) | BugHunter plan | 8.1–8.2 |
| Variant analysis after findings | BugHunter Edge 16.5.2 | 8.3 |
| Target fingerprint clustering | BugHunter Edge 16.5.6 | 8.4 |
| Success attribution scoring | BugHunter Edge 16.5.7 | 8.5 |
| Escalation bridge (Ctrl+E to Opus) | BugHunter plan | 8.6 |
| Parallel role simulation | BugHunter Edge 16.5.4 | 8.7 |
| Textual TUI with live panels | Original AutoRedTeam + BugHunter | 9.1–9.3 |
| Chat-with-memory mode | BugHunter plan | 9.4 |
| Self-hosted Langfuse | BugHunter plan | 9.5 |
| **Docker-first one-command install** | **Decepticon** | **9.7** |
| Patch-diff mining | BugHunter Edge 16.5.1 | 10.1 |
| Continuous passive recon | BugHunter Edge 16.5.3 | 10.2 |
| SmolVM / Firecracker for code-as-action | BugHunter plan | 10.3 |
| Tree search over plan space | BugHunter plan | 10.4 |
| Kaggle 26B-A4B proxy | BugHunter plan | 10.5 |
| Adversarial XAI on planner | BugHunter Edge 16.5.10 | 10.6 |
| Discord/Jarvis surface | BugHunter plan | 10.8+ |

---

## Next Action

**Phase 0, Session 0.1 — Project structure & git.**

Topics to confirm before starting:
1. Repo location (local-only, GitHub private, GitHub public from start?).
2. Final project name (AutoRedTeam, or a codename you prefer?).
3. License (MIT recommended for portfolio visibility; Apache-2.0 if you want patent-grant language like Decepticon).

When ready, say "let's start Phase 0, Session 0.1" and we go.
