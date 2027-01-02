# Delivery check for all 7 channels: is every video on YouTube, Facebook, Instagram and TikTok, on time? (owner, 31 Dec 2026: no video may be missed anywhere)
# Run INSIDE the Composio workbench: g = {'run_composio_tool': run_composio_tool, 'proxy_execute': proxy_execute}; exec(this_text, g); R = g['check'](); g['report'](R)
# Repairs (each function is quick; start and finish in two different cells): h = g['post_start'](channel) ; g['post_finish'](h) ; g['tiktok'](channel)
import base64, contextlib, datetime as dt, io, json, re, urllib.request
OW = "shehrozimtiaz0797-7"; UTC = dt.timezone.utc
SLOTS = {"empire": (3.34, 6, 10, 13), "nobody": (23, 1, 3, 13), "stick": (0, 3, 10, 12), "blocky": (23, 2, 9, 11), "wys": (0, 3, 12, 14), "zikr": (2, 8, 13, 17), "dusk": (23, 3.34, 6, 10)}   # dusk: 7 AM, 11:20 AM, 2, 6 PM Malaysia since 3 Jan 2027
TT = {"empire": "empire-maps-tt", "nobody": "nobody-leaves-tt", "stick": "stick-happens-tt", "blocky": "blocky-tt", "wys": "wys-tt", "zikr": "zikr-tt", "dusk": "duskville-tt"}
FLOW = {"empire": ("empire-maps-social", "tiktok.yml"), "nobody": ("empire-maps-social", "tiktok-x.yml"), "stick": ("empire-maps-social", "tiktok-x.yml"), "zikr": ("blocky-nightmares", "zikr-tiktok.yml"), "dusk": ("blocky-nightmares", "dusk-tiktok.yml")}
def _quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()): return f(*a, **k)
def text(repo, path, ref="main"):
    r, e = _quiet(proxy_execute, "GET", "/repos/%s/%s/contents/%s" % (OW, repo, path), "github", query_params={"ref": ref})
    if e: raise RuntimeError("%s/%s: %s" % (repo, path, str(e)[:120]))
    if not r.get("content"):
        r, e = _quiet(proxy_execute, "GET", "/repos/%s/%s/git/blobs/%s" % (OW, repo, r["sha"]), "github")
    return base64.b64decode(r["content"]).decode()
js = lambda *a: json.loads(text(*a))
now = lambda: dt.datetime.now(UTC)
t_ = lambda s: dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
key = lambda s: re.sub(r"[^a-z0-9]", "", re.sub(r"#\w+", "", s or "").lower())[:20]
def public(v):
    try: return urllib.request.urlopen("https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=" + v, timeout=20).status == 200
    except Exception: return False
def films():
    """{channel: [(publish time, video id, title, on Facebook, on Instagram)]}"""
    F = {}; X = js("empire-maps-social", "xposted.json")["items"]
    n = lambda c, v: X.get(c + ":" + str(v)) or {}
    F["nobody"] = [(h["publishAt"], h["video"], h["title"], n("nobody", h["video"]).get("fb"), n("nobody", h["video"]).get("ig")) for h in js("khufia-ghar", "history.json", "nlh-out") if h.get("publishAt") and h.get("video")]
    F["stick"] = [(h["publishAt"], h["videoId"], h["title"], n("stick", h["videoId"]).get("fb"), n("stick", h["videoId"]).get("ig")) for h in js("stick-happens", "history.json") if h.get("publishAt") and h.get("videoId")]
    for c, a, b in (("blocky", "history.json", "xposted.json"), ("wys", "history-wys.json", "xposted-wys.json")):
        L = js("blocky-nightmares", b); F[c] = [(h["publishAt"], h["videoId"], h["title"], (L.get(h["story"]) or {}).get("fb"), (L.get(h["story"]) or {}).get("ig")) for h in js("blocky-nightmares", a) if h.get("publishAt") and h.get("videoId")]
    S = js("empire-maps-pipeline", "zikr/social.json"); F["zikr"] = [(k, r["id"], r["title"], (S.get(r["item"]) or {}).get("fb"), (S.get(r["item"]) or {}).get("ig")) for k, r in js("empire-maps-pipeline", "zikr/state.json")["slots"].items()]
    S = js("empire-maps-pipeline", "dusk/social.json"); F["dusk"] = [(k, r["id"], r["title"], (S.get(r["item"]) or {}).get("fb"), (S.get(r["item"]) or {}).get("ig")) for k, r in js("empire-maps-pipeline", "dusk/state.json")["slots"].items()]   # Welcome to Duskville, 7th channel, since 2 Jan 2027
    P = {p.get("youtube_url", "")[-11:]: p for p in js("empire-maps-social", "posted.json")}
    F["empire"] = [(v["published"], v["id"], v["title"], (P.get(v["id"]) or {}).get("fb_video_id"), (P.get(v["id"]) or {}).get("ig_media_id")) for v in js("empire-maps-pipeline", "stats.json", "stats")["latest"]]
    return F
def check(back=26, ahead=8, grace=40):
    """list of problems: (channel, slot, what, title)"""
    F = films(); T = now(); bad = []; good = 0
    for c, H in SLOTS.items():
        r, e = _quiet(run_composio_tool, "TIKTOK_LIST_VIDEOS", {"max_count": 20}, account=TT[c]); tt = None if e else {key(v.get("title") or v.get("video_description")) for v in r.get("data", {}).get("data", {}).get("videos", [])}
        if tt is None: bad.append((c, "", "TikTok list cannot be read", str(e)[:120]))
        for d in range(-2, 2):
            for h in H:
                s = (T + dt.timedelta(days=d)).replace(hour=int(h), minute=int(h % 1 * 60), second=0, microsecond=0); age = (T - s).total_seconds() / 60; iso = s.strftime("%Y-%m-%dT%H:%MZ")
                if age > back * 60 or age < -ahead * 60 or -ahead * 60 <= age < 0 and c == "empire": continue
                v = [x for x in F[c] if abs((t_(x[0]) - s).total_seconds()) < 1500]
                if c == "zikr" and iso < "2026-12-30T17": continue   # the channel began then
                if c == "empire" and iso < "2027-01-03T03": continue      # new times since 3 Jan 2027: 11:20 AM, 2, 6, 9 PM Malaysia
                if c == "dusk" and iso < "2027-01-02T13": continue        # the channel began then
                if not v: bad.append((c, iso, "no video for this time", "")); continue
                if age < grace: continue
                for x in v[:1]:
                    p = [] if public(x[1]) else ["YouTube not public"]
                    if not x[3] or x[3] == "None": p.append("Facebook missing")
                    if not x[4] or x[4] == "None": p.append("Instagram missing")
                    if tt is not None and key(x[2].split(" | ")[0]) not in tt: p.append("TikTok missing")
                    good += 4 - len(p); bad += [(c, iso, q, x[2][:60]) for q in p]
    return {"at": T.strftime("%Y-%m-%dT%H:%MZ"), "good": good, "bad": bad}
def report(R):
    print("RESULT", R["at"], "places in order:", R["good"], "| problems:", len(R["bad"]))
    for b in R["bad"]: print("PROBLEM", *b, sep=" | ")
    if any(b[0] == "dusk" for b in R["bad"]): print("NOTE dusk = Welcome to Duskville: read dusk/README.md in empire-maps-pipeline. Facebook/Instagram missing: dusk/xpost.py there, function one(), like zikr/xpost.py. No video for a time: a finished film of the release duskville-films that was LOOKED AT (its .jpg) goes into \"ok\" of dusk/state.json, then dispatch dusk-daily.yml once.")
    if any("TikTok" in b[2] for b in R["bad"]): print("NOTE TikTok: a late film goes out alone, 3 hours from every other post, at most 5 posts in 24 hours (1 Jan 2027: ten late films in one evening were taken as spam). tiktok(c) keeps to this by itself; 'waits for a free time' in its log is right. Never send many at once, never the same film twice.")
def post_start(c):
    """Facebook at once, Instagram container; None = nothing due"""
    g = {"run_composio_tool": run_composio_tool, "proxy_execute": proxy_execute}
    repo, path = {"nobody": ("empire-maps-social", "tools/xpost.py"), "stick": ("empire-maps-social", "tools/xpost.py"), "blocky": ("blocky-nightmares", "blocky/xpost.py"), "wys": ("blocky-nightmares", "blocky/xpost_wys.py")}[c]
    exec(text(repo, path), g)
    if c in ("nobody", "stick"): _quiet(g["remember"]); it = _quiet(g["next_due"], c)
    else: it = _quiet(g["next_due"])
    if not it: print("nothing due for", c); return None
    _quiet(g["post_fb"], it); cid = _quiet(g["ig_create"], it); print(c, it.get("title"), "fb", it.get("fb"), "ig container", cid); return g, it, cid
def post_finish(h):
    g, it, cid = h; _quiet(g["ig_publish"], it, cid); r = _quiet(g["record"], it); print("RESULT posted", it.get("title"), "fb", it.get("fb"), "ig", it.get("ig")); return r
def tiktok(c):
    repo, w = FLOW[c]; r, e = _quiet(proxy_execute, "POST", "/repos/%s/%s/actions/workflows/%s/dispatches" % (OW, repo, w), "github", body={"ref": "main"}); print("started", w, str(e)[:120])
