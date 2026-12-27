# The website and accounts

Three pages, hosted free by GitHub Pages:

| Page | What it is for |
|---|---|
| Home | What ADA does, with a simulation of the lock |
| Download | The newest installer from this project's Releases, with its size and checksum |
| My ADA | Sign in on any device: your timetable, goals, and whether your feed is locked. Add, finish and drop tasks |

The address will be **https://yashvardhan-unlimited.github.io/ADA-Anti-Doom-App/**

The app and the website use the same account. There is no server of our own: both talk to the Supabase project in `backend/dashboard/account.json`. Its publishable key is made to be public. What protects the data is in `sync.sql`: a person can only reach their own rows.

## Put it online

**1. Supabase: let people make accounts**

1. Open **SQL Editor**, paste all of [accounts.sql](../backend/dashboard/accounts.sql) and press **Run**, once. It comes after `sync.sql`. It gives each person 3 MB, stops at 120 people so that the free database can't fill up, and lets people delete their account.
2. Under **Authentication → Sign In / Providers**, turn on **Allow new users to sign up**.
3. On the same page, open **Email** and turn off **Confirm email**. Supabase's own emails only reach members of your project, so nobody else could confirm. The price: someone can use an email address that isn't theirs.

**2. GitHub: switch on the website**

1. Open the repository → **Settings → Pages**. Under **Source**, choose **GitHub Actions**.
2. Merge the branch into `main`:
   ```
   git switch main
   git merge website
   git push
   ```
3. Open **Actions → Website**. When it is green, the website is online. Every later change on `main` puts itself online.

**3. GitHub: something to download**

1. Open **Releases → Draft a new release**. Tag: `v1.1.0`.
2. Add the installer, `D:\ADA\dist\ADA-Setup.exe`. The file must be called exactly **ADA-Setup.exe**, or the website and ADA's own updates don't find it.
3. Paste the text from [release-notes.md](release-notes.md) and press **Publish release**.

Until then the Download page says that nothing is published yet.

## What the website can't do

It can't lock a feed, ring an alarm, listen, or use Sarvam. A task that you add without a time gets one as soon as ADA is on at one of your laptops.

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
