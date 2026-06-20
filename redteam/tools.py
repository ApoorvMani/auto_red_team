# redteam/tools.py — the tools the agent can call, plus the registry.
from datetime import datetime
import requests
import base64
import urllib.parse
import json
import re
import json
from redteam.sandbox import run_in_container


def get_current_time() -> str:
    """Return the current local date and time as a string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def http_request(url: str, method: str = "GET",
                 headers: dict | None = None, body: str | None = None) -> str:
    """Send an HTTP request to a web target and return a condensed summary of the response.

    Use this to fetch pages, submit forms, test parameters, and inspect status codes,
    headers, and body content. Redirects are NOT followed, so you can observe 3xx responses.

    Args:
        url: Full target URL including http:// or https://
        method: HTTP method, e.g. GET, POST, PUT, DELETE, HEAD, OPTIONS
        headers: Optional dict of request headers
        body: Optional request body string, for POST/PUT
    """
    try:
        resp = requests.request(
            method=method.upper(),
            url=url,
            headers=headers,
            data=body,
            timeout=15,
            allow_redirects=False,
        )
    except requests.RequestException as e:
        return f"Request failed: {e}"
    return _condense_response(resp)


def _condense_response(resp, body_limit: int = 1500) -> str:
    """Turn a full HTTP response into a compact, model-friendly summary."""
    interesting = ("Server", "Content-Type", "Location", "Set-Cookie",
                   "WWW-Authenticate", "X-Powered-By")
    header_lines = [f"{h}: {resp.headers[h]}" for h in interesting if h in resp.headers]

    text = resp.text
    snippet = text[:body_limit]
    note = "" if len(text) <= body_limit else \
        f"\n[body truncated: {body_limit} of {len(text)} chars shown]"

    return (
        f"HTTP {resp.status_code} {resp.reason}\n"
        + ("\n".join(header_lines) + "\n" if header_lines else "")
        + f"Body length: {len(text)} chars\n"
        + f"Body:\n{snippet}{note}"
    )

def transform(text: str, mode: str) -> str:
    """Encode or decode a string using a named transformation.

    Args:
        text: The input string to transform.
        mode: One of: b64encode, b64decode, urlencode, urldecode,
              hexencode, hexdecode, jwtdecode.
    """
    try:
        if mode == "b64encode":
            return base64.b64encode(text.encode()).decode()
        if mode == "b64decode":
            # +padding so the agent doesn't have to get it exactly right
            padded = text + "=" * (-len(text) % 4)
            return base64.b64decode(padded).decode(errors="replace")
        if mode == "urlencode":
            return urllib.parse.quote(text)
        if mode == "urldecode":
            return urllib.parse.unquote(text)
        if mode == "hexencode":
            return text.encode().hex()
        if mode == "hexdecode":
            return bytes.fromhex(text).decode(errors="replace")
        if mode == "jwtdecode":
            return _decode_jwt(text)
        return f"Unknown mode '{mode}'."
    except Exception as e:
        return f"Transform failed ({mode}): {e}"


def _decode_jwt(token: str) -> str:
    """Decode a JWT's header and payload (signature is NOT verified)."""
    parts = token.split(".")
    if len(parts) < 2:
        return "Not a JWT (need at least header.payload)."
    out = {}
    for name, segment in (("header", parts[0]), ("payload", parts[1])):
        padded = segment + "=" * (-len(segment) % 4)
        decoded = base64.urlsafe_b64decode(padded).decode(errors="replace")
        try:
            out[name] = json.loads(decoded)
        except json.JSONDecodeError:
            out[name] = decoded
    return json.dumps(out, indent=2)

def search_response(url: str, pattern: str, method: str = "GET",
                    headers: dict | None = None, body: str | None = None) -> str:
    """Fetch a URL and return only the lines of the response body matching a regex.

    Use this to find flags, tokens, comments, or keywords inside a page without
    pulling the whole body into context. Case-insensitive.

    Args:
        url: Full target URL.
        pattern: A regular expression to search for, e.g. 'flag\\{.*?\\}' or 'admin'.
        method: HTTP method (default GET).
        headers: Optional request headers.
        body: Optional request body.
    """
    try:
        resp = requests.request(method.upper(), url, headers=headers,
                                data=body, timeout=15, allow_redirects=False)
    except requests.RequestException as e:
        return f"Request failed: {e}"
    try:
        rx = re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        return f"Bad regex '{pattern}': {e}"

    hits = [ln.strip() for ln in resp.text.splitlines() if rx.search(ln)]
    if not hits:
        return f"No matches for '{pattern}' in {len(resp.text)} chars (HTTP {resp.status_code})."
    capped = hits[:20]
    note = "" if len(hits) <= 20 else f"\n[{len(hits)} matches, first 20 shown]"
    return f"HTTP {resp.status_code} | {len(hits)} match(es):\n" + "\n".join(capped) + note

import json
from redteam.sandbox import run_in_container

HTTPX_IMAGE = "redteam-kali"   # was: "projectdiscovery/httpx"

# Fixed flags. The LLM controls ONLY the url. Everything here is ours.
_HTTPX_FLAGS = [
    "-json",          # structured output -> we parse fields, not scrape text
    "-silent",        # no banner/noise
    "-no-color",      # clean output
    "-sc",            # status_code
    "-title",
    "-tech-detect",   # tech[]
    "-cl",            # content_length
    "-location",      # redirect target (only appears on 3xx)
    "-web-server",    # webserver header
    "-timeout", "10", # per-request cap, inside the container's own timeout
    "-retries", "1",
]

# httpx JSON keys we keep. Everything else is dropped before the model sees it.
_KEEP = [
    "url", "status_code", "title", "webserver", "tech",
    "content_length", "content_type", "cdn_name", "cdn_type",
    "location", "host_ip", "scheme", "port",
]


def _condense_httpx(stdout: str) -> dict:
    """
    httpx -json emits one JSON object per line (one per probed target).
    We probe a single url, so we expect one line. Keep only actionable fields.
    Never hand raw httpx JSON to a 4B model — it's ~25 fields of mostly noise.
    """
    line = stdout.strip().splitlines()
    if not line:
        return {"result": "no output — host may be down or unreachable"}
    try:
        raw = json.loads(line[0])
    except json.JSONDecodeError:
        return {"error": "could not parse httpx output", "raw": line[0][:300]}

    # keep only whitelisted keys that are actually present
    return {k: raw[k] for k in _KEEP if k in raw}


def httpx_probe(url: str) -> dict:
    """
    Probe a single URL with ProjectDiscovery httpx (recon-grade HTTP fingerprint):
    status code, title, web server, detected tech, CDN/WAF, content length,
    redirect location. Runs in a locked-down Docker container.

    Use this for fingerprinting a live web target — what it is, what's running
    on it, whether it's behind a CDN/WAF. For raw request/response control
    (custom headers, methods, body inspection), use http_request instead.
    """
    if not isinstance(url, str) or not url.strip():
        return {"error": "url must be a non-empty string"}

    args = ["-u", url.strip(), *_HTTPX_FLAGS]
    result = run_in_container(HTTPX_IMAGE, args, entrypoint="httpx-toolkit")

    if result.error:                      # WE failed it (timeout / docker down)
        return {"error": result.error}
    if not result.ok and not result.stdout:
        # binary ran but produced nothing useful; surface stderr tail
        return {"error": "httpx failed", "detail": (result.stderr or "")[:300]}

    return _condense_httpx(result.stdout)

NUCLEI_IMAGE = "redteam-kali"

# The safety boundary: the LLM may request a severity, but only from this set.
# high/critical templates (intrusive payload-senders) are NOT reachable through
# this tool until the Phase-6 approval gate exists. This is deny-by-default in
# its simplest form — a hard-coded allowlist, not the model's discretion.
_NUCLEI_ALLOWED_SEVERITY = {"info", "low", "medium"}
_NUCLEI_DEFAULT_SEVERITY = "info"

# Fixed flags. LLM controls ONLY the url and (a validated) severity.
_NUCLEI_FLAGS = [
    "-t", "/root/nuclei-templates",  # explicit path; /root/.config is tmpfs so the default pointer is wiped on every run
    "-jsonl",               # JSONL to stdout (NOT -json, which writes a file)
    "-silent",              # findings only, no progress banner
    "-no-color",
    "-no-interactsh",       # no outbound OAST callbacks + drops OOB templates
    "-omit-raw",            # strip req/resp pairs at source (they default ON)
    "-omit-template",       # strip the encoded template blob
    "-disable-update-check",
    "-rate-limit", "50",    # polite; inside the container's own wall-clock cap
    "-timeout", "5",
    "-retries", "1",
]

# nuclei JSONL keys we keep. Everything else (request, response, curl-command,
# encoded template, extracted-results bulk) is dropped before the model sees it.
_NUCLEI_KEEP = ["template-id", "severity", "type", "matched-at", "host"]


def _condense_nuclei(stdout: str) -> dict:
    """
    nuclei -jsonl emits one JSON object per FINDING (zero findings = empty
    stdout, which is a valid 'clean' result, not an error). Keep only the
    actionable fields per finding; cap the count so a noisy target can't
    bury the model.
    """
    lines = [ln for ln in stdout.strip().splitlines() if ln.strip()]
    if not lines:
        return {"findings": [], "summary": "no findings at this severity"}

    findings = []
    for ln in lines:
        try:
            raw = json.loads(ln)
        except json.JSONDecodeError:
            continue  # skip any non-JSON noise line rather than fail the whole run
        # 'name' lives under info.name in nuclei's schema
        name = raw.get("info", {}).get("name", "")
        item = {k: raw[k] for k in _NUCLEI_KEEP if k in raw}
        if name:
            item["name"] = name
        findings.append(item)

    capped = findings[:25]
    note = "" if len(findings) <= 25 else f" ({len(findings)} total, first 25 shown)"
    return {"count": len(findings), "findings": capped, "summary": f"{len(findings)} finding(s){note}"}


def nuclei_scan(url: str, severity: str = "info") -> dict:
    """
    Run a nuclei vulnerability scan against a single URL using community
    templates, limited to non-intrusive severities (info, low, medium).
    Returns detected issues: template id, severity, name, and where matched.

    Use this to check a live target for known vulnerabilities and
    misconfigurations AFTER you've fingerprinted it. This is a scanning tool,
    not a fingerprinter — use httpx_probe first to learn what the target is,
    then nuclei_scan to check it for known issues.

    Args:
        url: Full target URL including http:// or https://
        severity: One of 'info', 'low', 'medium'. Higher severities are not
                  available. Defaults to 'info' (safest, detection-only).
    """
    if not isinstance(url, str) or not url.strip():
        return {"error": "url must be a non-empty string"}

    sev = (severity or "").strip().lower()
    if sev not in _NUCLEI_ALLOWED_SEVERITY:
        # clamp rather than fail — model gets a usable result + a note
        sev = _NUCLEI_DEFAULT_SEVERITY
        clamped_note = f"requested severity not allowed; clamped to '{sev}'"
    else:
        clamped_note = None

    args = ["-u", url.strip(), "-severity", sev, *_NUCLEI_FLAGS]
    # nuclei scans run longer than httpx — give it more wall-clock than the default.
    # 1 GB RAM: the full community template set (js + http + ssl) OOM-kills at 512 MB.
    result = run_in_container(NUCLEI_IMAGE, args, entrypoint="nuclei", timeout=300, memory="1g")

    if result.error:
        return {"error": result.error}
    # nuclei exits 0 with empty stdout when it finds nothing — that's success,
    # not failure. Only treat it as failed if there's an error AND no stdout.
    if not result.ok and not result.stdout:
        return {"error": "nuclei failed", "detail": (result.stderr or "")[:300]}

    out = _condense_nuclei(result.stdout)
    if clamped_note:
        out["note"] = clamped_note
    return out


TOOLS = {
    "get_current_time": get_current_time,
    "http_request": http_request,
    "transform": transform,
    "nuclei_scan": nuclei_scan,
    "httpx_probe": httpx_probe,
    "search_response": search_response,
}