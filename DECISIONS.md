# Decisions

Choices I made while building without you. Each one is easy to change.

## Timetable
- **Free hours start as 9:00 AM to 11:30 PM every day.** One stretch per day keeps Settings simple, and a demo works at any time of day.
- **A moment never blocks time.** "Wake up 7:00" has no length, so a session may run across it.
- **Moments are never the "current task".** "Wake up is waiting" makes no sense on the lock card.
- **A moment's card says "Done", not "Start".** There is nothing to start. If it isn't ticked within 30 minutes, it's missed.
- **Deadline blocks get their times from ADA only.** You can reorder them or change the due time and the work, but not type a start time.
- **A new task goes into the first free gap, and the others stay where they are.** They move only if there is no room.
- **Making a task longer keeps its start.** The ones after it make room.
- **A repeating task gets copies for the next 7 days.** Editing or dropping one copy changes only that one. Its details have "Drop every coming one".
- **A missed repeating task isn't moved to another day,** because the next day has its own copy.
- **Undo goes back one change at a time, for your edits too.** Otherwise undoing an old change would lose what you added later.

## Rearranging
- **After Undo, a task that already ended shows "Check this".** Otherwise ADA would move it again at once.
- **"Still working" doesn't count as one of the 3 automatic moves,** because you chose it.
- **High may move to tomorrow if today is full.** The rules only say never drop or shorten it.
- **The question card stays for 1 minute.** You can still answer on the dashboard for the full 5 minutes.

## Voice
- **ADA is silent while any app uses the microphone.** Windows keeps a list of this, so calls in Meet, Zoom or Teams are covered.
- **A line that waited more than 15 seconds is skipped.** It would be about something old.
- **The recording stops at 28 seconds,** because Sarvam takes clips of up to 30.

## Sarvam 105B
- **Thinking is turned off (`reasoning_effort="none"`).** With thinking on, it sometimes used its whole answer to think and returned nothing. Without it, answers were right and took about 2 seconds.
- **Quick add asks for plain JSON, not Sarvam's JSON schema mode.** That mode sometimes wrote endless blank lines.
- **ADA works out which start times fit, and 105B chooses among them.** When it had to work out free time itself, it chose slots that were too short.
- **105B may change another task only if the missed one needs its time.** Anything else it suggests is ignored.
- **"Kal tak" without a time means 11:59 PM tomorrow,** and "Medium" is used if you didn't say a priority. You see both before you press Add.
- **If Sarvam fails, quick add opens the form with your words as the title,** so nothing you typed is lost.
