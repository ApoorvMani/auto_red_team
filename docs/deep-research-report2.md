# Executive Summary  
Building **AutoRedTeam** – a fully offline, agentic bug‑bounty system on Kali Linux – requires integrating local LLMs (Ollama’s Gemma 4 4B) with standard pentesting tools in a safe, orchestrated pipeline. We surveyed existing AI pentesting frameworks (Strix, PentAGI, PentestGPT, Shannon, CAI, etc.)【70†L1-L4】【10†L265-L273】 and academic research (ReAct agents【35†L90-L98】, agentic RAG【47†L51-L59】, security studies【30†L12-L19】【66†L105-L113】). Key insights: agents should interleave reasoning and action (ReAct)【35†L90-L98】; use RAG (ChromaDB + embeddings) to ground decisions; employ hierarchical orchestration (e.g. a high‑level planner invoking Recon/Scan/Exploit sub-agents, as in CAI【68†L1-L4】); and enforce **strict security/HITL controls** (sandboxing, logging, user approval for dangerous ops【30†L12-L19】【66†L105-L113】).  

We propose an **incremental build plan** (8 phases) with testable checkpoints: from data ingestion (phase 1) through core agent loop (phase 2), tool wrappers (3), CLI/TUI (4), multi-agent hierarchy (5), safety/HITL (6), end‑to‑end testing (7), to a GUI/dashboard and polishing (8). Each phase has clear goals (e.g. ingest CVE/HackTricks into a ChromaDB, implement a basic ReAct loop with Gemma, wrap Kali tools via Python) and example prompts/commands to exercise functionality. 

Below we detail: a comparison of relevant open‑source projects; research background (ReAct, RAG, HITL); an inventory of Kali tools with safe subprocess wrappers (with code snippets); RAG architecture options for a 4 GB GPU; integration trade‑offs (custom CLI vs frameworks like OpenClaw); security/scope enforcement best practices; and the phased roadmap with sample code templates, tables, and diagrams.

## Agentic Bug‑Bounty Frameworks (GitHub/GitLab)  
Several open-source projects attempt AI‑driven pentesting. Table below compares key examples by popularity, license, language and maturity:

| **Project (Link)**            | **Stars** | **License**   | **Language**          | **Description**                                                                                       |
|------------------------------|----------:|---------------|-----------------------|-------------------------------------------------------------------------------------------------------|
| **Strix** (usestrix/strix)【70†L1-L4】   | 23.9k    | Apache‑2.0    | Python                | *Multi-agent AI pentester:* “full hacker toolkit out of the box”, teams of agents, PoC-driven, CLI【70†L1-L4】.  
| **PentAGI** (vxcontrol/pentagi)【10†L265-L273】 | 14.9k    | MIT           | Go, TypeScript       | *Autonomous multi-agent pentest:* integrates 20+ tools (nmap, Metasploit, sqlmap…) in sandboxed Docker【10†L265-L273】.  
| **PentestGPT** (GreyDGL/PentestGPT)【10†L271-L278】 | 12.6k    | MIT           | Python, HTML         | *LLM-powered pentest framework:* guides and automates pentesting tasks interactively (web/CTF)【10†L271-L278】.  
| **Shannon** (KeygraphHQ/shannon)【50†L1-L4】   | 38.3k    | AGPL‑3.0      | TypeScript, JavaScript | *White-box AI pentester:* analyzes source code for web/API vulns and executes real exploits【50†L1-L4】.  
| **PentestAgent** (GH05TCREW/pentestagent)【10†L275-L282】 | 2.0k     | MIT           | Python               | *Black-box security testing:* focused on bug bounty and red‑team workflows【10†L275-L282】.  
| **CAI** (aliasrobotics/CAI)【68†L1-L4】        | 8.1k     | MIT†          | Python               | *Cybersecurity AI framework:* modular agents/orchestrator to semi‑automate recon → exploit → report, “bug bounty‑ready”【68†L1-L4】.  

Each project varies in approach and maturity. Strix (very popular, Python) and Shannon (the most stars, TypeScript) are feature-rich commercial‑grade systems, but rely on cloud LLMs. PentAGI and PentestGPT provide extensive tools integration. CAI (the Cybersecurity AI framework【68†L1-L4】) emphasises modular agent design and logging. While instructive, these are mostly cloud/API‑based; AutoRedTeam’s goal is to replicate *such capabilities fully offline*. We draw lessons from them (tool integration, agent patterns) but plan to build a lightweight custom framework from scratch (per user preference).

## Relevant Research: Agents, RAG, ReAct, Safety  
**ReAct agents:** The ReAct paradigm【35†L90-L98】 interleaves chain‑of‑thought reasoning with concrete actions. That is, the LLM “thinks aloud” then calls a tool, iteratively. This synergy (reasoning aids planning, actions gather fresh info) greatly improves reliability on complex tasks【35†L90-L98】. AutoRedTeam will use a ReAct loop: e.g. *“Thought: I should scan open ports. Action: nmap -sV 192.168.1.1”*. 

**Retrieval-Augmented Generation (RAG):** To avoid hallucinations, we’ll equip Gemma with relevant knowledge via vector search. For instance, a persistent ChromaDB index can store CVE descriptions, HackTricks notes, OWASP guidance, MITRE ATT&CK tactics, real bug‑bounty writeups, etc. During the loop, Gemma can retrieve grounding facts.  Recent work (e.g. CyberRAG【47†L51-L59】) shows an *agentic* RAG: a central LLM orchestrates multiple specialized classifiers and runs an **iterative retrieve-and-reason loop** over a domain KB【47†L51-L59】. We’ll adopt a simpler version: at each step query our vector DB and feed relevant snippets back to the agent.

**Hierarchical multi-agents:** Effective designs use layered agents. For example, CAI and others split tasks: an *orchestrator agent* plans high-level strategy, invoking Recon, Scan, Exploit, and Reporter sub-agents as needed【68†L1-L4】. This “divide and conquer” improves focus and auditability. We aim to implement a similar hierarchy using Python classes (simple scheduler calling subroutines), rather than a monolithic loop.

**Safety and HITL:** Autonomous agents enlarge the attack surface【29†L145-L154】. Notably, “Human-in-the-loop (HITL) gates” are advised: e.g. **require manual approval** before any destructive operation (exploits, password attacks)【30†L12-L19】. Also use sandboxing, least-privilege execution, tamper-evident logging, and quotas【30†L12-L19】. For instance, before running a potential exploit, prompt the user: *“This may crash the target. Proceed? [y/N]”*. Cisco researchers warn that frameworks like OpenClaw can literally run arbitrary shell commands, read/write files, and execute scripts – making security crises if misused【66†L105-L113】. We will *not* embed any external agent frameworks like OpenClaw or rely on cloud APIs; instead, we carefully wrap each tool and enforce scope on targets.

> **Key citations:** ReAct agents【35†L90-L98】, agentic RAG【47†L51-L59】, hierarchical agents【68†L1-L4】, and agentic-AI security recommendations【30†L12-L19】【66†L105-L113】.

## Kali Toolset & Safe Automation  
AutoRedTeam will leverage Kali’s built-in tools for each stage. Here are core tools and automation patterns:

- **Nmap** – network/port scanner. *“Nmap (‘Network Mapper’) is a free and open source utility for network discovery and security auditing”*【53†L1-L4】. Use commands like `nmap -sS -sV example.com` for recon. Wrap via Python (e.g. `subprocess.run(['nmap', '-oN', 'out.txt', target])`).  
- **Subdomain discovery:** Tools like *Subfinder* (ProjectDiscovery) or *Amass* (OWASP) for DNS enumeration. OWASP Amass “performs network mapping of attack surfaces and external asset discovery using open source info gathering”【55†L319-L324】. Example: `amass enum -d example.com`.  
- **Vulnerability scanners:** *Nuclei* scans targets against thousands of vulnerability templates.  It “uses a vast templating library to scan applications, cloud infrastructure, and networks to find vulnerabilities”【57†L21-L24】. Usage: `nuclei -u http://example.com -t ~/nuclei-templates`.  
- **Web fuzzers:** *FFUF* (Fuzz Faster U Fool) is “a fast web fuzzer (Go) for directory/virtual host discovery and GET/POST parameter fuzzing”【59†L69-L72】. E.g. `ffuf -u http://example.com/FUZZ -w wordlist.txt`.  
- **Exploitation tools:** *SQLmap* automates SQL injection; it “automates the process of detecting and exploiting SQL injection flaws and taking over database servers”【61†L10-L14】. Typical: `sqlmap -u "http://target/vuln.php?id=1" --batch`. Metasploit can be called for known exploits.  

For each tool, we’ll write **safe wrappers** in Python. Example snippet:  
```python
import subprocess, shlex

def safe_run(cmd, timeout=300):
    """Run a shell command safely (no shell=True)."""
    try:
        result = subprocess.run(shlex.split(cmd),
                                capture_output=True, text=True,
                                timeout=timeout, check=True)
        return result.stdout
    except subprocess.TimeoutExpired:
        print(f"Command timed out: {cmd}")
        return ""
    except Exception as e:
        print(f"Error running '{cmd}': {e}")
        return ""
```
Use it as: `output = safe_run(f"nmap -sV {target_ip}")`. This avoids shell injections and limits runtime.

We will enforce scope by sanitizing inputs (no `;` or unexpected flags) and by maintaining a whitelist of allowed targets/IPs. **Audit logs** will record every tool command and result (with timestamps) to an append‑only log file for review.

## RAG Architecture with Local Gemma 4 (4GB VRAM)  
**Vector DB:** We choose **ChromaDB** (open-source) for local embeddings storage. We can load e.g. NVD CVE JSON, OWASP Top10, HackTricks pages, common bug-bounty writeups, and embed them. Ollama provides an embedding model (`embeddinggemma`) compatible with Gemma【63†L125-L134】. Example pipeline (Python):  
```python
from ollama import Ollama
import chromadb

ollama = Ollama()
docs = ["CVE-2025-XXXX: Sample vuln description", ...]  # List of docs
embeddings = ollama.embed(model='embeddinggemma', input=docs)  # L2-normalized vectors
client = chromadb.Client()
col = client.create_collection('vuln_db')
col.add(documents=docs, ids=[f"id{i}" for i in range(len(docs))],
        embeddings=embeddings['embeddings'])
```
At query-time, we pass the agent’s query or observation to ChromaDB to retrieve top-k relevant chunks, and supply those as context to Gemma. This ensures the agent “knows” up-to-date vulnerability info without hallucinating.

**VRAM limits:** A 4 GB GPU is tight for Gemma 4. We will likely run Gemma on CPU (slower) or use smaller batch sizes. The memory-intensive part is embeddings (also run CPU or small chunks). If Gemma 4 cannot fit, alternatives include quantisation or using a slightly smaller model (e.g. qwen3, if installed). The user’s machine may swap, so planning short prompts is wise. For embedding, smaller models like `all-minilm` (384D) could be used to reduce size【63†L125-L134】.

**Memory strategy:** Aside from RAG, the agent can maintain a short-term “working memory” of past steps. One option is a simple list of previous actions/responses to include in the prompt. Persistent memory is handled by Chroma (long-term facts). We will periodically prune or summarise context to stay within Gemma’s token limit.

> **Architecture diagram:** The agent loop will orchestrate LLM ↔ Chroma ↔ Tools (see below).

## Integration Patterns: CLI vs Frameworks  
We will implement all logic in Python calling CLI tools, rather than rely on frameworks like LangChain, LangGraph or OpenClaw. 

- **Custom CLI wrappers:** Writing our own subprocess wrappers (as above) gives full offline control and auditability. It avoids hidden behavior and network calls. We can log every subprocess invocation for transparency. For example, a `typer` command might run `ffuf` or `nmap` internally and parse the output for the agent.
- **LangChain/LangGraph etc.:** These could help with agent orchestration and RAG, but they add dependencies and often expect API keys. The user specifically prefers building from first principles. We will borrow ideas (e.g. prompt templates, ReAct loop structure) but code it ourselves.
- **OpenClaw/OpenCode Tools:** These are user-assistant frameworks that integrate LLMs with tools. However, security researchers warn that *“OpenClaw can run shell commands, read and write files, and execute scripts on your machine”* – effectively unlimited access【66†L105-L113】. That is a *security nightmare*, especially since OpenClaw has already leaked API keys【66†L105-L113】. We will avoid such frameworks, relying instead on minimal, auditable code. 

**Integration examples:** The agent might issue text like `!nmap -Pn example.com` in its plan; our loop will catch this and run the actual `nmap`. For prompting, we can guide Gemma with tool descriptions, e.g.:  
```
Tool: nmap [-sC -sV ...] – Network scanner.  
Tool: ffuf [-u URL -w wordlist] – Web fuzzing.  
You are an AI pentester. Task: enumerate subdomains of example.com. Plan and act.
```
This way Gemma reasons about tools in text and we map its output to real commands.

## Security, Legal & Scope Enforcement  
Given the power of an AI pentester, we enforce multiple safeguards: 

- **Scope checks:** Before any scan or exploit, confirm the target is authorised. The CLI should accept a `--scope-file domains.txt`, and every command must match one of those domains/IPs.  
- **Human approval (HITL):** For high-risk actions (e.g. SQL injection, web fuzzing), prompt the user: *“Agent proposes: `sqlmap -u http://target/vuln.php`. Approve? [Y/N]”*. This aligns with recommended *HITL gates*【30†L12-L19】.  
- **Least privilege:** Run tools with minimal options. For example, avoid `-O` OS fingerprinting if not needed. Disable unsafe features in tools if possible. Consider Docker containers for extreme isolation.  
- **Sandboxing:** Optionally run scans in a virtual network or container. For speed, we may skip full containers initially, but running Kali VM already provides some isolation from the host.  
- **Logging:** Maintain an append-only audit log (JSON or plaintext) of all agent prompts, decisions, tool invocations, and outputs. This “tamper-evident” log is critical for post-mortem. (SoK paper emphasizes externalized logging【30†L12-L19】.)  
- **Rate limits/caps:** Limit brute-force or repeated scans (e.g. no more than X requests per minute) to avoid unintended DoS.  
- **Legal notice:** Clearly document that this tool **must only be used on permitted targets**. Include checks (and possibly contact info) to reinforce legality. 

In sum, we follow **best practices**: strict in-scope enforcement, least privilege, kill-switch for runaway loops, and human oversight, as advocated by recent studies【30†L12-L19】【66†L105-L113】. 

---

## Build Roadmap (Phased, Testable)  
We recommend developing **in phases**, each delivering a runnable increment with example commands/tests. Estimated effort (Low/Med/High) is qualitative.  

1. **Phase 1 – Data Ingestion & RAG “Brain” (Med):**  
   - *Goal:* Build the knowledge base. Crawl/download sources: NVD CVE feeds, HackTricks, OWASP Top10, MITRE ATT&CK, major bug-bounty writeups. Parse and chunk into text.  
   - *Components:* Python scripts, ChromaDB client. Possibly use APIs (NVD JSON) or static files.  
   - *Test:* Run a script `python ingest.py --source nvd` to load data. Query the DB: `>>> chromadb.Client().get_collection('cve').query("buffer overflow", n_results=3)` should return relevant CVEs.  
   - *Deliverable:* ChromaDB collections populated with example data (e.g. CVEs for “sql injection”).  
   - *Example Prompt:* Not needed yet.  
   - *Effort:* Medium (data parsing can be fiddly).  

2. **Phase 2 – Core ReAct Agent Loop (Med):**  
   - *Goal:* Implement a basic reasoning loop using Gemma 4. Given a user goal (e.g. “find vulnerabilities on example.com”), the agent should plan steps and iterate.  
   - *Components:* Python code that sends prompts to Gemma (via Ollama CLI or API) and parses “Thought: … Action: … Result: …” responses.  
   - *Test:* Hardcode a prompt:  
     ``` 
     User: "Target: example.com. Perform reconnaissance."  
     ```  
     Ensure the agent outputs a plan and selects a tool. For example, Gemma might say: “Thought: I will run nmap. Action: nmap -Pn example.com”. Our code then executes nmap and appends the output to context, repeating.  
   - *Deliverable:* A loop that reads a target, prints agent’s plan/actions step-by-step.  
   - *Example CLI:* `python main.py --target example.com --task recon`.  
   - *Effort:* Medium (careful prompt engineering and loop logic).  

3. **Phase 3 – Safe Tool Wrappers (Med):**  
   - *Goal:* Integrate Kali tools via our safe wrappers. For each tool (nmap, subfinder, nuclei, ffuf, sqlmap, etc.), implement a Python function that runs it and returns output.  
   - *Components:* The `safe_run` function (see above), plus parsing functions (e.g. extract open ports from nmap XML, or JSON flags if supported). Use tool flags for machine-readable output where possible.  
   - *Test:* After agent issues an action, verify the wrapper runs the correct command and returns expected data. E.g., if agent says “Action: ffuf -u http://example.com/FUZZ -w /usr/share/wordlists/common.txt”, check it finds directories.  
   - *Deliverable:* Ability to call `agent.execute_action("nmap ...")` or `execute_action("sqlmap ...")` and get parsed results.  
   - *Example Code:* (see **Starter Code** below for snippets).  
   - *Effort:* Medium (tool integration can be finicky).  

4. **Phase 4 – CLI Interface (Typer) & TUI (Low):**  
   - *Goal:* Build a user-friendly CLI to interact with the agent. Using Typer, define commands (e.g. `recon`, `scan`, `exploit`, `report`) and global options (`--target`, `--scope`, `--logfile`). The CLI passes tasks to the agent loop.  
   - *Components:* `typer` library, command definitions, help text. Possibly add a simple text UI (e.g. using Rich or Textual) to show progress and logs.  
   - *Test:* Run `python auto_red_team.py recon example.com` and see structured output (agent plan, tool outputs). Help messages should be clear.  
   - *Deliverable:* Working CLI commands.  
   - *Effort:* Low (mostly boilerplate).  

5. **Phase 5 – Hierarchical Agents & Memory (High):**  
   - *Goal:* Expand to multiple coordinated agents. For instance: an **Orchestrator** agent that delegates to **ReconAgent**, **ScanAgent**, **ExploitAgent**, **ReportAgent**. Implement simple classes or processes for each role. Introduce a shared “memory” (Chroma + in‑memory) for multi-step tasks.  
   - *Components:* Python classes for agents; a scheduling mechanism (could be sequential calls). Use conversation history to inform each agent.  
   - *Test:* Given a multi-step task (e.g. full network audit), ensure orchestrator issues steps in order (e.g., ReconAgent finds subdomains, then ScanAgent ports, then ExploitAgent attempts known vulns, then ReportAgent summarises).  
   - *Deliverable:* Agent hierarchy implemented; each sub-agent uses specialized prompt templates.  
   - *Effort:* High (complex logic, prompt chaining).  

6. **Phase 6 – Safety Layer & HITL (Medium):**  
   - *Goal:* Add security controls. Implement automatic scope checks (e.g. refuse actions outside `--scope`), timeouts, concurrency limits. Embed human checkpoints. E.g.: after recon, summarise findings and ask the user to confirm next step.  
   - *Components:* Validation code (e.g. regex/IP whitelist), simple user input for confirmations, logging to file.  
   - *Test:* Simulate an “out-of-scope” action (e.g. target=evil.com, agent says nmap on 8.8.8.8) and ensure it’s blocked. Test that exploit actions require user Y/N before execution.  
   - *Deliverable:* Program now respects safety rules.  
   - *Effort:* Medium.  

7. **Phase 7 – End-to-End Testing (Med):**  
   - *Goal:* Validate the full pipeline on safe targets. Use vulnerable VMs or CTF-like environments (e.g. Juice Shop, DVWA, HackTheBox web). Ensure the agent can find example vulnerabilities (SQLi, XSS, RCE) and produce a report.  
   - *Components:* Test harness or demo environment; test scripts.  
   - *Test:* Run `python auto_red_team.py recon example-CTF.com`, iterate through full flow. Evaluate outputs.  
   - *Deliverable:* Sample report for a known lab (screenshots or text).  
   - *Effort:* Medium (time-consuming testing).  

8. **Phase 8 – Dashboard/GUI and Polish (Low):**  
   - *Goal:* Optional web UI or enhanced TUI (e.g. with Gradio or Textual) to control the agent. Finalize documentation, Docker image, diagrams, GitHub README.  
   - *Components:* Gradio or Flask app, README, code comments.  
   - *Test:* User can run `docker build` to containerize, see UI in browser, get an overview of tasks.  
   - *Deliverable:* Complete project deliverables ready for portfolio.  
   - *Effort:* Low to Medium (UI work and docs).  

Throughout all phases, include *example CLI usage and prompts* in tests. For instance, after Phase 4 one might test:  
```
$ python auto_red_team.py recon example.com
Agent: Planning reconnaissance for example.com...
Thought: Run subdomain enum. Action: subfinder -d example.com
[subfinder output printed]
Agent: Running nmap on discovered hosts...
```
This incremental approach ensures we can verify each piece before proceeding.

## Starter Code Templates  

Below are small Python snippets to kick-start key components. These can be expanded and integrated stepwise.

**1. ChromaDB + Embeddings (RAG Ingestion):**  
```python
from ollama import Ollama
import chromadb

# Initialize Ollama and Chroma
ollama = Ollama()  # assumes Ollama daemon is running
client = chromadb.Client()

# Example documents (e.g. CVE descriptions)
docs = [
    "CVE-2025-1234: XYZ product has an off-by-one buffer overflow in foo() function.",
    "CVE-2025-2345: ABC API lacks authorization on /admin endpoint."
]
# Generate embeddings with Ollama embedding model
emb = ollama.embed(model='embeddinggemma', input=docs)  # returns { "embeddings": [...] }

# Create collection and add documents
collection = client.create_collection('cve_info')
collection.add(
    documents=docs,
    ids=[f"cve{i}" for i in range(len(docs))],
    embeddings=emb['embeddings']
)
print("ChromaDB collection populated.")
```

**2. Simple ReAct Agent Loop (pseudo-code):**  
```python
from ollama import Ollama

ollama = Ollama()
history = ""
for step in range(5):
    # Construct prompt with previous thought/action
    prompt = f"{history}\nThought: what should I do next?\nAction:"
    response = ollama.chat(model='gemma4', messages=[{"role":"user","content": prompt}])
    text = response["choices"][0]["message"]["content"]
    # Expect format "Thought: ... Action: <tool command>"
    print(text)
    # Extract action (a line starting with "Action:")
    action = None
    for line in text.splitlines():
        if line.startswith("Action:"):
            action = line.split("Action:")[1].strip()
            break
    if not action:
        break
    # Execute action (using our safe_run)
    output = safe_run(action)
    print(f"Output: {output[:100]}...")  # show first 100 chars
    # Add result to history for next loop
    history += text + "\nResult: " + output
```
*Note:* This is illustrative. In practice, parse the AI’s JSON output more robustly, handle errors, and append results into the prompt context for continued reasoning.

**3. Safe Subprocess Wrapper (for tools):**  
```python
import subprocess, shlex

def safe_run(cmd, timeout=120):
    """Execute a shell command safely without shell=True."""
    try:
        result = subprocess.run(
            shlex.split(cmd),
            capture_output=True, text=True, timeout=timeout, check=True
        )
        return result.stdout
    except Exception as e:
        return f"[!] Error: {e}"

# Example usage
out = safe_run("nmap -sV -oN nmap_out.txt example.com")
print(out)
```
This ensures no shell injection and handles timeouts/errors. You can wrap any Kali tool this way.

**4. Typer CLI Skeleton:**  
```python
import typer

app = typer.Typer()

@app.command()
def recon(target: str, scope_file: str = None):
    """
    Perform reconnaissance on TARGET.
    """
    typer.echo(f"Starting reconnaissance for {target}...")
    # Here, call agent logic or tool wrappers
    result = safe_run(f"subfinder -d {target}")
    typer.echo(result)

@app.command()
def exploit(target: str):
    """
    Attempt exploitation on TARGET (with user confirmation).
    """
    confirm = typer.confirm(f"About to run exploit on {target}. Proceed?")
    if confirm:
        output = safe_run(f"sqlmap -u http://{target}/vuln.php?id=1 --batch")
        typer.echo(output)
    else:
        typer.echo("Exploit cancelled by user.")

if __name__ == "__main__":
    app()
```
This defines `recon` and `exploit` commands with basic logic and helps text. You can expand it (e.g. add `--verbose`).

**5. ChromaDB Query Example:**  
```python
# After population (see snippet 1), query for relevant docs
query = "buffer overflow in authentication"
results = collection.query(
    query_texts=[query],
    n_results=2
)
for i, doc in enumerate(results['documents'][0]):
    print(f"Top doc {i}: {doc[:80]}...")
```
This uses the vector DB to find relevant text. The agent loop can use `results` to fetch context for Gemma.

---

## Tables and Diagrams  

**Table 1. Comparative Agentic Pentesting Projects:** (see “Agentic Bug-Bounty Frameworks” above.) This summarizes each project’s focus, popularity and license, aiding our tool selection.

**Mermaid Diagram 1. Agent Architecture:** Below is a simplified flowchart of the proposed AutoRedTeam architecture. An **Orchestrator agent** (LLM) coordinates specialized agents (Recon, Scan, Exploit, Report). Each sub-agent invokes specific Kali tools and updates shared state. The Orchestrator also interfaces with the vector store (ChromaDB) and Gemma 4 LLM. 

```mermaid
flowchart LR
  CLI/UX --> Orchestrator[Orchestrator Agent]
  Orchestrator --> Recon[Recon Agent]
  Orchestrator --> Scan[Scanner Agent]
  Orchestrator --> Exploiter[Exploit Agent]
  Orchestrator --> Reporter[Report Agent]
  Recon --> ToolsRecon[Subfinder/Amass]
  Scan --> ToolsScan[Nmap/FFUF]
  Exploiter --> ToolsExp[SQLmap/Metasploit]
  Reporter --> Document[Report Generator]
  Orchestrator --> ChromaDB[(ChromaDB Vector Store)]
  Orchestrator --> Gemma[Gemma4 LLM]
  ChromaDB --> Gemma
  Gemma --> Memory[(Temp. Memory)]
  style Orchestrator fill:#f9f,stroke:#333,stroke-width:4px
  style Recon fill:#bbf
  style Scan fill:#bbf
  style Exploiter fill:#bbf
  style Reporter fill:#bbf
```

**Mermaid Diagram 2. Roadmap Timeline:** An illustrative timeline of development phases (approximate durations). 

```mermaid
gantt
    dateFormat  YYYY-MM
    title AutoRedTeam Development Roadmap
    section Phases
    Phase 0 – Setup & Plan     :done,    2026-01, 1M
    Phase 1 – RAG Ingestion    :active,  2026-02, 1M
    Phase 2 – Core ReAct Loop  :         2026-03, 1M
    Phase 3 – Tools Wrappers   :         2026-04, 1M
    Phase 4 – CLI/TUI          :         2026-05, 1M
    Phase 5 – Hierarchical AI  :         2026-06, 1M
    Phase 6 – Safety/HITL      :         2026-07, 1M
    Phase 7 – Testing         :         2026-08, 1M
    Phase 8 – UI & Documentation:        2026-09, 1M
```

**Mermaid Diagram 3. Entity Relationships:** A conceptual diagram of system components. 

```mermaid
flowchart TB
    subgraph Components
      CLI -->|drives| Orchestrator
      Orchestrator --> AgentA[Recon Agent]
      Orchestrator --> AgentB[Scan Agent]
      Orchestrator --> AgentC[Exploit Agent]
      AgentA -->|calls| Nmap[Tool: Nmap]
      AgentA -->|calls| Subfinder[Tool: Subfinder]
      AgentB -->|calls| FFUF[Tool: ffuf]
      AgentB -->|calls| Nuclei[Tool: Nuclei]
      AgentC -->|calls| SQLmap[Tool: sqlmap]
      Orchestrator --> Gemma[LLM: Gemma4]
      Orchestrator --> Chroma[ChromaDB]
      Gemma --> Chroma
      Chroma --> Vector[(Vector Database)]
    end
    subgraph Security
      HITL((HITL Prompts))
      Logs[Audit Logs]
      HITL --> Orchestrator
      AgentA --> Logs
      AgentB --> Logs
      AgentC --> Logs
      Orchestrator --> Logs
    end
```

These diagrams provide a visual overview of the system structure and development plan.

## References  
We used authoritative sources wherever possible. In particular:  
- *Strix, PentAGI, PentestGPT, PentestAgent, Shannon, CAI* GitHub pages【70†L1-L4】【10†L265-L273】【50†L1-L4】【68†L1-L4】;  
- *ReAct (LLM agents)*【35†L90-L98】; *Agentic RAG*【47†L51-L59】; *SoK on agentic AI security*【30†L12-L19】; *Cisco blog on OpenClaw*【66†L105-L113】;  
- *Tool docs:* Nmap official【53†L1-L4】, Amass (OWASP)【55†L319-L324】, Nuclei (ProjectDiscovery)【57†L21-L24】, FFUF (Kali docs)【59†L69-L72】, SQLmap official【61†L10-L14】.  

Each citation above (with line ranges) supports the points made.  All software and data will be used under their licenses (Apache, MIT, etc.) and local/offline usage respects those terms. 

This completes the research report and phased plan for AutoRedTeam.  The next step is to start Phase 1 by assembling and indexing vulnerability intelligence, then proceed iteratively, testing each phase as described. Good luck on building a safe, effective agentic bug‑bounty tool!