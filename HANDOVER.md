# HANDOVER: channels ko Claude ke saath ya Claude ke baghair chalana

Likha: 11 Dec 2026. Owner: Shehroz. Claude Max plan 13 Dec ko khatam ho raha hai.

## Do option

| | Option A: Max plan le liya | Option B: Max nahi liya (GitHub mode) |
|---|---|---|
| Empire Maps (4 Shorts/din) | GitHub, jaisa abhi | GitHub, jaisa abhi |
| Malaysia Student Life (3 Shorts/din) | GitHub + Claude backup | GitHub + GitHub backup |
| FB/IG reels (4/din) | Claude scheduled task | GitHub `post-reels.yml` |
| Playlist sync | Claude scheduled task | GitHub `playlist-sync.yml` |
| Comment replies | Claude scheduled task | Band (isay AI chahiye) |
| Roz ki check + fixing | Claude scheduled task | Pro/naya Claude account (1 task/din), ya khud |

**Option A:** kuch nahi karna. Sab waise hi chalta rahega.

**Option B:** neeche diye gaye steps karne hain.

## Option B ke steps (GitHub mode on karna)

### 1. Composio API key
1. composio.dev par login karein (wohi account jo Claude se juda hai).
2. Settings → API Keys → key copy karein. **Chat mein kabhi na bhejein.**

### 2. Connected account IDs
Composio dashboard → Connected Accounts. Wahan har connection ka ID hota hai (`ca_...` se shuru hota hai):
- Facebook (Empire Maps Page)
- Instagram (@empiremaps01)
- YouTube (Empire Maps channel)

### 3. GitHub Secrets
Har repo mein: Settings → Secrets and variables → Actions → **New repository secret**

**empire-maps-social**
- `COMPOSIO_API_KEY`
- `COMPOSIO_FB_ACCOUNT` (Facebook ka `ca_...`)
- `COMPOSIO_IG_ACCOUNT` (Instagram ka `ca_...`)

**empire-maps-pipeline**
- `COMPOSIO_API_KEY`
- `COMPOSIO_YT_ACCOUNT` (YouTube ka `ca_...`)

**malaysia-student-life:** koi secret nahi chahiye.

### 4. Pehle test karein
1. empire-maps-social → Actions → "Post reels to Facebook & Instagram (GitHub mode)".
2. **Run workflow** dabayen, mode = **test** rakhein.
3. Test mode mein Facebook par sirf draft banta hai aur Instagram par kuch publish nahi hota.
4. Log mein "Facebook: OK" aur "Instagram container OK" aana chahiye.

### 5. Switch on
Teeno repos mein: Settings → Secrets and variables → Actions → **Variables** tab → New variable:
- Name: `RUN_ON_GITHUB`
- Value: `true`

Ab schedule se reels, playlist aur Malaysia backup GitHub par chalenge.

**Zaroori:** GitHub mode on karne ke baad Claude ki purani scheduled tasks band honi chahiye, warna reels do baar post hongi. Plan khatam hone par wo khud band ho jaati hain.

### 6. Wapas Option A par jaana ho
`RUN_ON_GITHUB` variable delete kar dein ya `false` kar dein.

## Naye Claude account (Pro) mein roz ki check
1. Naye account mein Composio connector jodein. Wohi Composio account rakhein, taake YouTube/GitHub/FB/IG ke connection waise hi rahein.
2. Claude ko `ops/claude-tasks.md` dikha kar kahein ke "Daily channel check" wali scheduled task bana de.
3. Pro mein sirf yahi 1 task rakhein.

## Kya kahan hai
- **Empire Maps:** repo `empire-maps-pipeline`. Shorts cron-job.org se `daily-shorts.yml` chalate hain. Tabdeeliyon ka record `CHANGES.md` mein hai.
- **Malaysia Student Life:** repo `malaysia-student-life` (`daily.yml`).
- **FB/IG reels:** repo `empire-maps-social` (`make_reel.py`, `post_reel.py`, `posted.json`).
- **Days Left:** repo `khufia-ghar`. Owner ke kehne par band hai (`daily.yml` disabled).
- **Band channels:** AI Wala, Keep Your Eyes Shut, FrontLines Maps, Only Geniuses.

## Agar kuch toot jaye
| Masla | Hal |
|---|---|
| YouTube upload `invalid_grant` | Refresh token expire. OAuth Playground se naya token banayein, aur us repo ka secret `YT_REFRESH_TOKEN` update karein. |
| Gemini 403 "free tier not available" | AI Studio mein us project ki nayi key banayein jo kaam kar raha hai, phir secret `GEMINI_API_KEY` update karein. |
| FB/IG post fail | Composio mein Facebook/Instagram dobara connect karein. Agar ID badal jaye to secrets mein naya `ca_...` daalein. |
| Run fail | GitHub → Actions → run → log dekhein. Ya Claude ko log dikhayein. |
