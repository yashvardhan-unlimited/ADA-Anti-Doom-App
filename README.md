# ADA: Anti Doom App

ADA is a voice agent that plans my day, knows whether I'm studying or drifting, and brings me back in my own language. Built for the Sarvam Year-End Hackathon.

**Status:** work in progress. Phase 1 is done: a Chrome extension that locks the YouTube Shorts feed after 3 scrolls.

## Load the extension

1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and choose the `extension` folder.
3. Refresh any YouTube tabs that were already open.

## How the lock works

- The first Short is free. Each move to a new Short is 1 scroll, and going back to one already seen is free.
- After 3 scrolls in 60 minutes, the feed locks for 60 minutes. The current Short still plays.
- While locked, a Short opened from search or a link still plays, but it can't be scrolled on from.
- Normal YouTube videos are not affected.

## Run the tests

```
node --test
```
