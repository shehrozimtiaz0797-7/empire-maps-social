# BACKUP: agar Claude ya computer band ho jaye

Likha: 19 Dec 2026. Owner Shehroz ne kaha: "agr kal ko mera computer ya claude band b hu jay to sab chalta rahy khuch b na ruky".

Aapke computer par kuch nahi chalta. Sab kuch cloud mein chalta hai (GitHub + Composio). Claude ke scheduled tasks ke saath ab
har zaroori kaam ka **GitHub backup** bhi hai. Backup hamesha ON rehta hai aur Claude ke ~30 minute baad chalta hai.
Agar Claude ne kaam kar diya ho to backup kuch nahi karta (ledgers ki wajah se koi cheez do baar post nahi hoti).
Agar Claude band ho, to backup khud kaam kar deta hai. Koi switch dabane ki zaroorat nahi.

| Kaam | Asal (main) | Backup (Claude ke baghair) |
|---|---|---|
| Empire Maps YouTube (4/din) | GitHub `empire-maps-pipeline/daily-shorts.yml` + cron-job.org | khud GitHub par hai |
| Nobody Leaves YouTube (4/din) | GitHub `khufia-ghar/nlh-daily.yml` (Gemini likhta hai) | khud GitHub par hai |
| Stick Happens YouTube (4/din) | Claude writer task likhta hai, GitHub `stick-happens/daily.yml` banata hai | `khufia-ghar/stick-backup.yml` (02:35 MY) Gemini se kami wali skits likhta hai, daily.yml unhein le leta hai |
| Empire FB + IG reels | Claude task | `empire-maps-social/post-reels.yml` (har slot ke 30 min baad) |
| Nobody + Stick FB + IG reels | Claude task | `empire-maps-social/backup-xpost.yml` (har slot ke 30 min baad) |
| Dashboard YouTube numbers | GitHub `live-stats.yml` | khud GitHub par hai |
| Dashboard FB/IG numbers | Claude hourly task | `empire-maps-social/backup-stats.yml` (har 2 ghante) |
| Malaysia Student Life | GitHub `daily.yml` | `backup.yml` (17:47 MY) |

**Backup dimagh (Gemini)** — `empire-maps-pipeline/brain.yml`, roz 10:37 AM MY:
- Google Trends (US, UK, India, Pakistan, Canada, Australia, Philippines) -> Gemini safe topics chunta hai -> Stick backup skits unhi par.
- Watchdog: har channel ki uploads aur FB/IG posts check karta hai, failed runs dhoondta hai -> **GitHub issue = aapko email**.
  Claude band ho to roz report; Claude chal raha ho to sirf masla hone par.
- Claude band ho to: Empire comments ke jawab (Gemini, usi zabaan mein, safe) aur playlist sync.
Claude "band" tab mana jata hai jab growth/log.json 36 ghante se update na hua ho.

Ab bhi sirf Claude kar sakta hai: naye formats banana/badalna aur toota hua code khud theek karna.

## Backup ke Composio connections
GitHub backups ek alag Composio key (`COMPOSIO_API_KEY` secret) use karte hain. Us mein: Facebook `empire-maps-fb` (teeno Pages),
Instagram `empire-maps-ig`, `nobody-leaves-ig`, `stick-happens-ig`. Kabhi Facebook/Instagram password badlein ya token expire ho to:
GitHub -> empire-maps-social -> Actions -> "Backup - Composio connections" -> Run workflow, ops =
`[{"name":"instagram","action":"add","alias":"stick-happens-ig"}]` (jo account chahiye) -> log mein link milega.

## Backup band karna ho
Repo Settings -> Secrets and variables -> Actions -> Variables -> `BACKUP_OFF` = `true` (empire-maps-social, khufia-ghar, malaysia-student-life).

## Agar kuch toot jaye
| Masla | Hal |
|---|---|
| YouTube `invalid_grant` | Refresh token expire. OAuth Playground se naya token, us repo ka secret update karein. |
| Gemini 403/429 | AI Studio se nayi key, secret `GEMINI_API_KEY` update (khufia-ghar). |
| FB/IG post fail | Composio mein us account ko dobara connect karein (upar wala tareeqa). |
