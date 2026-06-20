# redteam/config.py — central settings.
OLLAMA_HOST = "http://localhost:11434"
MODEL = "qwen3-nothink"
MAX_STEPS = 6
THINK = False
# --- Sandbox (Docker tool boundary) ---
SANDBOX_TIMEOUT = 60      # hard wall-clock cap per scanner run, seconds
SANDBOX_MEMORY  = "512m"  # container RAM cap (host has 16GB — stay polite)
SANDBOX_CPUS    = "1.0"   # container CPU cap


LLM_OPTIONS = {
    "num_ctx": 8192,
    "temperature": 0.3,
}