# The server behind "Try it now"

The page **Try it now** is part of the [website](website.md) on Vercel. Its planner needs Python and a Sarvam key, so a small service in `cloud/` does that part.
Only that page may ask it: `SITE` in `cloud/app.py` is the website's address. These steps put it on [Render](https://render.com), which has a free plan. They take about 15 minutes. [GO_LIVE.md](GO_LIVE.md) says when to do them.

**It is switched off at first.** While `web/try.json` says `"on": false`, the website and the README don't mention "Try it now". `scripts/try_it_now.py on` asks the server, and switches it on only if it answers.

## Before you start

1. Test the page on your own computer:
   ```
   .venv\Scripts\python -m uvicorn cloud.app:app --port 8900
   ```
   Open http://localhost:8900, make a plan and press "I missed this". Without a key the page uses ADA's own rules and says so.
   Press Ctrl+C in the terminal to stop it.
2. Make a **second Sarvam key** in the [Sarvam dashboard](https://indus.sarvam.ai/key-management), only for the website. If something goes wrong, you can delete it and your own ADA keeps working.
3. The code must be on GitHub, on `main`.

## Put it online

1. Open https://render.com and sign up with GitHub. The free plan's page doesn't ask for a card. If Render asks for one, you can stop here: nothing has been charged.
2. Click **New**, then **Web Service**. Choose the **Git Provider** tab and connect GitHub. Pick the repository `ADA-Anti-Doom-App`.
3. Fill in the form:

   | Field | Value |
   |---|---|
   | Name | `ada-try`. The website looks for it at `https://ada-try.onrender.com` |
   | Region | Singapore |
   | Branch | `main` |
   | Language | Python 3 |
   | Build Command | `pip install -r cloud/requirements.txt` |
   | Start Command | `uvicorn cloud.app:app --host 0.0.0.0 --port $PORT --no-access-log` |
   | Compute plan | **Free** |

4. Open **Advanced**. Add three environment variables, and the health check path:

   | Key | Value |
   |---|---|
   | `SARVAM_API_KEY` | the second key. Paste it only here, never into a file or a chat |
   | `ADA_ASKS_PER_DAY` | `200` |
   | `PYTHON_VERSION` | `3.14.10` |

   Health check path: `/health`. If there is a field **Auto-Deploy**, choose **Off**: the server then changes only when you press **Manual Deploy**.
5. Click **Deploy web service** and wait until it says that it is live. The address is at the top of the page.
   If the name was taken, the address has extra letters. Give it to the switch: `scripts/try_it_now.py on https://YOUR-NAME.onrender.com`. It is kept in one place, `web/try.json`.

The file `render.yaml` holds the same settings. You need it only if you choose **New**, then **Blueprint**, instead of filling in the form.

## Check it

1. Open the address with `/health` at the end. It says `{"ok":true}`.
2. Open the address itself, without `/health`. It shows the same page as the website. Try the first example and press "Make my timetable". It should say "Sarvam 105B did this".
3. Press "I missed this" on a task. It should move, with a reason.
4. Switch it on ([GO_LIVE.md](GO_LIVE.md#4-the-switch)). When the website is online with it, press **Try it now** on its home page, on your phone too.

## Good to know

- **It sleeps.** After 15 minutes without a visitor the free plan stops the service. The next visitor waits about a minute. The home page wakes it, and the Try page says that it is waking up. Open the website yourself shortly before you show it to a judge.
- **It has limits.** Each visitor gets 10 Sarvam answers a day, and all visitors together get 200. After that ADA's own rules answer, and the page says so. Change `ADA_ASKS_PER_DAY` to change the 200. The counts are only in memory, so they start again when the service restarts.
- **Render's free plan** has 750 hours a month, enough for one service that never sleeps.
- **What it stores:** nothing that visitors type. The plan stays in their browser tab. The service counts requests for each internet address in memory until midnight. It writes no visitor log of its own. Render may keep its own technical logs.
- **To switch Sarvam off:** delete `SARVAM_API_KEY` under **Environment**. The page goes on with ADA's rules.
- **To take it offline:** open the service, then **Settings**, and suspend or delete it.

These steps follow Render's documentation as read on 27 December 2026. The service was tested on Windows and on Linux, but not on Render itself.
