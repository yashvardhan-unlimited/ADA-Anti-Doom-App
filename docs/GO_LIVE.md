# Go live

Do these steps in this order. It takes about an hour, and each step leaves everything working. You can stop after any of them.

The merge comes before Render. "Try it now" is switched off, so the merge is safe, and Render then only ever needs the branch `main`.

**The rule for the key:** you type a Sarvam key in two places only: the page **Environment** at Render, and ADA's own **Settings**. Never into a file, a command, a chat or Vercel.

## 1. Test by hand

Do the hand test in [FINAL_REPORT.md](FINAL_REPORT.md#2-my-hand-test). Go on only if the lock and the missed task work.

## 2. Merge (done on 28 December)

1. Look at https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App/actions. **You should see** a green tick at the newest line of `release-1.2`. If it is red, stop here.
2. Quit ADA (right-click her icon → **Quit**), because `D:\ADA` is the code that she runs from.
3. In a terminal:
   ```
   cd D:\ADA
   git switch main
   git pull
   git merge origin/release-1.2
   git push
   ```
   **You should see** "Fast-forward" and a list of files, and no word "conflict".
4. Wait 2 minutes and open https://anti-doom-app.vercel.app/. **You should see** the big button **Download for Windows** and no "Try it now". The old page is still there? Press Ctrl+F5.
5. Double-click `start.bat`. **You should see** your own tasks as before, and version 1.2.0 under **Settings → About ADA**.
6. Already done on 28 December, with PASS three times, so you may tick Token Factory in the form. To test the backup model again (3 live calls):
   ```
   .venv\Scripts\python scripts\check_backup.py
   ```
   **You should see** PASS three times. With any FAIL, don't tick it.

## 3. The server at Render

[deploy.md](deploy.md) explains each field. In short:

1. Make a **second** Sarvam key at https://indus.sarvam.ai/key-management, only for the website.
2. At https://render.com sign in with GitHub, then **New → Web Service**, and pick `ADA-Anti-Doom-App`. Name `ada-try`, branch `main`, region Singapore, plan **Free**, and the build and start commands from [deploy.md](deploy.md#put-it-online).
3. Under **Advanced** or **Environment**, add `SARVAM_API_KEY` and **paste the second key there**. Add `ADA_ASKS_PER_DAY` = `200` and `PYTHON_VERSION` = `3.14.10`. The health check path is `/health`.
4. Press **Deploy web service**. **You should see** "Live" after a few minutes, and an address at the top.
5. Open that address with `/health` at the end. **You should see** `{"ok":true}`.
6. Open the address without `/health` and press the first example. **You should see** a timetable and "Sarvam 105B did this". If it says that ADA's own rules did it, the key is wrong or has no credits.

Render asks for a card, or it doesn't work after 30 minutes? Skip to step 5. The website is fine without this part.

## 4. The switch

1. In a terminal:
   ```
   cd D:\ADA
   .venv\Scripts\python scripts\try_it_now.py on
   ```
   If your address isn't `https://ada-try.onrender.com`, write yours at the end of the line. It is the only place where you give it.
   **You should see** "Try it now is on". The script asks the server first. If there is no answer, it changes nothing.
2. Put it on GitHub:
   ```
   git add web/try.json README.md
   git commit -m "feat: Try it now is on"
   git push
   ```
3. Wait 2 minutes and open https://anti-doom-app.vercel.app/, on your phone too. **You should see** the big button **Try it now** with two examples. Press one: a timetable comes, and "I missed this" moves a task.

**To switch it off again:** the same with `off` instead of `on`.

## 5. The release

1. Check the file. In a terminal:
   ```
   certutil -hashfile D:\ADA\build\ADA-Setup.exe SHA256
   ```
   **You should see** the same number as in [release-notes.md](release-notes.md).
2. Open https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App/releases/new. Type the tag `v1.2.0`, choose **Create new tag**, target `main`, title `ADA 1.2.0`.
3. Paste all of [release-notes.md](release-notes.md) into the text box.
4. Drag `D:\ADA\build\ADA-Setup.exe` into the box for files. The name must stay **ADA-Setup.exe**.
5. Leave "Set as the latest release" ticked and press **Publish release**.
6. Open https://anti-doom-app.vercel.app/download.html. **You should see** "Version 1.2.0", a download button and the same number.
7. Your empty release `v1.1.0` can go: open it and press **Delete**. This is optional.

## 6. The video and the form

1. Upload `D:\ADA\build\ADA-demo.mp4` to YouTube as **Unlisted**. The title and description are in [submission.md](submission.md).
2. In `README.md`, replace "not recorded yet" with the link. Commit and push it like in step 4.
3. Fill in the form with [submission.md](submission.md). **The hackathon ends at 12 AM on 30 December,** so submit on the evening of the 29th at the latest.

## While the judges look

- Open the website yourself once a day. The free server sleeps after 15 minutes, and the page says so while it wakes. Supabase pauses a free project after about a week without visitors.
- After the hackathon, delete the second Sarvam key.
