# Good morning, Yash

**This page is from 27 December and is history now.** The newest report is [FINAL_REPORT.md](FINAL_REPORT.md).

All 11 jobs are done and pushed. Job 1 is on `main`, Jobs 2 to 10 are on `next`. Nothing is published, and the installed or running ADA wasn't replaced. The ADA next to your clock still runs **older code** until you restart it.

## 1. Test these 5 things first

Before you begin: right-click ADA's icon next to the clock → **Quit**. Then double-click `demo.bat` in `D:\ADA` (now on `next`). In demo mode a lock lasts 2 minutes.

1. **Test Reels by hand.** I had no Instagram login, so this has never met the real site. Open instagram.com/reels in Chrome and scroll 4 times. After 3 scrolls, the next Reel should pause and be covered. Then check that posts, stories and messages still work.
2. **Shorts with your touchpad.** Shorts and Reels share one count, so wait until that lock is over. Then scroll 4 Shorts. ADA should slide back to the last allowed one, and nothing may close. Then watch a normal video.
3. **Talk to ADA with your microphone.** Press the button at the top left, say "Gym is done, what's next?" and press Send. Then "Move DSA to tomorrow", and Undo.
4. **Your real class timetable.** Timetable → "Add my classes from a photo or PDF". Compare every time before you save. It costs about ₹1 per page.
5. **Her voice.** Open **Voices** and listen to a few. If you like, press "Record a voice" and record your own. Sarvam charges for that, so look at the price first.

## 2. The jobs

| Job | State | How it was checked |
|---|---|---|
| 1. Repairs, on `main` | Done | Tests, 13 live calls, a pretend Instagram |
| 2. Website | Done, **not online**. You do that with [docs/deploy.md](deploy.md) | Tests, a run on Linux, 10 live calls |
| 3. Ten languages | Done | 53 live calls with a computer voice, pictures of every card |
| 4. The Guard | Done | Tests with a pretend clock, the whole app on a hidden desktop |
| 5. Real product | Done | Damaged data, crashes, install, update and uninstall. Over an hour: 0.22% CPU, 86 MB |
| 6. Robot reactions | Done | Every reaction, with pretend signals |
| 7. Talk to ADA | Done | 19 live calls, one of them a whole spoken turn with a computer voice |
| 8. Timetable photo | Done | One live test: 16 of 16 classes found, 1 wrong end time |
| 9. Her voice | Done | **Cloning only with a pretend Sarvam**, as you asked |
| 10. Plans for sync and Android | Done, no code | The SQL ran in a local Postgres |
| 11. Check everything | Done | The full demo (typed, not spoken), 3 rounds of trying to break it, 4 flaws fixed |

**All tests pass:** 1,378 on `main` and 1,996 on `next`. All 100 live Sarvam calls are used. Both installers are in `dist`, named `…-main-27-dec.exe` and `…-next-27-dec.exe`.

**Git history:** no key and nothing personal in it. Your name and email address are in every commit, as Git does it, so anyone can see them.

## 3. Could not be tested

The real Instagram, your microphone and voice, a real cloned voice, how the voices sound, real calls and screen sharing, full-screen games, a real screen reader, native speakers, the website online, and Android.

## 4. Choices you may want to change

- Reels are covered, not slid back like Shorts.
- ADA stops using Sarvam after 200 calls a day. You can change it in Settings.
- Dropping a task by voice always asks first.
- If someone speaks of hurting themselves, ADA names the helpline Tele-MANAS (14416).
- No licence is chosen yet. The options are in [DECISIONS.md](DECISIONS.md), with all other choices.

## 5. Known problems

- **My mistake:** one of my tests changed your real "start with Windows" entry. I put it back exactly, and checked again at the end. It starts whatever branch is open in `D:\ADA`, so now `next`.
- After three very quick swipes, ADA covered the video instead of sliding back in 1 of 11 runs. The feed stayed locked.
- "DSA" was misheard in Hindi and Odia.
- Uninstalling doesn't delete a recorded voice at Sarvam. Delete it on the Voices page first.
- Drive C: has less than 1 GB free. Make room before you record the demo video.
- On GitHub, turn on Settings → Security → "Private vulnerability reporting". `SECURITY.md` depends on it.

The rest is in [FLAWS.md](../FLAWS.md).

## 6. Is `next` ready to merge?

**No, not until tests 1 to 3 above work for you.** I know of nothing that blocks it, and it merges without conflicts, but nobody has used it with a real microphone, touchpad or Instagram. After that:

```
git switch main
git merge next
git push
```

## 7. Back to `backup-27-dec`

First choose **English** or **Hinglish** in Settings. The old version doesn't know the new languages and stops with an error. Your tasks stay. Quit ADA, then:

- **Only to use the old version:** `git switch backup-27-dec`, then `start.bat`. Back again: `git switch next`.
- **To make `main` the old version,** without deleting history:

```
git switch main
git restore --source origin/backup-27-dec --staged --worktree .
git commit -m "Go back to backup-27-dec"
git push
```
