# Cross-post Nobody Leaves and Stick Happens Shorts to their own Facebook Pages and Instagram accounts.
# Owner Shehroz asked on 19 Dec 2026: "nobody and stick ka b instagram and facebook banta hu udr b start karo".
#
# Run INSIDE the Composio remote workbench (needs run_composio_tool / proxy_execute):
#   g = {'run_composio_tool': run_composio_tool, 'proxy_execute': proxy_execute}; exec(src, g)
#   g['remember']()            # pins the video files of new uploads (cheap, read-only)
#   item = g['next_due']()     # oldest Short that is public on YouTube and not cross-posted yet (or None)
#   g['post_fb'](item); cid = g['ig_create'](item); g['ig_publish'](item, cid); g['record'](item)
# Ledger: xposted.json on main of empire-maps-social. A Short is posted only after its YouTube publishAt,
# once per platform, oldest first. Video files are pinned by commit sha, so a later force-push of the
# preview branches does not lose them.

import json, base64, re, datetime as dt, urllib.request

OWNER = "shehrozimtiaz0797-7"
LEDGER_REPO = "empire-maps-social"
LEDGER = "xposted.json"
FB_ACC = "nobody-stick-fb"
CH = {
    "stick": {"name": "Stick Happens", "page": "1493696643828821", "ig_acc": "stick-happens-ig", "ig_id": "29455275297478253",
              "tags": "#stickman #comedy #funny #relatable #animation"},
    "nobody": {"name": "Nobody Leaves", "page": "1555890704278921", "ig_acc": "nobody-leaves-ig", "ig_id": "29522490477373908",
               "tags": "#horror #scary #horrorstories #creepy #foundfootage"},
}
MAX_AGE_H = 48   # do not back-post Shorts older than this (the first run starts with the newest ones)


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _gh(method, path, **kw):
    r, e = proxy_execute(method, path, "github", **kw)
    if e:
        raise RuntimeError(f"github {method} {path}: {str(e)[:200]}")
    return r


def _file(repo, ref, path):
    r = _gh("GET", f"/repos/{OWNER}/{repo}/contents/{path}", query_params={"ref": ref})
    return base64.b64decode(r["content"]).decode(), r["sha"]


def _branch_sha(repo, br):
    return _gh("GET", f"/repos/{OWNER}/{repo}/branches/{br}")["commit"]["sha"]


def _tree(repo, sha):
    return {t["path"]: t for t in _gh("GET", f"/repos/{OWNER}/{repo}/git/trees/{sha}")["tree"]}


def _raw(repo, sha, path):
    return f"https://raw.githubusercontent.com/{OWNER}/{repo}/{sha}/{urllib.request.quote(path)}"


def load():
    try:
        txt, sha = _file(LEDGER_REPO, "main", LEDGER)
        return json.loads(txt), sha
    except Exception as x:
        if "404" in str(x) or "Not Found" in str(x):
            return {"items": {}}, None
        raise


def save(led, sha, msg):
    body = {"message": msg + "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>",
            "content": base64.b64encode(json.dumps(led, indent=1, ensure_ascii=False).encode()).decode(), "branch": "main"}
    if sha:
        body["sha"] = sha
    return _gh("PUT", f"/repos/{OWNER}/{LEDGER_REPO}/contents/{LEDGER}", body=body)["content"]["sha"]


def _base(t):
    t = re.sub(r"\s*\(Part \d+\)", "", t)
    t = re.sub(r"\s*#shorts\s*$", "", t, flags=re.I)
    t = re.sub(r"[^\w ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def _stick_new(items):
    hist = json.loads(_file("stick-happens", "main", "history.json")[0])
    out = []
    try:
        sha = _branch_sha("stick-happens", "out"); tree = _tree("stick-happens", sha)
    except Exception:
        sha, tree = None, {}
    for h in hist:
        k = "stick:" + h["videoId"]
        if k in items or not h.get("videoId"):
            continue
        p = h["id"] + ".mp4"
        if p not in tree:
            continue
        out.append((k, {"ch": "stick", "videoId": h["videoId"], "title": h["title"], "publishAt": h.get("publishAt") or h.get("uploaded"),
                        "url": _raw("stick-happens", sha, p)}))
    return out


def _nobody_new(items):
    try:
        hist = json.loads(_file("khufia-ghar", "nlh-out", "history.json")[0])
    except Exception:
        return []
    try:
        sha = _branch_sha("khufia-ghar", "nlh-preview"); tree = _tree("khufia-ghar", sha)
    except Exception:
        return []
    prev = {}
    for p in tree:
        if re.fullmatch(r"s\d+\.json", p):
            try:
                s = json.loads(_file("khufia-ghar", sha, p)[0])
                prev[_base(s.get("title", ""))[:40]] = p[:-5] + ".mp4"
            except Exception:
                pass
    out = []
    for h in hist:
        vid = h.get("video")
        k = "nobody:" + str(vid)
        if not vid or k in items:
            continue
        if str(h.get("id", "")).startswith("nc-"):   # 31 Dec 2026: night cameras, every film has its own branch nc/<id>
            try:
                out.append((k, {"ch": "nobody", "videoId": vid, "title": h["title"], "publishAt": h.get("publishAt"),
                                "url": _raw("khufia-ghar", _branch_sha("khufia-ghar", "nc/" + h["id"]), "final.mp4")}))
            except Exception as e:
                print("no film yet", h["id"], str(e)[:120])
            continue
        mp4 = prev.get(_base(h["title"])[:40])
        if not mp4 or mp4 not in tree:
            continue
        out.append((k, {"ch": "nobody", "videoId": vid, "title": h["title"], "publishAt": h.get("publishAt") or h.get("uploaded"),
                        "url": _raw("khufia-ghar", sha, mp4)}))
    return out


def remember():
    """Pin the files of newly uploaded Shorts. Returns how many were added."""
    led, sha = load()
    new = _stick_new(led["items"]) + _nobody_new(led["items"])
    for k, v in new:
        v["seen"] = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
        led["items"][k] = v
    if new:
        save(led, sha, f"xpost: remember {len(new)} Shorts")
        try:   # plans the new films on TikTok for their exact time
            proxy_execute("POST", "/repos/%s/empire-maps-social/actions/workflows/tiktok-x.yml/dispatches" % OWNER, "github", body={"ref": "main", "inputs": {"mode": "post"}})
        except Exception as e:
            print("TikTok not started:", str(e)[:120])
    return len(new)


def _public(video_id):
    try:
        u = "https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=" + video_id
        return urllib.request.urlopen(u, timeout=20).status == 200
    except Exception:
        return False


def next_due(ch=None):
    """Oldest Short that went public on YouTube and still misses Facebook or Instagram."""
    led, _ = load()
    now = _now()
    due = []
    for k, v in led["items"].items():
        if ch and v["ch"] != ch:
            continue
        if v.get("fb") and v.get("ig"):
            continue
        if v.get("fails", 0) >= 3:
            continue
        if not v.get("publishAt"):
            continue
        pa = dt.datetime.fromisoformat(v["publishAt"].replace("Z", "+00:00"))
        if pa > now or (now - pa).total_seconds() > MAX_AGE_H * 3600:
            continue
        due.append((v["publishAt"], k, v))
    for _, k, v in sorted(due):
        if _public(v["videoId"]):
            return dict(v, key=k)
    return None


def _clean_title(t):
    return re.sub(r"\s*#shorts\s*$", "", t, flags=re.I).strip()


def _caption(item):
    c = CH[item["ch"]]
    return (f"{_clean_title(item['title'])}\n\n"
            f"▶ Watch on YouTube: https://youtube.com/shorts/{item['videoId']}\n"
            f"🔔 New video every day on {c['name']}.\n\n{c['tags']}")


def _find(d, *keys):
    if isinstance(d, dict):
        for k in keys:
            if d.get(k):
                return d[k]
        for v in d.values():
            h = _find(v, *keys)
            if h:
                return h
    elif isinstance(d, list):
        for v in d:
            h = _find(v, *keys)
            if h:
                return h
    return None


def post_fb(item):
    if item.get("fb"):
        return item["fb"]
    c = CH[item["ch"]]
    r, e = run_composio_tool("FACEBOOK_PUBLISH_PAGE_REEL", {
        "page_id": c["page"], "file_url": item["url"], "title": _clean_title(item["title"])[:250],
        "description": _caption(item), "video_state": "PUBLISHED", "is_ai_generated": True}, account=FB_ACC)
    if e:
        print("FB failed:", str(e)[:300]); return None
    item["fb"] = str(_find(r, "video_id", "id"))
    return item["fb"]


def ig_create(item):
    if item.get("ig"):
        return None
    c = CH[item["ch"]]
    r, e = run_composio_tool("INSTAGRAM_POST_IG_USER_MEDIA", {
        "ig_user_id": c["ig_id"], "video_url": item["url"], "caption": _caption(item),
        "media_type": "REELS", "share_to_feed": True}, account=c["ig_acc"])
    if e:
        print("IG container failed:", str(e)[:300]); return None
    return _find(r, "creation_id", "id")


def ig_publish(item, cid, wait=150):
    if item.get("ig") or not cid:
        return item.get("ig")
    c = CH[item["ch"]]
    r, e = run_composio_tool("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", {
        "ig_user_id": c["ig_id"], "creation_id": cid, "max_wait_seconds": wait}, account=c["ig_acc"])
    if e:
        print("IG publish failed:", str(e)[:300]); return None
    item["ig"] = str(_find(r, "id", "media_id"))
    return item["ig"]


def record(item):
    led, sha = load()
    v = led["items"][item["key"]]
    for p in ("fb", "ig"):
        if item.get(p) and item[p] != "None":
            v[p] = item[p]
    if not (v.get("fb") and v.get("ig")):
        v["fails"] = v.get("fails", 0) + 1
    v["posted"] = _now().strftime("%Y-%m-%dT%H:%M:%SZ")
    save(led, sha, f"xpost: {item['ch']} {item['videoId']} fb={v.get('fb')} ig={v.get('ig')}")
    try:   # 31 Dec 2026: GitHub's own clock started TikTok only 3 times a day; every Facebook/Instagram post now starts it too
        proxy_execute("POST", "/repos/%s/empire-maps-social/actions/workflows/tiktok-x.yml/dispatches" % OWNER, "github", body={"ref": "main", "inputs": {"mode": "post"}})
    except Exception as e:
        print("TikTok not started:", str(e)[:120])
    return v
