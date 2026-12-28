# Final report

Kept up to date after each job of 28 December 2026. Branch: `release-1.2`. Nothing was merged, published or changed at Render, Vercel or Supabase.

## 1. State

| Job | State |
|---|---|
| 1. Plans at any hour | Done. The plans are below |
| 2. Token Factory for real | **Partly done. No live call was made:** a safety check of Claude Code stopped my script from using your saved key, and I didn't work around it. I found and fixed one likely fault (below), and made a check that you can run |
| 3. The same demo every time | Not started |
| 4. Website and server | Not started |
| 5. Version 1.2.0 | Not started |
| 6. Final check | Not started |
| 7. Submission | Not started |

**The plans of Job 1.** ADA's own rules and a pretend 105B gave the same times in every row.

"Aaj DSA padhna hai 2 ghante, phir gym 7 baje. Kal 5 baje tak lab report submit karni hai":

| Typed at | DSA | Lab report | Gym | What ADA says |
|---|---|---|---|---|
| 8 AM | today 9 AM | today 11:10 AM | today 7 PM | |
| 1 PM | today 1 PM | today 3:10 PM | today 7 PM | |
| 7:55 PM | today 7:55 PM | today 10:05 PM | **tomorrow** 7 PM | "7 PM has passed today, so ADA suggests tomorrow at 7 PM" |
| 11:30 PM | tomorrow 9 AM | tomorrow 11:10 AM | tomorrow 7 PM | the same |

The website's two examples are about today until 4 PM, Indian time, and about tomorrow after that. They were planned at three moments of every hour, and nothing began in the past.

The Windows app had the same problem when you typed a line in the table. It is fixed there too.

**What Job 2 found.** ADA sent Gemma 4 the setting `reasoning_effort="none"`. Sarvam's SDK lists only low, high and max for Gemma. The backup may never have worked, and the pretend tests couldn't show it. It isn't sent any more. To test it for real, run this in `D:\ADA\build\accounts` (3 live calls, about 15 seconds):

`D:\ADA\.venv\Scripts\python scripts\check_backup.py`

Three times PASS: you may tick Token Factory in the form, and change "Tested with a pretend Sarvam only" in the README. Any FAIL: don't tick it.

## 5. Choices made for you

- "Gym 7 baje, phir DSA": if 7 PM has passed, both go to tomorrow, because "phir" keeps the order.
- "Class 10 to 12", typed at 11, stays today: it is really going on now.
- The backup stays on. It is only asked when 105B has failed, and costs at most 8 seconds if it fails too.
- A usual time that ADA only guesses, such as gym at 6 PM, is dropped once it has begun. ADA then finds a free time today.

## 6. Not tested

- Gemma 4 from Token Factory: planning, a missed task and Talk to ADA. Only with a pretend Sarvam
- The new rule about passed times with the real Sarvam 105B
