# Security

## Report a problem

Please don't describe a security problem in a public issue.

1. Open the [Security tab](https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App/security) and press **Report a vulnerability**. Only the maintainer sees it.
2. If that button isn't there, open an [issue](https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App/issues/new) that says only that you found a security problem. You will be asked for the details in private.

Tell us which version you use (Settings → About ADA), what somebody could do, and the steps to see it. Never send a Sarvam key, your own or anyone else's.

ADA is a student project by one person, so an answer can take some days. Only the newest release gets fixes.

## What ADA does to stay safe

- The dashboard listens only on `127.0.0.1`. Every request needs a header that other websites can't send, and the page can't be shown inside another page.
- The Sarvam key is in Windows Credential Manager. The dashboard never shows it, and it is never written to the log.
- Updates come only from this repository, over HTTPS. ADA compares the SHA-256 with the one that GitHub gives before it opens an installer, and never installs by itself.
- ADA needs no administrator rights, and starts with Windows only if you say so.

**Good to know:** the installer isn't signed. Compare its SHA-256 with the one in the release notes if you want to be sure. Another program that already runs under your Windows account could read ADA's data, as it could read your other files.
