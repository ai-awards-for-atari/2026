"""Shared code for the entry check and the vote count. Standard library only."""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = os.environ.get("GITHUB_API_URL", "https://api.github.com")

AI_LABELS = {
    "No code by AI": "ai:none",
    "Some code by AI": "ai:some",
    "Most code by AI": "ai:most",
    "All code by AI": "ai:all",
    "Agent built": "ai:agent",
    "Not disclosed": "ai:undisclosed",
}
AI_NAMES = {
    "ai:none": "No code by AI",
    "ai:some": "Some code by AI",
    "ai:most": "Most code by AI",
    "ai:all": "All code by AI",
    "ai:agent": "Agent built",
    "ai:undisclosed": "Not disclosed",
}


def load_awards() -> dict:
    return json.loads((ROOT / "awards.json").read_text())


def ts(s: str) -> datetime:
    """Parse an ISO time (GitHub uses a Z suffix) to an aware datetime."""
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def now_utc() -> datetime:
    override = os.environ.get("AWARDS_NOW")  # for tests only
    return ts(override) if override else datetime.now(timezone.utc)


def parse_form(body: str) -> dict:
    """Read an issue-form body ('### Label' then the value) into {label: value}."""
    fields: dict = {}
    for block in re.split(r"^### ", body or "", flags=re.M)[1:]:
        label, _, value = block.partition("\n")
        value = value.strip()
        if value == "_No response_":
            value = ""
        fields[label.strip()] = value
    return fields


def ai_label(value: str):
    for prefix, label in AI_LABELS.items():
        if value.startswith(prefix):
            return label
    return None


def _request(method: str, url: str, payload=None):
    token = os.environ["GITHUB_TOKEN"]
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "Claude")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as r:
        text = r.read().decode()
    return json.loads(text) if text else None


def rest(method: str, path: str, payload=None):
    return _request(method, f"{API}{path}", payload)


def graphql(query: str, **variables):
    out = _request("POST", f"{API}/graphql", {"query": query, "variables": variables})
    if out.get("errors"):
        raise RuntimeError(json.dumps(out["errors"]))
    return out["data"]


def norm(name: str) -> str:
    """Game name for the duplicate check: lowercase letters and digits only."""
    return re.sub(r"[^a-z0-9]", "", (name or "").lower())


def list_entries(repo: str) -> list:
    """Open issues on the ballot, as [{number, game, category}] (REST, paginated)."""
    out, page = [], 1
    while True:
        batch = rest("GET", f"/repos/{repo}/issues?labels=entry&state=open&per_page=100&page={page}")
        for i in batch:
            cat = next((l["name"][4:] for l in i["labels"] if l["name"].startswith("cat:")), None)
            out.append({"number": i["number"], "game": parse_form(i.get("body") or "").get("Game name", ""),
                        "category": cat})
        if len(batch) < 100:
            return out
        page += 1
