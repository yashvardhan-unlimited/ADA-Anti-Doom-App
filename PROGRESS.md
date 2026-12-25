# Progress

For the next session: what is done, what is next, and what is known to be wrong.

| Part | State |
|---|---|
| 0. Fixes | Done, pushed |
| 1. Timetable | Done, tested in a headless browser and on a hidden desktop |
| 2. Rearranging | Done, tested the same way |
| 3. Sarvam 105B | Done. Tested with mocks and live calls |
| 4. Voice | Done. A spoken plan went through Chrome, Saaras and 105B once, live |
| 5. Polish and download | Next |
| Test rounds | To do |

**Live Sarvam calls used:** 37 of 40. Use mocks from here on.

## Known problems
- None written down yet.

## How to test
- `.venv\Scripts\python -m pytest` and `node --test`
- Set `ADA_DATA_DIR` to an empty folder to try ADA without touching your real data.
