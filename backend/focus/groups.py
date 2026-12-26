"""What an app or website is: its type, such as Games, and its group, which tells studying from drifting.
My own choices always win over these lists."""
import re

BUILT_IN = {
    "study": """github.com leetcode.com geeksforgeeks.org stackoverflow.com stackexchange.com wikipedia.org arxiv.org
        coursera.org edx.org udemy.com nptel.ac.in khanacademy.org takeuforward.org codeforces.com codechef.com
        hackerrank.com w3schools.com cppreference.com cplusplus.com developer.mozilla.org python.org pytorch.org
        huggingface.co sarvam.ai kaggle.com edu ac.in""",
    "work": """code.exe cursor.exe devenv.exe pycharm64.exe idea64.exe clion64.exe sublime_text.exe
        windowsterminal.exe cmd.exe powershell.exe pwsh.exe jupyterlab.exe notepad.exe notepad++.exe winword.exe
        excel.exe powerpnt.exe onenote.exe obsidian.exe notion.exe acrobat.exe acrord32.exe sumatrapdf.exe
        colab.research.google.com docs.google.com notion.so localhost zoom.exe ms-teams.exe teams.exe outlook.exe olk.exe
        slack.exe meet.google.com zoom.us teams.microsoft.com mail.google.com outlook.live.com""",
    "social": """instagram.com facebook.com x.com twitter.com reddit.com snapchat.com linkedin.com threads.net threads.com
        pinterest.com quora.com tumblr.com""",
    "chat": "whatsapp.exe whatsapp.root.exe telegram.exe discord.exe web.whatsapp.com web.telegram.org discord.com signal.exe",
    "music": "spotify.exe open.spotify.com music.youtube.com gaana.com jiosaavn.com soundcloud.com",
    "games": """steam.exe steamwebhelper.exe epicgameslauncher.exe robloxplayerbeta.exe minecraft.exe javaw.exe
        valorant-win64-shipping.exe cs2.exe gta5.exe fortniteclient-win64-shipping.exe leagueclientux.exe
        riotclientux.exe chess.com lichess.org poki.com crazygames.com""",
    "movies": """youtube.com netflix.com hotstar.com primevideo.com twitch.tv sonyliv.com zee5.com crunchyroll.com
        vlc.exe mpc-hc64.exe microsoft.media.player.exe video.ui.exe""",
    "neutral": """explorer.exe searchhost.exe startmenuexperiencehost.exe shellexperiencehost.exe lockapp.exe
        systemsettings.exe taskmgr.exe applicationframehost.exe chrome.exe msedge.exe brave.exe ada.exe ada
        google.com bing.com safeexambrowser.exe safeexambrowser.client.exe lockdownbrowser.exe lockdownbrowseroem.exe""",
}
KNOWN = {name: kind for kind, names in BUILT_IN.items() for name in names.split()} | {
    "league of legends.exe": "games",
    "local file": "work",       # a PDF or notes opened in the browser
    "": "neutral",              # an empty tab or the desktop
}
TYPES = ("study", "work", "social", "chat", "music", "games", "movies", "other")
GROUPS = {"study": "study", "work": "practice", "social": "distraction", "chat": "break", "music": "break",
          "games": "distraction", "movies": "distraction", "other": None, "neutral": "neutral"}  # what each type means while I study
READERS = ("acrobat.exe", "acrord32.exe", "sumatrapdf.exe", "foxitpdfreader.exe", "foxitreader.exe", "pdfxedit.exe", "okular.exe", "kindle.exe", "ebook-viewer.exe")
OWN_GROUP = {"youtube.com": "break"}  # ADA looks at each of its videos
# google.com means the search page only, so docs.google.com and others must not fall back to it.
EXACT_ONLY = {"google.com"}


def _known(key):
    """(the name in the lists, its type), or (key, None)"""
    if key in KNOWN:
        return key, KNOWN[key]
    parts = [] if key.endswith(".exe") else key.split(".")
    for i in range(1, len(parts)):  # en.wikipedia.org, then wikipedia.org, then org
        parent = ".".join(parts[i:])
        if parent in KNOWN and parent not in EXACT_ONLY:
            return parent, KNOWN[parent]
    return key, None


def is_neutral(key):
    """Windows itself, ADA, or a browser without a page."""
    return _known(key)[1] == "neutral"


def group_of(key, mine):
    """study, practice, break, distraction or neutral, for an app ("code.exe") or website ("en.wikipedia.org"). None: not known."""
    if key in mine:
        return mine[key]
    name, kind = _known(key)
    return OWN_GROUP.get(name) or GROUPS.get(kind)


def type_of(key, types, groups):
    """One of TYPES, "neutral", or None if it isn't known. types, groups: my own choices."""
    if key in types:
        return types[key]
    chosen = {"study": "study", "practice": "work"}.get(groups.get(key))  # chosen before there were types
    return chosen or _known(key)[1] or ("other" if key in groups else None)


def site_of(url):
    """Only the website's name, never the page. '' for browser pages and anything that isn't an address."""
    if re.match(r"file:|[a-z]:[\\/]", url, re.I):
        return "local file"
    match = re.match(r"(?:https?://)?(?:www\.)?([\w-]+(?:\.[\w-]+)*)(?::(\d+))?(?:[/?#]|$)", url)
    if not match:
        return ""
    host, port = match[1].lower(), match[2]
    if host in ("localhost", "127.0.0.1"):
        return "ada" if port == "8765" else "localhost"
    return host if "." in host else ""
