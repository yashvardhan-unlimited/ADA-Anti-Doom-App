# The website and accounts

**https://anti-doom-app.vercel.app/**, five pages, hosted free by Vercel:

| Page | What it is for |
|---|---|
| Home | What ADA does, with a simulation of the lock, and the robot with eight of its reactions. After a change to the robot, `scripts\make_robot.py` draws it again |
| Try it now | The planner in the browser: one sentence becomes a timetable, and a missed task moves. It asks the small server from [deploy.md](deploy.md). Hidden until its switch is on ([GO_LIVE.md](GO_LIVE.md#4-the-switch)) |
| Guide | How to set ADA up and use her, in plain words, with answers to common problems |
| Download | The newest installer from this project's Releases, with its size and checksum |
| My ADA | Sign in on any device: your timetable, goals, and whether your feed is locked. Add, finish and drop tasks |

The app and the website use the same account. They need no server of our own: both talk to the Supabase project in `backend/dashboard/account.json`. Its publishable key is made to be public. What protects the data is in `sync.sql`: a person can only reach their own rows. In `friends.sql`, an accepted friend also gets a few totals, and nothing else.

## Put it online

**1. Supabase: let people make accounts**

1. Open **SQL Editor**, paste all of [accounts.sql](../backend/dashboard/accounts.sql) and press **Run**, once. It comes after `sync.sql`. It gives each person 3 MB, stops at 120 people so that the free database can't fill up, and lets people delete their account.
   For the **Friends** page, do the same once with [friends.sql](../backend/dashboard/friends.sql), after `accounts.sql`. It should say "Success". Without it, Friends says "isn't available for this account yet", and everything else works. If it stops with an error, nothing was changed.
2. Under **Authentication → Sign In / Providers**, turn on **Allow new users to sign up**.
3. On the same page, open **Email** and turn off **Confirm email**. Supabase's own emails only reach members of your project, so nobody else could confirm. The price: someone can use an email address that isn't theirs.

**2. GitHub: bring the code to `main`**

```
git switch main
git merge origin/release-1.2
git push
```

**3. Vercel: put the website online**

1. Sign in at https://vercel.com with GitHub.
2. Choose **Add New → Project** and import **ADA-Anti-Doom-App**.
3. Pick a project name. It becomes the address: `NAME.vercel.app`.
4. Leave every other setting alone, because `vercel.json` has them. No environment variables are needed. Never put the Sarvam key there.
5. Press **Deploy**. Every later push to `main` puts itself online.

**4. The address in the app**

Three files link to the website: `backend/dashboard/index.html` (the Account page), `web/try.html` and `docs/release-notes.md`. They have https://anti-doom-app.vercel.app/ now. If the address changes, change it there and build the installer again.

**5. GitHub: something to download**

1. Open **Releases → Draft a new release**. Tag: `v1.2.0`.
2. Add the installer, `D:\ADA\build\accounts\dist\ADA-Setup.exe`. The file must be called exactly **ADA-Setup.exe**, or the website and ADA's own updates don't find it.
3. Paste the text from [release-notes.md](release-notes.md) and press **Publish release**.

Until then the Download page says that there is no installer yet.

It wears the app's Dark theme. **Classic** at the top changes the look.

## What the website can't do

It can't lock a feed, ring an alarm or listen. Only Try it now uses Sarvam, and nothing from it is kept. A task that you add in My ADA without a time gets one as soon as ADA is on at one of your laptops.

## Good to know

- **Today's numbers** (scrolls left, the lock, minutes of study and screen time) are only online if you tick that on ADA's Account page. Never which app, website or video.
- **There is no "forgot password" yet.** It would need an email service. You can remove a person in Supabase under **Authentication → Users**.
- **You run the database,** so you could read what people keep there. The page says so before someone makes an account.
- **After the hackathon,** turn off new sign-ups again if you don't want to look after other people's data.
- **Supabase pauses** a free project after about a week without use. Open it before you show the website to a judge.

## Try it on your own computer

```
.venv\Scripts\python scripts\make_site.py build\site
.venv\Scripts\python -m http.server 8900 --bind 127.0.0.1 --directory build\site
```
Then open http://127.0.0.1:8900
