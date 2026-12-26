# ADA on Android: the plan

**Nothing of this is built yet.** It is the plan for a small Android app in Kotlin with the same account as the Windows app. How the data is shared is in [sync-plan.md](sync-plan.md).

## The one hard question first

On a phone, most Shorts and Reels are watched in the YouTube and Instagram **apps**. Android lets no normal app look inside another one. There are two ways:

| | Usage access | Accessibility service |
|---|---|---|
| ADA can see | which app is open, and for how long | that this screen is Shorts or Reels, and each swipe |
| So she can do | a limit in **minutes** for all of YouTube or Instagram | the real rule: 3 **scrolls**, then only the feed is locked |
| How hard to allow | one switch in Android's settings | one switch, with a strong warning from Android |
| Danger | low | it could read everything on the screen, so people must trust ADA |
| Google Play | needs a good reason | needs a form, a clear notice in the app, and Google can say no |

**The plan:** build usage access first, because it is simple and works for everybody. Add the accessibility service as an extra that is off at first, called "Lock only Shorts and Reels".

Know this before starting:
- Google keeps the "accessibility tool" label for apps that help people with disabilities. ADA isn't one and must not claim it.
- Such an app may not act by itself in other apps. So on the phone ADA only **covers** the video. She doesn't swipe back, as she does on Windows, and never closes an app.
- With Android 17's Advanced Protection on, only real accessibility tools may use that service. ADA then falls back to minutes and says so.
- YouTube and Instagram can rename the parts of their screens at any time. If ADA doesn't recognise the feed any more, she falls back to minutes too. She never locks by guessing.

## What it does

**The same as on Windows**
- Sign in with Google, sync off until I turn it on, everything works offline.
- 3 scrolls in an hour (or 1, 5, 10, 15, 20), then the feed is locked for the time I chose. With sync on, scrolls on both devices count together, and a lock counts on both.
- The timetable, tasks, goals, current task, "I missed this", Undo.
- "Work on something else" and an emergency way out of a lock. The phone itself, calls and messages are never blocked.

**Not in the first version:** the robot, Talk to ADA, the timetable photo, a widget, a tablet layout.

**Private, as on Windows:** the accessibility service listens only to `com.google.android.youtube` and `com.instagram.android`. It counts swipes, and never saves or sends text, titles, names or pictures. The Sarvam key isn't needed in version 1.

## Permissions

ADA asks for each one only when it is needed, with one sentence why, and works without it as well as she can.

| Permission | What for | Without it |
|---|---|---|
| `INTERNET` | sign-in and sync | works alone |
| `POST_NOTIFICATIONS` | "Micrograd starts now" | reminders only inside ADA |
| `PACKAGE_USAGE_STATS` (usage access) | which app is open, for limits in minutes and totals | no limits, only the timetable |
| `SYSTEM_ALERT_WINDOW` (show over other apps) | the cover when minutes are used up | a notification instead |
| `FOREGROUND_SERVICE` and `FOREGROUND_SERVICE_SPECIAL_USE` | watching the time while YouTube or Instagram is open | limits come late |
| `SCHEDULE_EXACT_ALARM` | reminders on the minute | a few minutes late |
| `RECEIVE_BOOT_COMPLETED` | reminders after a restart | after opening ADA |
| Accessibility service (off at first) | counting swipes, covering only the feed | limits in minutes |

Not needed, so never asked for: contacts, location, camera, microphone, files, messages, the list of all apps, device administrator.

## The screens, in the order to build them

1. **Today:** the timetable of the day, the current task, tick off, "I missed this", Undo.
2. **Add a task:** name, type, day, time, length, priority.
3. **First start:** what ADA sees and doesn't see, then "Use without account" and "Sign in with Google", both the same size.
4. **Limits:** Shorts and Reels, number of scrolls or minutes, length of the lock, and what is missing if a permission is off.
5. **The cover:** "Feed locked until 6:40 PM. Micrograd is waiting." with **Open my task** and **Go to the home screen**.
6. **Goals.**
7. **Settings:** sync on or off with the two lists, look, "Delete the data on this phone", "Delete my online data", "Delete my account", sign out.

## How to build it

- **Kotlin with Jetpack Compose** for the screens, **Room** for the data on the phone, **WorkManager** for sync, and [supabase-kt](https://github.com/supabase-community/supabase-kt) for the account. Sign-in goes through Android's Credential Manager. The tokens are kept encrypted with Android's Keystore.
- **From Android 10 on.** That is a guess that should cover most phones. Check the numbers in Android Studio when you start.
- **The rules are written again in Kotlin,** not shared: scroll rules (`backend/rules.py`), the day's hours and rearranging (`backend/planner/`). To keep both the same, save about 50 examples from the Python tests as one JSON file (this day, this missed task, this result), and run both against it.
- **Rearranging without Sarvam at first.** ADA's own rules already work without it.

| Step | Ready when |
|---|---|
| 1. Timetable without an account | a day can be planned offline, and all examples give the same result as in Python |
| 2. Reminders | one comes on time with the screen off, and after a restart |
| 3. Limits in minutes | YouTube is covered after the limit, calls still work, and stopping ADA removes the cover |
| 4. Account and sync, after steps 1 to 4 of the sync plan | a task from the laptop appears on the phone, and the other way round |
| 5. Counting scrolls | 3 swipes lock the feed, normal videos and chats stay free |
| 6. A week on a real phone | battery use is under 3% a day, no false lock |

## How people get it

- **For testing:** Android Studio puts it on Yash's phone with a USB cable. That needs no account and no money.
- **As a file (APK):** Android 13 and newer block usage access or accessibility for such apps at first. The person has to open ADA's app info and choose "Allow restricted settings". Google also wants developers to register: since 30 September 2026 in four countries, and everywhere during 2027. For students there is a free kind for up to 20 devices without an ID.
- **Google Play:** a paid developer account, a privacy page, the form for sensitive permissions, and a video that shows why ADA needs them. Start without the accessibility part, because that is the one that Google may refuse.

## Not known until it is tried on a phone

- If Shorts and Reels can be recognised reliably in today's apps, and how often that breaks.
- If phones from Xiaomi, Oppo, Vivo and Samsung stop ADA in the background to save battery.
- If Google Play accepts it.

**Where this was checked,** on 27 December 2026: Google's pages on [the accessibility service](https://support.google.com/googleplay/android-developer/answer/10964491), [restricted settings](https://support.google.com/android/answer/12623953), [developer verification](https://developer.android.com/developer-verification/guides) and [foreground services](https://developer.android.com/develop/background-work/services/fgs/service-types), and [a report about Android 17's Advanced Protection](https://www.malwarebytes.com/blog/mobile/2026/03/google-cracks-down-on-android-apps-abusing-accessibility). The rest is from general knowledge, and nothing was tried on a phone.
