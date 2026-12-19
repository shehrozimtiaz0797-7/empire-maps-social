"""Lets the Composio-workbench scripts (social_stats.py, xpost.py) run in GitHub Actions too.
proxy_execute(...)     -> GitHub REST with the workflow's own GitHub token
run_composio_tool(...) -> composio_mcp.run with the owner's Composio key (same connections Claude uses)
Both return (result, error) like the workbench helpers."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from composio_mcp import run as _run  # noqa: E402

GH_AUTH = os.environ.get("GITHUB_TOKEN", "")
# connection ids behind the aliases (19 Dec 2026), used only if Composio does not accept the alias
IDS = {"empire-maps-fb": "facebook_retame-seta", "nobody-stick-fb": "facebook_bonce-kick",
       "empire-maps-ig": "instagram_partly-deul", "nobody-leaves-ig": "instagram_strunt-simnel",
       "stick-happens-ig": "instagram_longe-adat"}


def proxy_execute(method, endpoint, app="github", query_params=None, body=None, **kw):
    url = "https://api.github.com" + endpoint + ("?" + urllib.parse.urlencode(query_params) if query_params else "")
    h = {"Accept": "application/vnd.github+json", "User-Agent": "shehroz-channels-backup"}
    if GH_AUTH:
        h["Authorization"] = "Bearer " + GH_AUTH
    data = json.dumps(body).encode() if body is not None else None
    if data:
        h["Content-Type"] = "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=90) as r:
            t = r.read().decode()
            return (json.loads(t) if t.strip() else {}), None
    except urllib.error.HTTPError as e:
        return None, f"{e.code} {e.read().decode()[:300]}"


# The GitHub-mode Composio space has ONE Facebook connection (it sees all 3 Pages), named empire-maps-fb.
ALIAS = {"nobody-stick-fb": "empire-maps-fb"}


def run_composio_tool(slug, args, account=None):
    account = ALIAS.get(account, account)
    r = _run(slug, account, args)
    if not r.get("successful") and account in IDS and "account" in str(r.get("error", "")).lower():
        r = _run(slug, IDS[account], args)
    if r.get("successful"):
        return r, None
    return None, r.get("error") or "failed"
