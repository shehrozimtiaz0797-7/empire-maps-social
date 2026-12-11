"""Print Composio sign-in links for YouTube, Facebook, Instagram and Buffer (for TikTok) under the COMPOSIO_API_KEY account."""
from composio_mcp import connect_links

for kit, r in connect_links(["youtube", "facebook", "instagram", "buffer"]).items():
    print(f"{kit}: active={r['active']}")
    if not r["active"]:
        print(f"  CONNECT LINK ({kit}): {r['link']}")
