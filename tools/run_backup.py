"""GitHub Actions backup for the Claude scheduled tasks (owner 19 Dec 2026: "agr kal ko mera computer ya claude band
b hu jay to sab chalta rahy"). Idempotent: the ledgers (xposted.json, social.json) mean nothing is posted twice,
so it can run every day next to the Claude tasks.
usage: python tools/run_backup.py stats|xpost"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gh_shim as S  # noqa: E402

G = {"run_composio_tool": S.run_composio_tool, "proxy_execute": S.proxy_execute, "__name__": "backup"}
here = os.path.dirname(os.path.abspath(__file__))
mode = sys.argv[1]
if mode == "stats":
    exec(open(os.path.join(here, "social_stats.py")).read(), G)
    s = G["collect_social"]()
    # keep the last good numbers of any account this run could not read (e.g. a connection missing in this space)
    try:
        import base64, json
        old_r, _ = S.proxy_execute("GET", "/repos/shehrozimtiaz0797-7/empire-maps-social/contents/social.json", "github", query_params={"ref": "stats"})
        old = json.loads(base64.b64decode(old_r["content"]).decode()) if old_r else {}
        for p in ("facebook", "instagram"):
            if not s.get(p) and old.get(p): s[p] = old[p]
        for ch, o in (old.get("others") or {}).items():
            n = s.setdefault("others", {}).setdefault(ch, {"label": o.get("label", ch)})
            for p in ("facebook", "instagram"):
                if not n.get(p) and o.get(p): n[p] = o[p]
        for ch, o in (old.get("tiktok") or {}).items():
            n = (s.get("tiktok") or {}).get(ch)
            if o.get("connected") and n is not None and not n.get("connected"): s["tiktok"][ch] = o
    except Exception as x:
        print("merge note:", x)
    print({k: {kk: vv for kk, vv in v.items() if kk != "latest"} for k, v in s.items() if k in ("facebook", "instagram")})
    for ch, o in (s.get("others") or {}).items():
        print(ch, {p: {kk: vv for kk, vv in o[p].items() if kk != "latest"} for p in ("facebook", "instagram") if p in o})
    if not s.get("facebook") and not s.get("instagram"):
        sys.exit("no numbers came back - Composio key or connections?")
    print("saved", bool(G["save_social"](s)))
elif mode == "xpost":
    exec(open(os.path.join(here, "xpost.py")).read(), G)
    print("remembered", G["remember"]())
    bad = 0
    for ch in ("nobody", "stick"):
        it = G["next_due"](ch)
        if not it:
            print(ch, "nothing due"); continue
        print(ch, "posting", it["title"])
        fb = G["post_fb"](it); cid = G["ig_create"](it); ig = G["ig_publish"](it, cid, 240)
        v = G["record"](it); print(ch, "fb", v.get("fb"), "ig", v.get("ig"))
        bad += not (v.get("fb") and v.get("ig"))
    if bad:
        sys.exit("a platform failed (see above)")
