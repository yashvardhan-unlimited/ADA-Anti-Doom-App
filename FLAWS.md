# Flaws

Found by using every screen, trying to break ADA, and reviewing it as a student, a judge and a strict code reviewer. Ranked by harm.

## Fixed

| # | Flaw | Harm | Test |
|---|---|---|---|
| 1 | Without a key, ADA still sent its spoken lines and video titles to Sarvam, which refused them | Privacy | `test_without_a_key_nothing_is_sent` |
| 2 | In a browser set to Hindi, ADA didn't recognise an incognito window, so its titles were sent and saved | Privacy | `test_incognito_windows_are_recognised_in_every_language`, and real Chrome and Edge in Hindi and German |
| 3 | One error while drawing a window stopped all of ADA's windows for good, including the lock's cover | Lock | `test_one_error_in_a_window_does_not_stop_the_others_for_good` |
| 4 | A wrong key made ADA silent, and nothing said why | High | `test_the_dashboard_says_when_sarvam_refuses_my_key` |
| 5 | A Sarvam reply that trickles in had no time limit, so "Reading your plan..." could stay for minutes | High | `test_a_reply_that_never_ends_is_given_up` |
| 6 | A broken audio reply was kept as a voice file, so ADA stayed silent for that line for ever | High | `test_a_voice_reply_without_sound_is_an_error_and_is_not_kept` |
| 7 | After a power cut during a call, ADA thought the call was still on and never spoke again | High | `test_a_call_that_ended_with_a_power_cut_...` |
| 8 | Reordering could give my task's time to a deadline that doesn't fit anyway, or fail | High | `test_reordering_never_gives_my_time_...` |
| 9 | ADA said "moved" aloud, but the card came up to 30 seconds later | Demo | `test_a_change_comes_up_at_once_...` |
| 10 | If another program used port 8765, the dashboard didn't open and nothing said why | Medium | Checked with the real `ADA.exe` |
| 11 | Start with Windows broke when `ADA.exe` was moved to another folder | Medium | `test_starting_with_windows_follows_ada_when_it_moves` |
| 12 | In a short window, the dashboard opened scrolled down and hid the top | Medium | Checked in a browser |
| 13 | Another website could show the dashboard inside itself and trick me into clicking | Security | `test_no_other_page_can_show_the_dashboard_inside_itself` |
| 14 | A line that took more than 15 seconds to make was still spoken | Low | `test_a_line_that_took_too_long_...` |
| 15 | Old "Moved to" notes stayed on other rows of the same deadline | Low | `test_only_the_block_that_moved_last_says_so` |
| 16 | Dates such as year 2, sent while typing a year, gave an error | Low | `test_impossible_dates_are_refused` |
| 17 | An answer about a task that hasn't started could change it | Low | `test_an_answer_about_something_that_has_not_started_...` |
| 18 | The log file could grow without end | Low | None |
| 19 | An older ADA that still ran kept showing its own server under the new page: no style and dead buttons | High | `test_running.py`, and `start.bat` over two older versions |
| 20 | Opening ADA's window just after closing it could show nothing | Medium | `test_opens_even_while_the_last_window_is_still_closing` |
| 21 | A swipe on the touchpad got past the lock, and then ADA covered the whole page. Its buttons closed the browser window if Shorts was the only tab | High | `test_the_next_short_slides_back_and_nothing_is_covered`, and real YouTube in Chrome, Edge and Brave |
| 22 | There was no way to delete a task: "Drop" was hidden in the details, and the task stayed in a list | High | `test_a_deleted_task_is_gone_and_undo_brings_it_back`, `test_any_task_can_be_deleted` |
| 23 | "Start task" and "Back to my task" closed the browser tab | High | `test_never_closes.py` |
| 24 | Prism judged a video once and kept that answer for every task | High | `test_videos.py`, and live calls |
| 25 | The Undo message covered the buttons under it | Medium | Checked in a browser at four sizes |
| 26 | A copy of ADA started for testing pointed the real "Start with Windows" entry at itself | High | `c16a752`, on `main` too. Checked by installing and removing under a test name |
| 27 | "Not done" for a task that was never ticked made a second block with the same number, and from then on the timetable couldn't be saved. ADA's own buttons can't cause it | High | `test_not_done_only_counts_for_something_that_is_ticked` |
| 28 | In "Talk to ADA", a button with a very long task name made the window over 1,300 pixels wide | Medium | `test_a_long_name_is_cut_on_a_button`, and pictures in every language |
| 29 | Screen time gave an error for a day in the year 9999 | Low | In `tests/test_server.py` |
| 30 | Recording a voice failed without a useful reason: a noisy recording was refused, and nobody could hear or see what was wrong | High | `test_ada_shows_what_she_heard_and_i_can_send_it_again`, `test_advice_about_the_recording`, and the real Sarvam with a computer voice |
| 31 | Signing in again after the sign-in ran out threw away what I had done offline: a finished task was open again, and a note was gone | High | `test_signing_in_again_keeps_what_i_did_offline` and three more |
| 32 | ADA didn't notice calls on Windows build 26300, because Windows' list of apps that use the microphone was months old there. She asks the sound system too now | High | `test_a_call_is_noticed_when_windows_list_is_old`. On the real sound system it was tried with silence on the speakers, not in a real call |
| 33 | ADA didn't start if a setting had a value that she didn't know | High | `test_an_unknown_choice_becomes_the_normal_one_and_the_others_stay` |
| 34 | When a wrong clock was corrected, the feed could stay locked for days | High | `test_a_wrong_clock_that_is_corrected_doesnt_lock_for_days` |
| 35 | On a full disk an alarm didn't ring, a task that wasn't saved looked saved, and a reminder could come every second | High | Six tests in `test_robustness.py` |
| 36 | If the watcher hung, the lock's cover could stay for 20 seconds. It is 3 now | High | `test_the_locks_cover_goes_away_when_the_watcher_hangs` |
| 37 | "Delete my data" could leave the timetable behind if it was saved in the same moment | Privacy | `test_deleting_my_data_waits_for_the_timetable` |
| 38 | Importing a damaged file deleted my Undo | Medium | `test_a_damaged_import_keeps_my_undo` |
| 39 | An error about my settings could write my name into `ada.log` | Privacy | `test_my_name_never_reaches_the_log_with_an_error` |
| 40 | PRIVACY.md and the README said that there are no accounts | Privacy | `test_no_page_says_that_there_are_no_accounts` |
| 41 | After damage, ADA went back to a copy from up to a day ago. It is an hour now | High | `test_damage_costs_at_most_an_hour_and_not_a_day` |
| 42 | The lock's cover cut off the ends of its words in Tamil and Malayalam, and in Hindi at 150% | Medium | `test_the_cover_is_wide_enough_for_its_words` |
| 43 | Each closed connection of the page left 64 KB until Python looked for it, so ADA's memory could swing by 90 MB | Speed | `test_leftovers_are_tidied_up_every_minute` |
| 44 | At 7:55 PM, "phir gym 7 baje" was put at 7 PM today and shown as "now", and what came before "phir" came after it. Without Sarvam only. The website's examples asked for hours that were over | High | `tests/test_any_hour.py`: 8 AM, 1 PM, 7:55 PM and 11:30 PM, and the examples in every hour |
| 45 | ADA sent Gemma 4, the backup, a setting that only 105B is documented to know. It may have refused every request | High | `test_the_backup_gets_no_word_about_thinking`. The real Gemma 4 passed three live checks on 28 December |

## Still there

| Flaw | Harm | Why it stays |
|---|---|---|
| Gemma 4, the backup for 105B, has answered for real only three times, with 105B told to fail. If it doesn't answer, ADA's own rules take over up to 8 seconds later | Low | A real failure of 105B can't be made on purpose |
| Reels were only tested on a copy of Instagram's page addresses, never on the real site | High until tested | The real site needs a sign-in |
| Rarely (1 of 11 runs), ADA covers the video after three quick swipes instead of sliding back | Low | It is her safe way out. The feed stays locked |
| ADA may not notice that I share my screen without using the microphone, and she wasn't tried in a real call yet | Medium | Windows' list of apps that show the screen was months old on build 26300 |
| Document AI can read a wrong time. It had one wrong end in 16 classes | Medium | You check every class before it is saved |
| Short names such as DSA can be misheard, for example in Hindi and Odia | Medium | You check every plan, and ADA asks when she isn't sure |
| Uninstalling doesn't delete a recorded voice at Sarvam | Medium | An uninstaller that waits for the internet can hang. PRIVACY.md says what to do first |
| Going back to 1.1.0 or older with a setting it doesn't know, such as a newer language: that ADA doesn't start | Low | 1.2.0 can't change the older one. Choose English first |
| Shorts in a window **beside** the one I'm using can be scrolled with the wheel. ADA counts only the window in front | Medium | My rule is to block input only while Shorts is in front |
| In a browser that isn't in English, a covered incognito Short may keep its sound | Low | Windows hides its title behind words that depend on the language |
| Adding a deadline that can't fit pushes flexible tasks to later days | Medium | It follows the rule "deadlines at risk first". ADA shows a warning, and Undo works |
| Windows warns about an unknown publisher | Medium | A certificate costs money |
| When Sarvam is offline, a missed task moves 2 to 5 seconds later than usual, and up to 22 seconds later if the internet hangs | Low | ADA tries Sarvam first |
| Putting the laptop's clock forward ends a lock. If the clock was weeks ahead and is corrected, tasks that ADA moved meanwhile stay on the later days | Low | ADA has no other clock when offline. Undo takes the last move back |
| An alarm doesn't ring while the laptop sleeps or ADA is closed | Medium | Waking a laptop needs a scheduled task in Windows. The alarms page says so |
| A task dropped in one window can still be renamed in a second one | Low | Nothing is lost |
| If a friend signs in with their own account on my laptop, my tasks go into it too | Medium | The Account page says so. Use another Windows account for another person |
