"""Post the newest Empire Maps reel to the Facebook Page and Instagram, without Claude.

Runs in GitHub Actions after make_reel.py (see .github/workflows/post-reels.yml).
It does what the Claude scheduled task "Empire Maps -> Facebook & Instagram reels" did, through the
Composio REST API (same Facebook / Instagram connections as before).

Secrets (repo Settings -> Secrets and variables -> Actions):
  COMPOSIO_API_KEY      Composio API key (dashboard -> Settings -> API keys)
  COMPOSIO_FB_ACCOUNT   optional: Facebook connection id (default: facebook_retame-seta)
  COMPOSIO_IG_ACCOUNT   optional: Instagram connection id (default: instagram_partly-deul)
  COMPOSIO_USER_ID      optional: the Composio user id the connections belong to

Env:
  REEL_URL   public URL of reel.mp4 (a commit-pinned raw.githubusercontent.com link, so no stale cache)
  MODE       "post" (default) or "test": test makes a Facebook DRAFT and an unpublished Instagram
             container only, and does not touch posted.json.
"""
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.request

PAGE_ID = "1400973856439976"          # Facebook Page "Empire Maps"
IG_USER_ID = "30461097920156749"      # Instagram @empiremaps01 (Business)
API = "https://backend.composio.dev/api/v3/tools/execute/"

KEY = os.environ.get("COMPOSIO_API_KEY", "").strip()
# Composio account ids of the Empire Maps connections (not secret; a secret with the same name overrides them)
FB_ACC = os.environ.get("COMPOSIO_FB_ACCOUNT", "").strip() or "facebook_retame-seta"
IG_ACC = os.environ.get("COMPOSIO_IG_ACCOUNT", "").strip() or "instagram_partly-deul"
USER = os.environ.get("COMPOSIO_USER_ID", "").strip()
MODE = os.environ.get("MODE", "post").strip() or "post"
REEL_URL = os.environ["REEL_URL"]


def run(slug, account, args, tries=3):
    body = {"connected_account_id": account, "arguments": args}
    if USER:
        body["user_id"] = USER
    req = urllib.request.Request(API + slug, data=json.dumps(body).encode(), method="POST",
                                 headers={"x-api-key": KEY, "Content-Type": "application/json"})
    for a in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                out = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            out = {"successful": False, "error": f"HTTP {e.code}: {e.read().decode()[:400]}"}
            if e.code < 500:
                return out
        except Exception as e:  # network hiccup
            out = {"successful": False, "error": repr(e)}
        if out.get("successful"):
            return out
        print(f"  {slug} try {a + 1} failed: {str(out.get('error'))[:300]}")
        time.sleep(20 * (a + 1))
    return out


def find(d, *keys):
    """First value for any of keys anywhere in a nested dict/list (Composio wraps results differently per tool)."""
    if isinstance(d, dict):
        for k in keys:
            if d.get(k):
                return d[k]
        for v in d.values():
            hit = find(v, *keys)
            if hit:
                return hit
    elif isinstance(d, list):
        for v in d:
            hit = find(v, *keys)
            if hit:
                return hit
    return None


def main():
    if not (KEY and FB_ACC and IG_ACC):
        sys.exit("Missing secret COMPOSIO_API_KEY.")
    meta = json.load(open("out/meta.json"))
    posted = json.load(open("posted.json"))
    if MODE == "post" and any(p.get("title") == meta["title"] for p in posted):
        print("Already posted:", meta["title"], "- no new Short yet.")
        return
    print("Reel:", meta["title"], "| mode:", MODE, "|", REEL_URL)
    rec = {"title": meta["title"], "youtube_url": meta.get("youtube_url")}

    fb = run("FACEBOOK_PUBLISH_PAGE_REEL", FB_ACC, {
        "page_id": PAGE_ID, "file_url": REEL_URL, "title": meta["title"],
        "description": meta["fb_description"], "video_state": "DRAFT" if MODE == "test" else "PUBLISHED",
        "is_ai_generated": True})
    rec["fb_video_id"] = find(fb.get("data"), "video_id", "id") if fb.get("successful") else None
    print("Facebook:", "OK " + str(rec["fb_video_id"]) if fb.get("successful") else "FAILED " + str(fb.get("error"))[:400])

    ig = run("INSTAGRAM_POST_IG_USER_MEDIA", IG_ACC, {
        "ig_user_id": IG_USER_ID, "video_url": REEL_URL, "caption": meta["caption"],
        "media_type": "REELS", "share_to_feed": True})
    cid = find(ig.get("data"), "creation_id", "id") if ig.get("successful") else None
    if not cid:
        print("Instagram container: FAILED", str(ig.get("error"))[:400])
    elif MODE == "test":
        print("Instagram container OK (test, not published):", cid)
    else:
        pub = run("INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH", IG_ACC, {
            "ig_user_id": IG_USER_ID, "creation_id": cid, "max_wait_seconds": 240})
        rec["ig_media_id"] = find(pub.get("data"), "id", "media_id") if pub.get("successful") else None
        print("Instagram:", "OK " + str(rec["ig_media_id"]) if pub.get("successful") else "FAILED " + str(pub.get("error"))[:400])

    if MODE == "test":
        return
    if rec.get("fb_video_id") or rec.get("ig_media_id"):
        rec["posted_utc"] = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
        rec["via"] = "github"
        posted.append(rec)
        json.dump(posted, open("posted.json", "w"), indent=2)
        print("posted.json updated")
    if not (rec.get("fb_video_id") and rec.get("ig_media_id")):
        sys.exit("At least one platform failed (see above).")


if __name__ == "__main__":
    main()
