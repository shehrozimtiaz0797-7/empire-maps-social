"""Post the newest Empire Maps reel to TikTok through Buffer (Buffer is an official TikTok partner).

Runs in GitHub Actions (.github/workflows/tiktok.yml), independent of Claude.
Secret: BUFFER_API_KEY (Buffer -> publish.buffer.com/settings/api).
Env:
  REEL_URL   public, commit-pinned URL of reel.mp4 on the "reels" branch
  META_FILE  path of that reel's meta.json
  MODE       "post" (default) or "test" (saves a Buffer draft only, nothing is published)
Remembers what it posted in tiktok_posted.json, so a reel never goes to TikTok twice.
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

API = "https://api.buffer.com"
KEY = os.environ.get("BUFFER_API_KEY", "").strip()
MODE = os.environ.get("MODE", "post").strip() or "post"
REEL_URL = os.environ["REEL_URL"]
META_FILE = os.environ.get("META_FILE", "meta.json")
LOG = "tiktok_posted.json"


def gql(query):
    req = urllib.request.Request(API, data=json.dumps({"query": query}).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            out = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"Buffer HTTP {e.code}: {e.read().decode()[:500]}")
    if out.get("errors"):
        sys.exit("Buffer error: " + json.dumps(out["errors"])[:800])
    return out["data"]


def s(text):
    """A GraphQL string literal (JSON escaping is valid GraphQL)."""
    return json.dumps(text, ensure_ascii=False)


def tiktok_channel():
    orgs = gql("query { account { organizations { id name } } }")["account"]["organizations"]
    for o in orgs:
        chans = gql("query { channels(input: { organizationId: %s }) { id name service } }" % s(o["id"]))["channels"]
        for c in chans:
            # 19 Dec: Buffer now has 3 TikTok channels (Empire, Nobody, Stick): match Empire by name, never "the first one"
            if str(c.get("service", "")).lower() == "tiktok" and "empire" in str(c.get("name", "")).lower().replace(" ", ""):
                return c
    sys.exit("No Empire Maps TikTok channel found in Buffer (name must contain 'empire').")


def caption(meta):
    # TikTok has no clickable links in captions: keep the title, the YouTube handle and the hashtags
    text = meta.get("tiktok_caption") or meta.get("caption") or meta["title"]
    return text[:2000]


def main():
    if not KEY:
        sys.exit("Missing secret BUFFER_API_KEY.")
    meta = json.load(open(META_FILE))
    posted = json.load(open(LOG)) if os.path.exists(LOG) else []
    if MODE == "post" and any(p.get("title") == meta["title"] for p in posted):
        print("Already on TikTok:", meta["title"], "- waiting for a new Short.")
        return
    ch = tiktok_channel()
    print("TikTok channel:", ch.get("name"), "| reel:", meta["title"], "| mode:", MODE)
    draft = "saveToDraft: true," if MODE == "test" else ""
    q = """mutation {
  createPost(input: {
    text: %s,
    channelId: %s,
    schedulingType: automatic,
    mode: shareNow,
    %s
    assets: [ { video: { url: %s } } ]
  }) {
    ... on PostActionSuccess { post { id status } }
    ... on MutationError { message }
  }
}""" % (s(caption(meta)), s(ch["id"]), draft, s(REEL_URL))
    res = gql(q)["createPost"]
    if res.get("message"):
        sys.exit("Buffer refused the post: " + res["message"])
    post = res.get("post") or {}
    print("Buffer post OK:", post.get("id"), post.get("status"))
    if MODE == "test":
        print("Test only: saved as a Buffer draft, nothing published.")
        return
    posted.append({"title": meta["title"], "youtube_url": meta.get("youtube_url"), "buffer_post_id": post.get("id"),
                   "posted_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")})
    json.dump(posted, open(LOG, "w"), indent=2)


if __name__ == "__main__":
    main()
