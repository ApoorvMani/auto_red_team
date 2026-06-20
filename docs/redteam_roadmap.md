# Agentic AI RedTeam — Build & Learn Roadmap

> **Goal:** Build a working agentic AI red-team system from scratch while learning CEH, Python, AI/ML, RAG, MCP, and agent architectures deeply. Every line written is understood.
>
> **Pace:** ~24 hours/week, no deadline. Quality over speed.
> **Style:** Layered "from scratch" — use libs first (understand every line), then reimplement, then optionally go to the metal.
> **Mode:** Walk-through-code-line-by-line with the assistant.

---

## Guiding Principles

1. **Always have something that runs.** Every phase ends with a working artifact, even if ugly.
2. **Understand every line.** No copy-paste. You type it, the assistant explains every character.
3. **Break things on purpose.** After building, we deliberately break it to see *why* the design exists.
4. **CEH theory lands when it's needed.** We don't pre-study CEH modules — we hit them when we're building the matching component, so theory and practice reinforce each other.
5. **Layered depth.** Layer 1 = use libs + understand. Layer 2 = reimplement minimal versions. Layer 3 = metal-level (transformers, training) — optional dessert.

---

## The 7 Phases

### Phase 0 — Foundations
**Theme:** Get the brain and the machine ready. First contact with an LLM from code.

**You'll learn:**
- Python basics *through the lens of what we'll actually use* (variables, functions, dicts, list comprehensions, error handling, virtual envs, pip)
- What an LLM call actually is: tokens, prompts, completions, temperature, system vs user messages
- HTTP requests in Python (because that's all an LLM API call is)
- How Ollama exposes models over HTTP
- Project structure, `.env` files, secrets hygiene

**You'll build:**
- A clean Python project skeleton in your Kali VM
- A 30-line script that sends a prompt to your Ollama instance and prints the response
- A slightly fancier version that streams the response token by token

**CEH tie-in:** None yet — pure foundations.

**Exit criteria:** You can explain every line of your script and modify it without help.

**Estimated time:** 1–2 weeks.

---

### Phase 1 — Your First Dumb Agent
**Theme:** Build the simplest possible "agent" — a loop. Understand why it's not enough.

**You'll learn:**
- What a conversation history actually is (it's just a list of dicts)
- Why LLMs are stateless and what "context window" means
- The agent loop pattern: perceive → think → act → repeat
- Token counting and why it matters for cost/performance
- Prompt engineering basics (system prompts, role definition)

**You'll build:**
- A REPL-style chat agent that maintains conversation history in memory
- A "CEH study buddy" persona — your first real use case
- A token counter so you can see context grow
- Deliberate breakage: blow past the context window and watch it forget

**CEH tie-in:** Use the agent to quiz you on **Module 1: Introduction to Ethical Hacking** (terminology, methodology, legal basics).

**Exit criteria:** You understand why a stateless LLM + a list of messages = "memory," and why that memory is fragile.

**Estimated time:** 1 week.

---

### Phase 2 — Giving It Tools
**Theme:** The agent stops just talking and starts *doing*. This is the moment "agent" means something.

**You'll learn:**
- Function calling / tool use (what it is mechanically — JSON in, JSON out)
- How to describe a tool to an LLM so it picks the right one
- Subprocess in Python (running shell commands safely)
- Parsing structured output from messy CLI tools
- The difference between "the LLM decides" and "the code decides" (and why this matters for security)
- Sandboxing basics — why you NEVER `eval()` LLM output

**You'll build:**
- A tool registry (Python dict of functions the agent can call)
- Tool #1: `read_file` — agent can read files you point it at
- Tool #2: `run_command` — agent can run *whitelisted* shell commands
- Tool #3: `nmap_scan` — agent runs nmap and parses output
- An agent loop that picks tools, calls them, feeds results back to the LLM, and decides what to do next

**CEH tie-in:** **Module 2: Footprinting & Reconnaissance** + **Module 3: Scanning Networks**. You learn nmap properly *because you're teaching the agent to use it*. We'll set up DVWA or a local target box to scan.

**Exit criteria:** Your agent can be told "scan this IP and tell me what's interesting" and it actually does it end-to-end.

**Estimated time:** 2–3 weeks.

---

### Phase 3 — Memory (the big AI/ML phase)
**Theme:** Fix the forgetting problem. This is where you actually learn the AI/ML side.

**You'll learn:**
- Why JSON file memory works and where it breaks
- SQL basics + SQLite for structured memory (sessions, tool calls, findings)
- What an **embedding** actually is (a vector of numbers representing meaning)
- Cosine similarity and why it's the workhorse of semantic search
- **RAG (Retrieval Augmented Generation)** — what it is, why it exists, when it helps and when it doesn't
- Chunking strategies (and why naive chunking is bad)
- Vector databases — what they do, what they don't do
- Token budget management — the "90% savings" claim, demystified

**You'll build:**
- **3a:** Memory v1 — dump everything to a JSON file. Watch it explode.
- **3b:** Memory v2 — SQLite schema for sessions, messages, findings. Query it from the agent.
- **3c:** Memory v3 — *write your own tiny vector store from scratch* (a Python list of (vector, text) tuples + a cosine similarity function). ~50 lines. This is the "aha" moment for embeddings.
- **3d:** Memory v4 — swap your toy vector store for **Chroma**. Same interface, real performance.
- **3e:** A retrieval pipeline: query → embed → search → top-k results → inject into prompt → LLM answer.
- A CEH knowledge base: ingest CEH study notes, ask the agent questions, get cited answers.

**CEH tie-in:** **Module 5: Vulnerability Analysis** (we'll RAG over CVE descriptions and exploit-db entries).

**Exit criteria:** You can explain in your own words: "what is an embedding, what is RAG, why does it save tokens, when does it fail." And you have a working one.

**Estimated time:** 3–4 weeks. This is the densest phase.

---

### Phase 4 — MCP (Model Context Protocol)
**Theme:** Now that you've built tools and memory the hard way, MCP will click as "oh, it's just a standard."

**You'll learn:**
- What MCP actually is — a protocol for exposing tools/resources/prompts to LLMs
- Why standards matter (tool reusability across agents)
- Client-server architecture for agent tools
- JSON-RPC basics
- How MCP differs from raw function calling

**You'll build:**
- A minimal MCP server in Python that exposes one tool (e.g., `whois_lookup`)
- An MCP client in your agent that connects to it
- Connect to a real existing MCP server (e.g., a filesystem one)
- Refactor your Phase 2 tools into MCP servers

**CEH tie-in:** Light — we'll wrap a recon tool as an MCP server for the practical exercise.

**Exit criteria:** You can write an MCP server and connect to it from your agent without help.

**Estimated time:** 1–2 weeks.

---

### Phase 5 — The Real Red-Team Modules
**Theme:** Now we build the actual product. Each module = one CEH chapter coming alive.

**Modules to build (each is its own mini-phase):**

1. **Recon module** — passive + active reconnaissance, subdomain enum, OSINT
   - CEH: Footprinting (deep dive), Module 8: Sniffing
2. **Scanning & enumeration module** — port scans, service detection, banner grabbing
   - CEH: Module 4: Enumeration
3. **Vulnerability analysis module** — CVE matching, version checking, automated triage
   - CEH: Module 5: Vulnerability Analysis (deep dive)
4. **Web exploitation module** — start with DVWA, then OWASP Juice Shop
   - CEH: Module 14: Hacking Web Applications, Module 15: SQL Injection
5. **Reporting module** — agent generates structured pentest reports from findings
   - CEH: Reporting standards

**You'll learn:**
- Real bug-bounty workflow
- How to chain agent actions into multi-step workflows
- Findings deduplication (because agents are noisy)
- Severity scoring (CVSS basics)
- Report generation with templates

**You'll build:** A genuinely useful semi-autonomous red-team agent that you can point at a target and get a report from.

**Exit criteria:** You run it on a real (authorized) target and get useful output you'd actually submit.

**Estimated time:** 6–10 weeks. This is the longest phase because it's the actual product.

---

### Phase 6 — Dashboard + Orchestration
**Theme:** Make it feel like a system, not a script.

**You'll learn:**
- Web frameworks (FastAPI for the backend, simple HTML/HTMX or React for the frontend)
- WebSockets for live agent output
- Multi-agent coordination patterns (orchestrator + workers)
- Job queues
- Logging, metrics, observability for agents

**You'll build:**
- A web dashboard showing active scans, findings, agent thoughts in real time
- An orchestrator that runs multiple specialized agents (recon agent, exploit agent, report agent)
- A findings database with search and filtering
- Optional: Discord/Telegram notifications

**CEH tie-in:** This is when we revisit the higher CEH modules — Module 18 (IoT), 19 (Cloud), 20 (Cryptography) — because the system is now mature enough to extend into them.

**Exit criteria:** It looks and feels like a real product. You'd demo it in a job interview.

**Estimated time:** 4–6 weeks.

---

### Phase 7 — Down to the Metal (Optional Dessert)
**Theme:** Now that the system is real and useful, satisfy the "I want to understand transformers" itch.

**You'll learn:**
- Tokenizers (BPE) — implement a tiny one
- The transformer architecture — attention, multi-head, positional encoding
- Build a tiny GPT from scratch in PyTorch (Karpathy nanoGPT-style)
- Train it on a small dataset
- Fine-tuning basics — LoRA, QLoRA
- Why model selection matters for agentic work (instruction following vs raw capability)

**You'll build:**
- A ~200-line transformer from scratch
- A trained toy model on CEH text or pentest reports
- Optional: fine-tune a small open model (Qwen 0.5B or similar) on red-team data

**CEH tie-in:** None — this is pure ML.

**Exit criteria:** You understand what's *inside* the LLMs you've been calling all this time.

**Estimated time:** 4–8 weeks if you choose to do it. Skippable.

---

## Total Time Estimate

At 24 hrs/week:
- **Phases 0–5 (the actual product):** ~4–6 months
- **Phase 6 (the polish):** +1–1.5 months
- **Phase 7 (optional metal):** +1–2 months

So **6–9 months** for the full thing including dessert. Faster if you binge, slower if life happens. No rush — depth over speed.

---

## Tooling Stack (committed as we go, not all at once)

| Layer | Tool | Phase introduced |
|---|---|---|
| Language | Python 3.11+ | Phase 0 |
| LLM backend | Ollama (external, via URL in `.env`) | Phase 0 |
| Models | Start with Qwen2.5-Coder or Gemma3, swap freely | Phase 0 |
| Structured storage | SQLite | Phase 3 |
| Vector storage | Custom (toy) → Chroma | Phase 3 |
| Tool protocol | Raw function calling → MCP | Phase 2 → 4 |
| Web framework | FastAPI | Phase 6 |
| Target practice | DVWA, OWASP Juice Shop, HackTheBox | Phase 2 onward |
| Version control | Git + GitHub (private repo) | Phase 0 |

---

## CEH Module Coverage Map

| CEH Module | Where it lands |
|---|---|
| 1. Intro to Ethical Hacking | Phase 1 (study buddy) |
| 2. Footprinting & Recon | Phase 2 + Phase 5.1 |
| 3. Scanning Networks | Phase 2 + Phase 5.2 |
| 4. Enumeration | Phase 5.2 |
| 5. Vulnerability Analysis | Phase 3 + Phase 5.3 |
| 6. System Hacking | Phase 5 (advanced) |
| 7. Malware Threats | Phase 5 (advanced) |
| 8. Sniffing | Phase 5.1 |
| 9. Social Engineering | Side reading |
| 10. Denial of Service | Side reading |
| 11. Session Hijacking | Phase 5.4 |
| 12. Evading IDS/Firewalls/Honeypots | Phase 5 (advanced) |
| 13. Hacking Web Servers | Phase 5.4 |
| 14. Hacking Web Applications | Phase 5.4 |
| 15. SQL Injection | Phase 5.4 |
| 16. Hacking Wireless | Side reading |
| 17. Hacking Mobile | Side reading |
| 18. IoT Hacking | Phase 6 |
| 19. Cloud Computing | Phase 6 |
| 20. Cryptography | Phase 6 |

---

## What "Done with a Phase" Looks Like

Each phase ends with a **review session** where:
1. You explain the phase back to the assistant in your own words.
2. You modify the code without help to prove you understand it.
3. We deliberately break something and you fix it.
4. We commit clean code to git with a tagged release (`phase-1-complete`, etc.).
5. We update this roadmap with notes/lessons learned.

---

## Next Action

**Phase 0, Session 1.** Topics:
1. Confirm Python 3.11+ in your Kali VM
2. Set up project directory + venv + git repo
3. `.env` file with your Ollama URL
4. Write the first 10 lines of Python that talk to Ollama
5. Every character explained

When you're ready, just say "let's start Phase 0" and we go.
