# Run INSIDE the Composio remote workbench (needs run_composio_tool / proxy_execute):
#   exec(open_this_file_text); save_social(collect_social())
# Writes social.json (Empire Maps Facebook + Instagram followers and reel views) to branch "stats";
# the live dashboard (khufia-ghar docs/live.html) reads it. Accounts: empire-maps-fb, empire-maps-ig.

import json, datetime as dt, base64
def _rt(slug, args, acct):
    r, e = run_composio_tool(slug, args, account=acct)
    if e: print(slug, "ERR", str(e)[:200]); return {}
    return r or {}
def _inner(r):
    d = r.get("data", r) if isinstance(r, dict) else {}
    if isinstance(d, dict) and isinstance(d.get("data"), (list, dict)): d = d["data"]
    if isinstance(d, dict) and isinstance(d.get("data"), list): d = d["data"]
    return d
def collect_social():
    out = {"updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    p = _inner(_rt("FACEBOOK_GET_PAGE_DETAILS", {"page_id": "1400973856439976", "fields": "id,name,fan_count,followers_count,link"}, "empire-maps-fb"))
    vids = _inner(_rt("FACEBOOK_GET_PAGE_VIDEOS", {"page_id": "1400973856439976", "limit": 25, "fields": "id,created_time,title,views,permalink_url"}, "empire-maps-fb")) or []
    if isinstance(p, dict) and p.get("id"):
        out["facebook"] = {"name": p.get("name"), "followers": p.get("followers_count"), "likes": p.get("fan_count"),
            "url": "https://www.facebook.com/" + p["id"], "views25": sum(int(v.get("views") or 0) for v in vids),
            "latest": [{"title": v.get("title") or "", "views": int(v.get("views") or 0), "published": v.get("created_time", "")[:19] + "Z",
                        "url": "https://www.facebook.com" + (v.get("permalink_url") or "")} for v in vids[:8]]}
    u = _inner(_rt("INSTAGRAM_GET_USER_INFO", {"ig_user_id": "me", "fields": "id,username,followers_count,follows_count,media_count"}, "empire-maps-ig"))
    med = _inner(_rt("INSTAGRAM_GET_IG_USER_MEDIA", {"ig_user_id": "me", "limit": 25, "fields": "id,caption,timestamp,permalink,like_count,comments_count,insights.metric(views)"}, "empire-maps-ig")) or []
    if isinstance(u, dict) and u.get("username"):
        def vw(m):
            try: return int(m["insights"]["data"][0]["values"][0]["value"])
            except Exception: return 0
        out["instagram"] = {"username": u.get("username"), "followers": u.get("followers_count"), "posts": u.get("media_count"),
            "url": "https://www.instagram.com/" + u["username"], "views25": sum(vw(m) for m in med),
            "latest": [{"title": (m.get("caption") or "").split("\n")[0][:90], "views": vw(m), "likes": m.get("like_count"),
                        "published": (m.get("timestamp") or "")[:19] + "Z", "url": m.get("permalink")} for m in med[:8]]}
    return out
def save_social(out):
    R = "/repos/shehrozimtiaz0797-7/empire-maps-social"
    body = json.dumps(out, indent=1, ensure_ascii=False)
    cur, e = proxy_execute("GET", R + "/contents/social.json", "github", query_params={"ref": "stats"})
    req = {"message": "social stats " + out["updated"], "content": base64.b64encode(body.encode()).decode(), "branch": "stats"}
    if not e and isinstance(cur, dict) and cur.get("sha"): req["sha"] = cur["sha"]
    else:
        ref, e2 = proxy_execute("GET", R + "/git/ref/heads/main", "github")
        proxy_execute("POST", R + "/git/refs", "github", body={"ref": "refs/heads/stats", "sha": ref["object"]["sha"]})
    r, e = proxy_execute("PUT", R + "/contents/social.json", "github", body=req); return e


def _all(slug, args, acct, cap=6):
    items, after, seen_ids = [], None, set()
    for _ in range(cap):
        a = dict(args)
        if after: a["after"] = after
        r, e = run_composio_tool(slug, a, account=acct)
        if e: break
        d = (r or {}).get("data", r) or {}
        lst = d.get("data") if isinstance(d, dict) else None
        if isinstance(lst, dict): lst = lst.get("data")
        fresh = [x for x in (lst or []) if x.get("id") not in seen_ids]
        if not fresh: break  # the API ignored the cursor and sent the same page again
        for x in fresh: seen_ids.add(x.get("id"))
        items += fresh
        after = (((d.get("paging") or {}).get("cursors") or {}).get("after")) if isinstance(d, dict) else None
        if not after or not ((d.get("paging") or {}).get("next")): break
    return items

def _fb_videos(cap=20):
    # FACEBOOK_GET_PAGE_VIDEOS ignores "after", so page through the page's videos edge by field expansion.
    seen, cur = {}, None
    for _ in range(cap):
        f = "videos.limit(100)" + (".after(%s)" % cur if cur else "") + "{id,views,likes.summary(true)}"
        r = _rt("FACEBOOK_GET_PAGE_DETAILS", {"page_id": "1400973856439976", "fields": f}, "empire-maps-fb")
        v = (_inner(r) or {}).get("videos") if isinstance(_inner(r), dict) else None
        if not v: break
        fresh = [x for x in v.get("data", []) if x.get("id") not in seen]
        for x in fresh: seen[x["id"]] = x
        cur = ((v.get("paging") or {}).get("cursors") or {}).get("after")
        if not fresh or not cur or not (v.get("paging") or {}).get("next"): break
    return list(seen.values())

def collect_totals(out):
    fb = _fb_videos()
    if "facebook" in out:
        out["facebook"]["views"] = sum(int(v.get("views") or 0) for v in fb)
        out["facebook"]["videos"] = len(fb)
        out["facebook"]["reel_likes"] = sum(int(((v.get("likes") or {}).get("summary") or {}).get("total_count") or 0) for v in fb)
    ig = _all("INSTAGRAM_GET_IG_USER_MEDIA", {"ig_user_id": "me", "limit": 100, "fields": "id,like_count,comments_count,insights.metric(views)"}, "empire-maps-ig")
    def vw(m):
        try: return int(m["insights"]["data"][0]["values"][0]["value"])
        except Exception: return 0
    if "instagram" in out:
        out["instagram"]["views"] = sum(vw(m) for m in ig)
        out["instagram"]["likes_total"] = sum(int(m.get("like_count") or 0) for m in ig)
        out["instagram"]["comments_total"] = sum(int(m.get("comments_count") or 0) for m in ig)
    return out

_collect_basic = collect_social
def collect_social():
    return collect_totals(_collect_basic())


# ---- Nobody Leaves + Stick Happens (owner 19 Dec: "dashboard ma add kar do") ----
OTHERS = {
    "nobody": {"label": "Nobody Leaves", "page": "1555890704278921", "fb_acc": "nobody-stick-fb", "ig_acc": "nobody-leaves-ig"},
    "stick": {"label": "Stick Happens", "page": "1493696643828821", "fb_acc": "nobody-stick-fb", "ig_acc": "stick-happens-ig"},
}

def _page_videos(page, acct, fields, cap=20):
    seen, order, cur = {}, [], None
    for _ in range(cap):
        f = "videos.limit(100)" + (".after(%s)" % cur if cur else "") + "{" + fields + "}"
        d = _inner(_rt("FACEBOOK_GET_PAGE_DETAILS", {"page_id": page, "fields": f}, acct))
        v = d.get("videos") if isinstance(d, dict) else None
        if not v: break
        fresh = [x for x in v.get("data", []) if x.get("id") not in seen]
        for x in fresh: seen[x["id"]] = x; order.append(x)
        cur = ((v.get("paging") or {}).get("cursors") or {}).get("after")
        if not fresh or not cur or not (v.get("paging") or {}).get("next"): break
    return order

def _ig_vw(m):
    try: return int(m["insights"]["data"][0]["values"][0]["value"])
    except Exception: return 0

def collect_others(out):
    res = {}
    for key, c in OTHERS.items():
        o = {"label": c["label"]}
        p = _inner(_rt("FACEBOOK_GET_PAGE_DETAILS", {"page_id": c["page"], "fields": "id,name,fan_count,followers_count"}, c["fb_acc"])) if c.get("page") else {}
        if isinstance(p, dict) and p.get("id"):
            vids = _page_videos(c["page"], c["fb_acc"], "id,created_time,updated_time,title,views,permalink_url,likes.summary(true)")
            o["facebook"] = {"name": p.get("name"), "followers": p.get("followers_count") or 0, "likes": p.get("fan_count") or 0,
                "url": "https://www.facebook.com/" + p["id"], "views": sum(int(v.get("views") or 0) for v in vids), "videos": len(vids),
                "reel_likes": sum(int(((v.get("likes") or {}).get("summary") or {}).get("total_count") or 0) for v in vids),
                "latest": [{"title": v.get("title") or "", "views": int(v.get("views") or 0), "published": (v.get("created_time") or v.get("updated_time") or "")[:19] + "Z",
                            "url": "https://www.facebook.com" + (v.get("permalink_url") or "")} for v in vids[:6]]}
        u = _inner(_rt("INSTAGRAM_GET_USER_INFO", {"ig_user_id": "me", "fields": "id,username,followers_count,media_count"}, c["ig_acc"]))
        if isinstance(u, dict) and u.get("username"):
            med = _all("INSTAGRAM_GET_IG_USER_MEDIA", {"ig_user_id": "me", "limit": 100, "fields": "id,caption,timestamp,permalink,like_count,comments_count,insights.metric(views)"}, c["ig_acc"])
            o["instagram"] = {"username": u.get("username"), "followers": u.get("followers_count") or 0, "posts": u.get("media_count") or 0,
                "url": "https://www.instagram.com/" + u["username"], "views": sum(_ig_vw(m) for m in med),
                "likes_total": sum(int(m.get("like_count") or 0) for m in med), "comments_total": sum(int(m.get("comments_count") or 0) for m in med),
                "latest": [{"title": (m.get("caption") or "").split("\n")[0][:90], "views": _ig_vw(m), "likes": int(m.get("like_count") or 0),
                            "published": (m.get("timestamp") or "")[:19] + "Z", "url": m.get("permalink") or ""} for m in med[:6]]}
        res[key] = o
    out["others"] = res
    return out

_collect_with_empire = collect_social
def collect_social():
    return collect_others(_collect_with_empire())


# ---- TikTok for all 3 channels (owner 19 Dec: "live dasboard b update kar do") ----
TIKTOK = {"empire": ("Empire Maps", "empire-maps-tt", "empiremaps01"), "nobody": ("Nobody Leaves", "nobody-leaves-tt", "nobodyleaves01"),
          "stick": ("Stick Happens", "stick-happens-tt", "stickhappens01")}

def _tt_posts():
    """How many Shorts each channel sent to TikTok (from the Buffer ledgers), used when stats cannot be read."""
    R = "/repos/shehrozimtiaz0797-7/empire-maps-social"
    n = {"empire": 0, "nobody": 0, "stick": 0}
    for path, fn in (("tiktok_posted.json", lambda d: {"empire": len(d)}), ("tiktok_x.json", lambda d: {c: sum(1 for k in d if k.startswith(c + ":")) for c in ("nobody", "stick")})):
        r, e = proxy_execute("GET", R + "/contents/" + path, "github", query_params={"ref": "main"})
        if not e and isinstance(r, dict) and r.get("content"):
            try: n.update(fn(json.loads(base64.b64decode(r["content"]).decode())))
            except Exception: pass
    return n

def _tt_list(d):
    if isinstance(d, dict):
        for k in ("videos",):
            if isinstance(d.get(k), list): return d[k], d.get("cursor"), d.get("has_more")
        for v in d.values():
            if isinstance(v, (dict,)):
                x = _tt_list(v)
                if x[0] is not None: return x
    return None, None, None

def collect_tiktok(out):
    posts = _tt_posts(); res = {}
    for ch, (label, acc, user) in TIKTOK.items():
        o = {"label": label, "username": user, "url": "https://www.tiktok.com/@" + user, "posts_sent": posts.get(ch, 0)}
        st, e = run_composio_tool("TIKTOK_GET_USER_STATS", {"fields": ["follower_count", "likes_count", "video_count"]}, account=acc)
        if not e and st:
            d = st.get("data", st)
            def f(k):
                x = d
                for _ in range(4):
                    if isinstance(x, dict) and k in x: return x[k]
                    x = x.get("data", x.get("user")) if isinstance(x, dict) else None
                return None
            o.update({"followers": f("follower_count") or 0, "likes_total": f("likes_count") or 0, "videos": f("video_count") or 0, "connected": True})
            vids, cur = [], None
            for _ in range(6):
                a = {"max_count": 20}
                if cur: a["cursor"] = cur
                r, e2 = run_composio_tool("TIKTOK_LIST_VIDEOS", a, account=acc)
                if e2 or not r: break
                lst, cur, more = _tt_list(r.get("data", r))
                vids += lst or []
                if not more or not cur: break
            o["views"] = sum(int(v.get("view_count") or 0) for v in vids)
            o["latest"] = [{"title": (v.get("title") or v.get("video_description") or "")[:90], "views": int(v.get("view_count") or 0),
                            "published": dt.datetime.fromtimestamp(int(v.get("create_time") or 0), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if v.get("create_time") else "",
                            "url": v.get("share_url") or o["url"]} for v in vids[:6]]
        else:
            o.update({"connected": False, "videos": posts.get(ch, 0), "latest": []})
        res[ch] = o
    out["tiktok"] = res
    return out

_collect_with_others = collect_social
def collect_social():
    return collect_tiktok(_collect_with_others())


# ---- Blocky Nightmares (owner 22 Dec: "live dasboard b update kar do") ----
OTHERS["blocky"] = {"label": "Blocky Nightmares", "page": "1446349291903514", "fb_acc": "blocky-fb", "ig_acc": "blocky-ig"}

def _blocky_tiktok(out):
    # Blocky's TikTok goes through Buffer (no Composio TikTok connection): show how many videos were sent.
    n = 0
    r, e = proxy_execute("GET", "/repos/shehrozimtiaz0797-7/blocky-nightmares/contents/history.json", "github", query_params={"ref": "main"})
    if not e and isinstance(r, dict) and r.get("content"):
        try: n = sum(1 for h in json.loads(base64.b64decode(r["content"]).decode()) if h.get("videoId"))
        except Exception: pass
    out.setdefault("tiktok", {})["blocky"] = {"label": "Blocky Nightmares", "username": "blockynightmares2",
        "url": "https://www.tiktok.com/@blockynightmares2", "posts_sent": n, "connected": False, "videos": n, "latest": []}
    return out

_collect_with_tiktok = collect_social
def collect_social():
    return _blocky_tiktok(_collect_with_tiktok())

# ---- Would You Survive? (owner 23 Dec: "iska alag sy dashbaord bana kar do and isko mere dashboard b ma add kar do") ----
# Facebook Page "Would You Survive?" linked 23 Dec through the wys-page connection.
OTHERS["wys"] = {"label": "Would You Survive?", "page": "1540435052486811", "fb_acc": "wys-page", "ig_acc": "wys-ig"}

def _wys_tiktok(out):
    # TikTok goes through the owner's separate Buffer account: count the videos sent (history-wys.json).
    n = 0
    r, e = proxy_execute("GET", "/repos/shehrozimtiaz0797-7/blocky-nightmares/contents/history-wys.json", "github", query_params={"ref": "main"})
    if not e and isinstance(r, dict) and r.get("content"):
        try: n = sum(1 for h in json.loads(base64.b64decode(r["content"]).decode()) if h.get("videoId"))
        except Exception: pass
    out.setdefault("tiktok", {})["wys"] = {"label": "Would You Survive?", "username": "", "url": "https://www.tiktok.com",
        "posts_sent": n, "connected": False, "videos": n, "latest": []}
    return out

_collect_with_blocky = collect_social
def collect_social():
    return _wys_tiktok(_collect_with_blocky())


# ---- 23 Dec: "Would You Survive?" TikTok connected for reading stats (Composio alias wys-tt); posting stays on Buffer.
TIKTOK["wys"] = ("Would You Survive?", "wys-tt", "wouldyousurvive20")

def _wys_tiktok(out):
    return out   # real numbers now come from TIKTOK above


# ---- 23 Dec: the Blocky / Would You Survive YouTube numbers (blocky-nightmares stats.yml) lagged hours behind because
# GitHub delays scheduled runs; refresh them every time this hourly task saves the social numbers.
_save_social_plain = save_social
def save_social(s):
    out = _save_social_plain(s)
    try:
        proxy_execute("POST", "/repos/shehrozimtiaz0797-7/blocky-nightmares/actions/workflows/stats.yml/dispatches", "github", body={"ref": "main"})
    except Exception:
        pass
    return out


# ---- 23 Dec 21:45: Blocky Nightmares TikTok connected for reading stats (Composio alias blocky-tt); posting stays on Buffer.
# If the account cannot be read, keep the old Buffer count so nothing disappears from the dashboard.
TIKTOK["blocky"] = ("Blocky Nightmares", "blocky-tt", "blockynightmares2")
_blocky_tiktok_old = _blocky_tiktok
def _blocky_tiktok(out):
    o = (out.get("tiktok") or {}).get("blocky") or {}
    if o.get("connected"):
        return out
    return _blocky_tiktok_old(out)
def collect_social():
    return _wys_tiktok(_blocky_tiktok(_collect_with_tiktok()))

# ---- 27 Dec: YouTube watch time (owner: "mere dashboard ma watchtime b show hona chaye"). Only Composio can read YouTube Analytics.
# Add a channel here once its YouTube is connected in Composio: dashboard key -> (alias, first day of the channel). Read-only.
WATCH = {"empire": ("empire-maps", "2026-11-14")}   # owner: Empire Maps only
def collect_watch(out):
    old = {}
    try:
        r, e = proxy_execute("GET", "/repos/shehrozimtiaz0797-7/empire-maps-social/contents/social.json", "github", query_params={"ref": "stats"})
        old = (json.loads(base64.b64decode(r["content"]).decode()).get("watch") or {}) if not e else {}
    except Exception: pass
    res = {k: v for k, v in old.items() if k in WATCH}   # a channel that cannot be read keeps its last number
    for ch, (acc, start) in WATCH.items():
        try:
            r, e = run_composio_tool("YOUTUBE_QUERY_ANALYTICS", {"ids": "channel==MINE", "startDate": start, "endDate": dt.date.today().isoformat(),
                "metrics": "views,estimatedMinutesWatched", "dimensions": "creatorContentType"}, account=acc)
            rows = ((r or {}).get("data") or {}).get("rows") or []
            if rows:
                t = sum(x[2] for x in rows); live = [x for x in rows if x[0] == "liveStream"]; res[ch] = {"minutes": t, "long": sum(x[2] for x in rows if x[0] in ("videoOnDemand", "liveStream")), "live": sum(x[2] for x in live), "live_views": sum(x[1] for x in live)}   # long videos = what Studio > Earn counts (11 h there on 21 Dec)
        except Exception: pass
    out["watch"] = res
    return out
_collect_before_watch = collect_social
def collect_social():
    return collect_watch(_collect_before_watch())

# ---- 30 Dec 2026: Zikr Minute (6th channel). TikTok goes through Buffer: only the number of posts sent is known (zikr-tiktok.json in blocky-nightmares).
OTHERS["zikr"] = {"label": "Zikr Minute", "page": "1491444164062401", "fb_acc": "zikr-fb", "ig_acc": "zikr-ig"}
def _zikr_tiktok(out):
    n = 0
    try:
        r, e = proxy_execute("GET", "/repos/shehrozimtiaz0797-7/blocky-nightmares/contents/zikr-tiktok.json", "github", query_params={"ref": "main"})
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        n = 0 if e else sum(1 for v in json.loads(base64.b64decode(r["content"]).decode()).values() if v.get("at", "") <= now)
    except Exception: pass
    out.setdefault("tiktok", {})["zikr"] = {"label": "Zikr Minute", "username": "zikrminute", "url": "https://www.tiktok.com/@zikrminute", "posts_sent": n, "connected": False, "videos": n, "latest": []}
    return out
_collect_before_zikr = collect_social
def collect_social():
    return _zikr_tiktok(_collect_before_zikr())

# ---- 31 Dec 2026: Zikr Minute TikTok: real numbers once the Composio alias zikr-tt exists; until then the sent posts with their titles (views unknown).
TIKTOK["zikr"] = ("Zikr Minute", "zikr-tt", "zikrminute")
_zikr_tiktok_sent = _zikr_tiktok
def _zikr_tiktok(out):
    if ((out.get("tiktok") or {}).get("zikr") or {}).get("connected"): return out
    _zikr_tiktok_sent(out); z = out["tiktok"]["zikr"]
    try:
        rd = lambda repo, p: json.loads(base64.b64decode(proxy_execute("GET", "/repos/shehrozimtiaz0797-7/%s/contents/%s" % (repo, p), "github", query_params={"ref": "main"})[0]["content"]).decode())
        led = rd("blocky-nightmares", "zikr-tiktok.json"); names = {v["item"]: v["title"].split(" | ")[0] for v in rd("empire-maps-pipeline", "zikr/state.json")["slots"].values()}
        z["latest"] = [{"title": names.get(k, k), "views": None, "published": v["at"], "url": z["url"]} for k, v in sorted(led.items(), key=lambda x: x[1]["at"], reverse=True) if v["at"] <= dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")][:6]
    except Exception as e: print("zikr tiktok titles", str(e)[:200])
    return out

# ---- 2 Jan 2027: Welcome to Duskville (7th channel; also on the client page, owner's wish). All accounts are connected in Composio.
OTHERS["dusk"] = {"label": "Welcome to Duskville", "page": "1581042811756886", "fb_acc": "duskville-fb", "ig_acc": "duskville-ig"}
TIKTOK["dusk"] = ("Welcome to Duskville", "duskville-tt", "welcometoduskville")
