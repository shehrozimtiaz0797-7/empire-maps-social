"""TikTok (through Buffer) for Nobody Leaves and Stick Happens, and a channel lister.
Owner 19 Dec 2026: TikTok accounts for all 3 channels, 4 videos a day each, added in Buffer.

usage:
  python tiktok_x.py list            -> prints the Buffer channels (id, name, service)
  python tiktok_x.py post            -> posts the oldest public Nobody/Stick Short not yet on TikTok (one per channel)
Secret: BUFFER_API_KEY. Reads xposted.json (pinned video URLs from the Facebook/Instagram cross-poster) and keeps its
own ledger tiktok_x.json, so a Short goes to TikTok once. The TikTok channel is matched by name, never "the first one".
"""
import datetime as dt, json, os, re, sys, urllib.error, urllib.request

API = "https://api.buffer.com"
KEY = os.environ.get("BUFFER_API_KEY", "").strip()
LEDGER = "tiktok_x.json"
MATCH = {"nobody": ["nobody"], "stick": ["stick"]}
TAGS = {"nobody": "#horror #scarystories #horrortok #creepy #pov #animation #fyp #foryou",
        "stick": "#stickman #comedy #funny #relatable #animation #comedytok #fyp #foryou"}
NOW = dt.datetime.now(dt.timezone.utc)


def gql(query):
    req = urllib.request.Request(API, data=json.dumps({"query": query}).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            out = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Buffer HTTP {e.code}: {e.read().decode()[:400]}")
    if out.get("errors"):
        raise RuntimeError("Buffer error: " + json.dumps(out["errors"])[:600])
    return out["data"]


def s(t):
    return json.dumps(t, ensure_ascii=False)


def channels():
    out = []
    for o in gql("query { account { organizations { id name } } }")["account"]["organizations"]:
        for c in gql("query { channels(input: { organizationId: %s }) { id name service } }" % s(o["id"]))["channels"]:
            out.append(c)
    return out


def find(chs, words):
    for c in chs:
        if str(c.get("service", "")).lower() != "tiktok":
            continue
        n = re.sub(r"[^a-z]", "", str(c.get("name", "")).lower())
        if any(w in n for w in words):
            return c
    return None


def public(video_id):
    try:
        u = "https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v=" + video_id
        return urllib.request.urlopen(u, timeout=20).status == 200
    except Exception:
        return False


def main():
    if not KEY:
        sys.exit("Missing secret BUFFER_API_KEY.")
    mode = sys.argv[1] if len(sys.argv) > 1 else "post"
    chs = channels()
    if mode == "list":
        for c in chs:
            print(c.get("service"), "|", c.get("name"), "|", c.get("id"))
        return
    xp = json.load(open("xposted.json")).get("items", {})
    led = json.load(open(LEDGER)) if os.path.exists(LEDGER) else {}
    bad = 0
    for ch in ("nobody", "stick"):
        tt = find(chs, MATCH[ch])
        if not tt:
            print(ch, ": no TikTok channel with that name in Buffer"); bad += 1; continue
        # 31 Dec 2026 (owner: every video everywhere at its own time): films are planned in Buffer up to 46 h ahead for the exact YouTube time;
        # films that are late are all sent, 25 minutes apart
        due = []
        for k, v in xp.items():
            if v["ch"] != ch or k in led or not v.get("url") or not v.get("publishAt"):
                continue
            pa = dt.datetime.fromisoformat(v["publishAt"].replace("Z", "+00:00"))
            if -46 * 3600 < (NOW - pa).total_seconds() < 48 * 3600:
                due.append((pa, k, v))
        late = 0
        for pa, k, v in sorted(due, key=lambda x: x[0]):
            if pa <= NOW and not public(v["videoId"]):
                continue
            if pa > NOW + dt.timedelta(minutes=4):
                at = pa
            else:
                at = NOW + dt.timedelta(minutes=4 + 25 * late); late += 1
            title = re.sub(r"\s*#shorts\s*$", "", v["title"], flags=re.I).strip()
            text = f"{title}\n\n{TAGS[ch]}"   # 20 Dec: no YouTube mention on TikTok
            q = """mutation { createPost(input: { text: %s, channelId: %s, schedulingType: automatic, mode: customScheduled, dueAt: %s,
              assets: [ { video: { url: %s } } ] }) { ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }""" % (
                s(text), s(tt["id"]), s(at.strftime("%Y-%m-%dT%H:%M:%SZ")), s(v["url"]))
            try:
                res = gql(q)["createPost"]
            except Exception as e:
                print(ch, "failed:", e); bad += 1; break
            if res.get("message"):
                print(ch, "Buffer refused:", res["message"]); bad += "limit reached" not in res["message"]; break   # 10 planned posts are the most Buffer allows; the next run goes on
            led[k] = {"title": title, "buffer_post_id": (res.get("post") or {}).get("id"), "posted_utc": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
                      "channel": tt.get("name")}
            json.dump(led, open(LEDGER, "w"), indent=1, ensure_ascii=False)
            print(ch, "-> TikTok", tt.get("name"), at.strftime("%d %b %H:%M UTC"), ":", title)
    json.dump(led, open(LEDGER, "w"), indent=1, ensure_ascii=False)
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
