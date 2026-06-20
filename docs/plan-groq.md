# ClawBounty - Full Project Plan

**Project Name:** ClawBounty  
**Status:** Planning & Build Phase (April 2026)  
**Goal:** Build a **fully custom, local, offline agentic AI system** for automating bug bounty hunting from scratch.  
**Why this project?** Portfolio piece that proves senior-level skills in AI agents, cybersecurity automation, prompt engineering, RAG, and red-team tooling. No external frameworks like OpenClaw — everything is under your control.

## 1. Project Vision
ClawBounty is a self-contained agentic AI that runs entirely in your Kali Linux VM (Windows host).  
It uses **local Ollama Gemma 4 4B** as the brain.  
It performs real bug bounty workflows (recon → enumeration → scanning → safe exploitation (with human approval) → reporting) using only native Kali CLI tools.  
It includes **RAG** for up-to-date CVEs, attack frameworks, and real write-ups so the AI never hallucinates.  
Interfaces: CLI (first), modern TUI (live dashboard in terminal), and later a web GUI.

**Key Constraints (non-negotiable):**  
- 100% offline / local only  
- Strict scope enforcement (never scans out-of-scope)  
- Human-in-the-Loop (HITL) for any exploit or destructive action  
- Full audit logging  
- Built step-by-step so you learn every part

## 2. Tech Stack (All Local & Lightweight)
- **LLM:** Ollama + Gemma 4 4B (default model)
- **Agent Framework:** LangGraph (stateful ReAct loops) + custom Python classes
- **RAG:** LangChain + ChromaDB + Ollama embeddings (nomic-embed-text or Gemma embedding variant)
- **CLI:** Typer
- **TUI:** Textual (modern terminal UI with live logs, status, input)
- **GUI (Phase 8):** Gradio (web dashboard)
- **Tool Execution:** Python `subprocess` with strict sandboxing and scope checks
- **Data:** NVD CVE feeds, HackTricks MDs, OWASP, MITRE ATT&CK, PTES/OSSTMM, real BB reports
- **Version Control:** Git + GitHub (public repo for portfolio)
- **Testing:** Safe lab targets (testphp.vulnweb.com, DVWA, etc.)

## 3. Core Architecture
- **Orchestrator Agent** – Breaks targets into phases, enforces scope, routes to specialists
- **Specialist Agents** (hierarchical):
  - Recon Agent
  - Enumeration/Scanner Agent
  - Exploitation Agent (HITL only)
  - Reporter Agent
- **Memory:** Persistent ChromaDB RAG + JSON session logs
- **Tool Layer:** Safe wrappers for nmap, subfinder, amass, httpx, ffuf, nuclei, sqlmap, gobuster, etc.
- **Safety Layer:** Scope validator, command sanitizer, approval gates, rate limiting

## 4. Full Phased Build Plan (Test After Each Phase)

### Phase 0: Project Skeleton (1 hour)
- Create Git repo in `~/ClawBounty`
- Add README.md (this file), requirements.txt, .gitignore
- Create folder structure: `core/`, `agents/`, `tools/`, `rag/`, `ui/`, `logs/`, `tests/`
- Install base dependencies
- **Deliverable:** Working `python -m clawbounty --help` command
- **Test:** Run skeleton and commit to Git

### Phase 1: RAG Brain (2-3 hours)
- Download NVD CVE feeds + manual MD files (HackTricks, OWASP, MITRE, PTES)
- Build ChromaDB index with Gemma-compatible embeddings
- Create `query_rag(query)` function
- **Deliverable:** `rag_pipeline.py` that can answer "Show latest PHP CVEs and nuclei templates"
- **Test:** Run sample queries and verify relevance

### Phase 2: Core Agent Loop (3-4 hours)
- Build LangGraph ReAct loop (Reason → Tool Call → Observe)
- Simple Python class `ClawBountyAgent`
- Basic prompt engineering for bug bounty context
- **Deliverable:** Agent can take a target + scope and output a phased plan
- **Test:** Run on a dummy target and see clean plan output

### Phase 3: Kali Tool Integration (4-5 hours)
- Safe wrappers in `tools/` for all major Kali tools
- Scope checker before every `subprocess` call
- Logging to `logs/<target>/`
- **Deliverable:** Agent can call `nmap -sV` or `subfinder` safely and return parsed output
- **Test:** Recon phase on safe lab target

### Phase 4: CLI + TUI Interface (3-4 hours)
- Typer CLI commands: `clawbounty hunt <target> --scope example.com`
- Textual TUI with live status, log viewer, target input, phase progress
- **Deliverable:** Full CLI/TUI that runs the agent interactively
- **Test:** Complete a full recon run via terminal

### Phase 5: Hierarchical Agents + Memory (4-6 hours)
- Implement Orchestrator + 4 specialist agents
- Persistent memory across sessions
- RAG integration into every agent step
- **Deliverable:** End-to-end workflow with agent handoffs
- **Test:** Run full pipeline on lab target

### Phase 6: Safety, Logging & HITL (3 hours)
- Strict scope enforcement
- Human approval prompts before exploitation
- Full audit logs + report generation (Markdown + JSON)
- **Deliverable:** Production-ready safety layer
- **Test:** Attempt out-of-scope command → should be blocked

### Phase 7: End-to-End Testing & Polish (4-6 hours)
- Test on multiple lab targets
- Improve prompts based on failures
- Add error recovery
- **Deliverable:** Demo script + video recording for portfolio
- **Test:** Successful full bounty simulation

### Phase 8: GUI Dashboard + Portfolio Finish (4-5 hours)
- Gradio web UI (live agent view, logs, charts, one-click hunts)
- Architecture diagram (draw.io or Mermaid)
- Detailed README with "Lessons Learned" section
- Docker setup for easy sharing
- GitHub Actions for basic tests
- **Deliverable:** Ship-ready repo

## 5. Timeline Estimate
- If you do 1-2 phases per session: **4-6 weeks**
- Total learning payoff: Deep understanding of agents, RAG, prompt engineering, secure tool execution

## 6. Success Criteria
- Agent runs completely offline in Kali VM
- Can handle a real bug bounty workflow on a lab target
- Repo looks professional (clean code, docs, diagrams)
- You can explain every line during interviews

## 7. Next Step
Run this command in your Kali VM right now:

```bash
mkdir -p ~/ClawBounty && cd ~/ClawBounty && git init