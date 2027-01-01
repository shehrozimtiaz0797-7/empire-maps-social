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
            out.append(dict(c, org=o["id"]))
    return out


norm = lambda x: re.sub(r"[^a-z0-9]", "", re.sub(r"#\w+", "", x or "").lower())[:40]


def have(tt):
    """what Buffer already holds for this TikTok account (planned and sent): [(short title, time, status)]; 1 Jan 2027: two Shorts went out twice"""
    d = gql("query { posts(input: { organizationId: %s, filter: { channelIds: [%s] } }, first: 50) { edges { node { status dueAt sentAt text } } } }" % (s(tt["org"]), s(tt["id"])))
    return [(norm(n["text"]), dt.datetime.fromisoformat((n.get("sentAt") or n.get("dueAt") or "2000-01-01T00:00:00Z").replace("Z", "+00:00")), n.get("status")) for n in (e["node"] for e in d["posts"]["edges"])]


def refused(tt):
    """posts that Buffer / TikTok did NOT publish (daily limit, spam block): {buffer post id: (short title, message)}; 1 Jan 2027: such a film stayed in the ledger as sent"""
    d = gql("query { posts(input: { organizationId: %s, filter: { channelIds: [%s] } }, first: 50) { edges { node { id status text error { message } } } } }" % (s(tt["org"]), s(tt["id"])))
    return {n["id"]: (norm(n["text"]), (n.get("error") or {}).get("message") or "") for n in (e["node"] for e in d["posts"]["edges"]) if n.get("status") == "error"}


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
        for ch in MATCH:
            tt = find(chs, MATCH[ch])
            for n, at, st in sorted(have(tt), key=lambda x: x[1])[-16:]:
                print("PLAN", ch, at.strftime("%d %b %H:%M UTC"), st, n)
            d = gql("query { posts(input: { organizationId: %s, filter: { channelIds: [%s] } }, first: 50) { edges { node { id status dueAt text error { message } } } } }" % (s(tt["org"]), s(tt["id"])))
            for n in (e["node"] for e in d["posts"]["edges"]):
                if n["status"] == "error":
                    print("ERROR", ch, n["id"], n["dueAt"], n["text"][:50].replace("\n", " "), "|", json.dumps(n.get("error"))[:400])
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
        try:
            old, no = have(tt), refused(tt)
        except Exception as e:
            print(ch, "failed: cannot see what is planned, so nothing is sent:", e); bad += 1; continue
        # a film that was certainly not published goes back in the line (at most 3 tries); any other error needs a look at the account first
        for k in [k for k, x in led.items() if x.get("buffer_post_id") in no]:
            n, msg = no[led[k]["buffer_post_id"]]
            if any(o == n and st != "error" for o, _, st in old):
                continue
            if sum(x[0] == n for x in no.values()) < 3 and ("posting limit" in msg or "blocked it from publishing" in msg):
                print(ch, "was not published, back in the line:", led[k]["title"], "|", msg[:90]); del led[k]
            else:
                print(ch, "was not published, look at the account:", led[k]["title"], "|", msg[:200])
        due = []
        for k, v in xp.items():
            if v["ch"] != ch or k in led or not v.get("url") or not v.get("publishAt"):
                continue
            pa = dt.datetime.fromisoformat(v["publishAt"].replace("Z", "+00:00"))
            if -46 * 3600 < (NOW - pa).total_seconds() < 48 * 3600:
                due.append((pa, k, v))
        # TikTok marks many posts in a short time, or the same post twice, as spam (1 Jan 2027). So: at most ONE late film per run,
        # 3 hours away from every other post, never more than 5 posts in 24 hours, and nothing that Buffer already has.
        late = 0
        for pa, k, v in sorted(due, key=lambda x: x[0]):
            if pa <= NOW and not public(v["videoId"]):
                continue
            if any(n == norm(v["title"]) and st != "error" for n, _, st in old):
                print(ch, "already in Buffer, not sent again:", v["title"])
                led[k] = {"title": v["title"], "buffer_post_id": "already there", "posted_utc": pa.strftime("%Y-%m-%dT%H:%M:%SZ"), "channel": tt.get("name")}
                continue
            if pa > NOW + dt.timedelta(minutes=4):
                at = pa
            else:
                at = NOW + dt.timedelta(minutes=5)
                near = [x for _, x, _ in old if abs((x - at).total_seconds()) < 3 * 3600]
                day = [x for _, x, st in old if st != "error" and abs((x - at).total_seconds()) < 24 * 3600 and x <= at]
                if late or near or len(day) >= 5:
                    print(ch, "waits for a free time:", v["title"]); continue
                late += 1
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
            old.append((norm(v["title"]), at, "scheduled"))
            print(ch, "-> TikTok", tt.get("name"), at.strftime("%d %b %H:%M UTC"), ":", title)
    json.dump(led, open(LEDGER, "w"), indent=1, ensure_ascii=False)
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
