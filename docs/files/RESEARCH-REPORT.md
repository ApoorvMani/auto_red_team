# AutoRedTeam — Research Report

**Author:** Claude (Opus 4.6) for Anagh
**Date:** April 2026
**Purpose:** A synthesis of the agentic-AI bug-bounty / red-team landscape as of mid-2026, distilled into concrete decisions for the AutoRedTeam build.

---

## 0. TL;DR

The space is crowded but not solved. There are roughly four buckets of existing work:

1. **Research prototypes** that proved the concept (PentestGPT, HackingBuddyGPT) — small, focused, paper-backed.
2. **Production-grade frameworks** (CAI, PentAGI, Strix) — feature-complete, often Docker/cloud-heavy, hard to learn from end-to-end.
3. **Terminal assistants** (Nebula, AI-OPS, METATRON) — single-process, Ollama-friendly, closer in spirit to what AutoRedTeam will be.
4. **Wrapper toolkits** (Reaper, Penligent) — UI-driven, "AI assists humans" rather than "agents that act."

**The most valuable architectural ideas to steal:**
- PentestGPT's **tripartite Reasoning / Generation / Parsing split** and its **Pentesting Task Tree (PTT)** for long-horizon coherence
- HackingBuddyGPT's **use-case pattern** (each agent type as a self-contained <100 LoC module) and its **SQLite trace logging** of every LLM round
- CAI's **hierarchical agent + HITL gate + OpenTelemetry trace** model
- Strix's principle: **every finding must be validated with a working PoC** (no false-positive spam)
- The deny-by-default safety pattern: **RUN_EXPLOIT, WRITE_FILE, EGRESS_CALL, SCAN_ACTIVE** all require explicit approval

**The gap AutoRedTeam fills:** A genuinely **offline-first**, **zero-framework**, **learn-by-building** agentic red-team system. Almost every existing project either (a) assumes cloud LLMs, (b) hides the agent loop behind LangChain/LangGraph, or (c) is so production-engineered that you can't learn the fundamentals from reading it. AutoRedTeam is for the person who wants to *understand* what's happening, not just use a tool.

---

## 1. The Landscape in Detail

### 1.1 Research prototypes (read these papers)

#### PentestGPT (USENIX Security '24, Deng et al.)
The canonical paper. Key contributions:

- Identified that LLMs are good at sub-tasks but lose the plot on long workflows.
- Introduced the **Pentesting Task Tree (PTT)** — an attack-tree-derived structure that encodes what's been tested, what's pending, and what's been ruled out. The PTT is the system's persistent memory of "where we are in the engagement."
- Proposed a tripartite architecture:
  - **Reasoning Module** — lead-tester role, owns the PTT, decides what to do next.
  - **Generation Module** — junior-tester role, turns "do X" into concrete commands.
  - **Parsing Module** — analyst role, extracts signal from noisy tool output.
- Each module has its own LLM session/context, which is how they sidestep the "everything fights for one context window" problem.
- Reported a 228.6% task-completion improvement over GPT-3.5.
- Ablation: removing Reasoning is catastrophic; removing Parsing is mild; removing Generation is moderate.

**What to steal:** the PTT idea, the role-separated context windows, the ablation data ("Reasoning matters most").
**What to skip:** the original three-LLM-session implementation is wasteful for local 4B models. We can implement role-separation with prompt switching and context isolation in a single model.

#### HackingBuddyGPT (FSE '23, IPA Lab)
More humble in scope, more useful as a code reference.

- "50 lines of code or less" use-case pattern: each new agent type (Linux privesc, web testing, web API testing) is a self-contained Python module with its own prompt template and tool set.
- Logs every round to **SQLite** with full prompt/response/tool-call traces — exactly the audit pattern AutoRedTeam needs.
- Has an extended privesc variant that uses **RAG over GTFOBins + HackTricks** markdown — the same knowledge base AutoRedTeam plans to use, with a working reference implementation.
- Round-limit counter (after N rounds without root, agent stops) — a simple but critical safety primitive.

**What to steal:** the use-case module pattern, the SQLite trace schema, the GTFObins/HackTricks RAG ingestion.

### 1.2 Production-grade frameworks (read the architecture, ignore the bulk)

#### CAI (Cybersecurity AI) — aliasrobotics/cai
The de-facto open-source reference today. Built by the PentestGPT authors as the production successor.

Architecture highlights:
- **Hierarchical agent patterns** — single, multi, swarm, handoff, delegation.
- **Tool-first design** — explicit OSINT, code-exec, CLI, network adapters.
- **HITL approval gates** — interruptible flows.
- **OpenTelemetry tracing** — every span is reproducible.
- **Workspace isolation** + cost/execution caps.
- Battle-tested in HackTheBox CTFs (top-10 in Dragos OT CTF 2025), and HackerOne built their production "Deduplication Agent" inspired by CAI's Retester.

**What to steal:** the OpenTelemetry-style structured tracing pattern, the explicit handoff primitive, the cost-cap idea (call-budget tracker — directly relevant to your 4-hour Colab limit).
**What to skip:** the full plugin/SDK weight. CAI has earned its complexity; AutoRedTeam doesn't need it on day 1.

#### PentAGI — vxcontrol/pentagi
The "kitchen sink" of the space. Go backend, React frontend, GraphQL API, Postgres+pgvector for memory, Neo4j+Graphiti for a knowledge graph, Docker sandbox per agent, 20+ pre-installed tools.

**What to steal:** one idea — **knowledge graph for entity/relationship tracking** (host → port → service → CVE → exploit). Worth keeping as a "Phase 8 maybe" item.
**What to skip:** literally everything else. PentAGI is what AutoRedTeam would look like in 5 years if you let scope-creep win. Don't.

#### Strix
"Autonomous AI hackers" with a specific philosophy: **every finding gets validated with a working PoC**. No false-positive spam. Multi-agent crews collaborate across browser/HTTP-proxy/terminal.

**What to steal:** the PoC-validation principle. Make it a hard rule in AutoRedTeam: a finding without a reproducible PoC is a hypothesis, not a finding.

### 1.3 Terminal assistants (closest to AutoRedTeam in spirit)

#### Nebula — berylliumsec/nebula
Terminal-based, supports OpenAI + Ollama. Engagement folders, automated note-taking, "Deep Application Profiler" for binary analysis. Mature UX.

**What to steal:** the **engagement folder** concept — every session writes to `engagements/<target-name>/` with logs, findings, evidence, generated reports. Clean mental model.

#### AI-OPS — antoninoLorenzo/AI-OPS
Open source, Ollama-first, Python 3.11+, Docker for the API. Notably ships with **a guide for running Ollama on Google Colab via tunnel** — literally your setup. Smaller LLMs prioritised.

**What to steal:** the Colab-Ollama setup pattern is already documented; reference it. Their model-flexibility approach (any Ollama model via config) is the right default.

#### METATRON — sooryathejas
Single-target CLI, Ollama Qwen, MariaDB for scan history across five linked tables. Modest scope, clean code, MIT license.

**What to steal:** the "single-target, single-process, full-history" mental model. AutoRedTeam doesn't need to scale to enterprises. One human, one target at a time, perfect provenance.

#### PentestAgent — GH05TCREW/pentestagent
Three-mode TUI: `/assist` (single-shot), `/agent` (autonomous task), `/crew` (multi-agent), `/interact` (chat). MCP support, Esc to abort.

**What to steal:** the **mode commands** UX. Letting the user choose autonomy level per task is much smarter than picking one mode for the whole project.

### 1.4 Wrapper toolkits (different category, but worth knowing)

- **Reaper** (Ghost Security) — unified pentest workflow tool with optional LLM agents.
- **Penligent** — commercial HITL agentic pentest platform with the most coherent published HITL design (deny-by-default for sensitive intents).

These are not directly architectural references but their **HITL design language** (intents, scope, rate, stop conditions, evidence-as-artifacts) is worth borrowing.

---

## 2. Architectural Patterns Worth Stealing

### 2.1 ReAct loop as the foundation
Reason → Act → Observe → repeat. Every serious agent system reduces to this. Build it from scratch in pure Python — it's ~80 lines including tool dispatch. References: Simon Willison's classic post, the Daily Dose of DS series, mattambrogi/agent-implementation. Once you've built one ReAct loop, you understand 90% of LangGraph, CrewAI, AutoGen, etc.

### 2.2 Orchestrator-worker hierarchy (not swarm, not mesh)
For pentest specifically, the right pattern is:
- One **Orchestrator** owns the PTT and the global plan.
- Specialised **Workers** (Recon, Scan, WebExploit, Report) each have their own focused tool set and prompt.
- **Workers do not talk to each other.** All state flows through the orchestrator.
- This is the "agents as tools" pattern: each worker is just a callable from the orchestrator's perspective.

Why this and not swarm/mesh? Pentest workflows have clear phase ordering (you can't exploit before you scan). Swarms make sense for parallel research; pentest is fundamentally sequential with parallel sub-steps. Hierarchical is the right shape.

### 2.3 Pentesting Task Tree (PTT) as persistent state
The PTT is the answer to "how does the agent stay coherent across hours of work?"

Structure (to adapt, not copy):
```
Engagement: target.com
├─ Recon
│  ├─ Subdomain enum [DONE: 47 subdomains]
│  ├─ Port scan [DONE: 3 hosts, 12 services]
│  └─ Tech fingerprint [PENDING]
├─ Vulnerability assessment
│  ├─ CVE matching [BLOCKED: needs tech fingerprint]
│  └─ Nuclei scan [PENDING]
└─ Web exploit [PENDING]
```

The PTT is loaded into the orchestrator's prompt every turn. Workers see only their relevant subtree. Updates are explicit tool calls (`update_ptt`). This is how you get coherence without bloating context.

### 2.4 Use-case modules (not one giant agent class)
Each agent type lives in its own file with: prompt template, tool whitelist, output schema, success criteria. New agent type = new ~100-line module. This is HackingBuddyGPT's pattern and it scales beautifully.

### 2.5 Deny-by-default HITL
From Penligent's published design and CAI's gate primitive:

Every tool call has an **intent class**. Sensitive intents are denied by default and require explicit human approval:
- `READ_PASSIVE` (whois, public DNS) — auto-approved.
- `SCAN_PASSIVE` (port scan with `-sS -T2`) — auto-approved if in scope.
- `SCAN_ACTIVE` (nuclei, dirbuster) — requires approval.
- `RUN_EXPLOIT` (sqlmap with `--batch`, any RCE attempt) — requires approval, must include scope + rate + stop-condition.
- `WRITE_FILE` (anything that writes to target) — requires approval.
- `EGRESS_CALL` (shells, callbacks) — requires approval.

The approval is recorded in the audit log along with the human's username and the timestamp, so you have a defensible chain.

### 2.6 Evidence as first-class data
Every finding links to:
1. The action that produced it (tool call + args).
2. The raw output (stored verbatim).
3. The LLM's reasoning trace.
4. The PoC (script or curl command that reproduces it).
5. The approval record (who said yes, when).

This is what turns "the AI says there's a SQLi" into "here's the SQLi, here's how I found it, here's how to reproduce it, and here's why I was allowed to test it." This is also what makes the system portfolio-worthy — recruiters can see real engineering rigor, not vibes.

---

## 3. Pitfalls to Avoid (overengineering traps and learning anti-patterns)

### 3.1 Don't start with multi-agent
Every multi-agent project I read started as single-agent and grew. Going straight to multi-agent before your single agent works reliably means you're debugging two problems at once.

### 3.2 Don't start with a knowledge graph
Neo4j/Graphiti is a Phase 8 nice-to-have. SQLite + Chroma covers 95% of use cases. PentAGI's knowledge graph is impressive but it's solving a problem AutoRedTeam doesn't have yet.

### 3.3 Don't build the GUI early
Every project that built a fancy GUI early ended up with a GUI that doesn't reflect the actual data flows because the data flows changed underneath it. CLI first, then TUI when you understand the data, then GUI when you understand the user.

### 3.4 Don't try to write your own scanner
You will not out-engineer nmap, subfinder, nuclei, ffuf, sqlmap. The agent's job is to **decide which tool to run, parse the output intelligently, and chain results**. Wrap the existing tools in safe subprocess calls. This is also a CEH-aligned skill — the cert tests *use* of these tools.

### 3.5 Don't try to be fully autonomous
Full autonomy is a research goal, not a product. The best published commercial systems (Penligent, Strix) all have HITL. Your differentiator is **safe, auditable, semi-autonomous** — that's the real frontier.

### 3.6 Don't skip offline dev mode
Your Colab budget is 4 hours/day. If you debug your ReAct loop with real LLM calls you'll burn that in two debugging sessions. Build a `MockLLM` from day 1 that returns canned responses for known prompts. This is non-negotiable for your situation.

### 3.7 Don't fight the small-model reality
Gemma 4 4B / Qwen3 4B will fail in interesting ways:
- They sometimes emit malformed JSON for tool calls.
- They sometimes hallucinate tool names.
- They sometimes loop ("call tool, see output, call same tool, see same output, repeat").

Design for these failure modes from the start: schema validation on tool calls with retry-with-correction, a tool-name whitelist with fuzzy matching for typos, a loop detector (same tool + same args twice in a row = abort step).

### 3.8 Don't use LangChain "just for the abstraction"
You explicitly said no LangChain/LangGraph/CrewAI. That's the right call for this project. Every layer of abstraction you add is a layer you don't understand. The ReAct loop you write yourself in 80 lines is more debuggable than any framework's 8000-line equivalent. (Note: this is project-specific advice. In a job context where shipping matters more than learning, frameworks are usually the right call.)

---

## 4. Gaps in the Existing Landscape

What none of the existing projects do well, and what AutoRedTeam can therefore differentiate on:

1. **True offline-first.** Most projects nominally support Ollama but their docs and defaults assume OpenAI. AutoRedTeam should be designed Ollama-first and have working examples for the Colab-tunnel setup specifically.
2. **Honest small-model design.** Most projects are tested on GPT-4o; performance on 4B models is an afterthought. AutoRedTeam should be designed *for* a 4B model from the start (shorter prompts, stricter output schemas, more retries, smaller context windows).
3. **Reproducible evidence chains.** A few projects log traces, but few link finding → action → PoC → approval as a coherent record. This is also what makes the project portfolio-impressive.
4. **Learning-friendly code.** None of the production frameworks are readable end-to-end. AutoRedTeam can be a system someone *learns* the field from. Heavy comments, single-purpose modules, no premature abstraction.
5. **Call-budget awareness.** Nobody publishes "we used N LLM calls for this engagement." AutoRedTeam should track and report this — it's both a useful operational metric and a meaningful research artifact.

---

## 5. Model & Hardware Notes (Anagh-specific)

### 5.1 Colab-Ollama-tunnel reality
Treating it as "local Ollama at a stable endpoint" works. Two practical caveats:

- The 4-hour daily window is a hard constraint. Design for a **MockLLM** in dev and a **call-budget tracker** at runtime that warns at 75% and aborts at 100%.
- Colab disconnects mid-session sometimes. Build retries with exponential backoff into the LLM client. Treat LLM calls like network calls (because they are).

### 5.2 Model selection for tool calling (2026 data)
From recent benchmarks (J.D. Hodges' 2026 eval, Docker's tool-calling eval, Berkeley FCL):

- **Qwen3 4B** consistently outperforms much larger models on tool calling (~3.4 GB, scored above 18 GB GLM-4.7-Flash).
- **Gemma 3 4B QAT** (Google's quantization-aware variant) is solid for instruction following.
- **Gemma 4 family** has native function calling support.
- "Tool-calling specialist" models (xLAM-2 8B, Hammer 2.1 7B) underperformed in practice despite leaderboard rankings.

Recommendation: stick with Gemma 4 4B (since you have the Colab access) but keep Qwen3 4B installed locally as a fallback for offline dev. Test both at Phase 2 exit and pick whichever handles your actual prompt patterns better — don't trust generic benchmarks.

### 5.3 Context budgeting for 4B models
Realistic working context for a 4B model in agent loops: **~4-6k tokens of useful content** (much less than the technical max). Implications:

- PTT must be compact (use abbreviations: `[D]`, `[P]`, `[B]` for done/pending/blocked).
- Tool output must be summarised before re-entering the loop (raw nmap output is too big).
- RAG retrievals should be hard-capped at ~2k tokens of context.
- Conversation history should be aggressively summarised after every ~5 turns.

---

## 6. Recommended Reading List

**Must-read papers (in order):**
1. PentestGPT (Deng et al., USENIX '24) — `arxiv.org/abs/2308.06782`
2. LLMs as Hackers: Autonomous Linux Privilege Escalation Attacks (HackingBuddyGPT team) — `arxiv.org/abs/2310.11409`
3. AGENTIF: Benchmarking Instruction Following in Agentic Scenarios — `arxiv.org/abs/2505.16944`

**Must-read code (in order):**
1. Simon Willison's 100-line ReAct (TIL post) — the simplest viable agent.
2. `mattambrogi/agent-implementation` — clean Python ReAct.
3. `ipa-lab/hackingBuddyGPT` — for the use-case pattern and SQLite trace schema.
4. `antoninoLorenzo/AI-OPS` — for the Ollama-Colab guide and the small-model design choices.
5. `aliasrobotics/cai` — skim only, for the agent + handoff + HITL primitives.

**Bug-bounty methodology references:**
- `amrelsagaei/Bug-Bounty-Hunting-Methodology-2025` — the workflow the agent should be modelled on.
- DEFCON 32 Bug Bounty Village workshop notes — `R-s0n/bug-bounty-village-defcon32-workshop`.

**Knowledge base sources to ingest into RAG:**
- HackTricks (markdown export available)
- GTFOBins (markdown)
- OWASP Top 10 (web + API)
- NVD CVE data feeds (JSON)
- PayloadsAllTheThings (markdown)
- MITRE ATT&CK (STIX/JSON)
- Public bug bounty write-ups (HackerOne hacktivity, Pentester Land)

---

## 7. Synthesis: How These Ideas Land in AutoRedTeam

Mapping research → AutoRedTeam design choices:

| Research source | Idea | How it lands |
|---|---|---|
| PentestGPT | Pentesting Task Tree | Phase 4 — orchestrator state |
| PentestGPT | Reasoning/Generation/Parsing roles | Phase 5 — implemented as prompt-switching in one model, not three sessions |
| HackingBuddyGPT | Use-case module pattern | Phase 5 — each worker = its own file |
| HackingBuddyGPT | SQLite trace schema | Phase 0 — built into the foundation |
| HackingBuddyGPT | GTFOBins/HackTricks RAG | Phase 3 — exact same KB |
| CAI | OpenTelemetry-style traces | Phase 6 — when we do safety + observability |
| CAI | Cost/execution caps | Phase 0 — call-budget tracker is foundational |
| Strix | Every finding needs a PoC | Phase 7 — finding schema requires PoC field |
| Penligent | Deny-by-default intents | Phase 6 — safety layer architecture |
| Nebula | Engagement folders | Phase 0 — directory structure decision |
| PentestAgent | Mode commands (`/assist`, `/agent`) | Phase 4 — CLI command shape |
| METATRON | Single-target, full-history | Phase 0 — scope decision |
| AI-OPS | Ollama-Colab pattern | Phase 0 — reference their guide |
| Bug bounty methodology guides | Recon → Discovery → Enum → Test → PoC → Report | Phase 7 — worker specialisations |

The detailed phase-by-phase plan is in `AUTOREDTEAM-ROADMAP.md`.

---

## 8. Closing Note

The space has matured enormously in the last 18 months. CAI in particular is genuinely impressive and worth using if your goal is bug bounty. AutoRedTeam's value prop is therefore not "we beat CAI" — it's "we *understand* what CAI does, line by line, and we built it ourselves to a defensible standard." That's a portfolio piece that survives any interview question, and it's a learning journey that gives you actual ML/agent engineering chops, not just framework familiarity.

The plan in the roadmap reflects this. Slow, deliberate, every line understood, every architectural choice justified by something in this report.
