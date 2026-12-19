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
