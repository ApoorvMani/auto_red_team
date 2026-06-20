# main.py — entry point.
from redteam.loop import run_agent

if __name__ == "__main__":
    tasks = [
        
        # --- existing regression set (first four tools) ---
        #"Fetch https://example.com and tell me the server and status code.",
        #"POST the body 'name=test&value=1' to https://httpbin.org/post and tell me what the server echoed back in the JSON.",
        #"Base64-decode this string and tell me what it says: ZmxhZ3t0ZXN0fQ",
        #"Search https://example.com for any line containing the word 'domain' and show me the matches.",
        #"Decode this JWT and tell me the algorithm and the payload: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyIjoiYWRtaW4iLCJyb2xlIjoic3VwZXJ1c2VyIn0.abc123",

        # --- new: httpx_probe + disambiguation ---
        "Fingerprint https://example.com — what web server and tech stack is it running, and is it behind a CDN or WAF?",
        "Probe github.com and tell me what technologies it's built with.",
        "Send a GET to http://github.com and report the exact status code and Location header WITHOUT following the redirect.",
    ]
    for task in tasks:
        print(f"\nQ: {task}")
        print(f"A: {run_agent(task)}")