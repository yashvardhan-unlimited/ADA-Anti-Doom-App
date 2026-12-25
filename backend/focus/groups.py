"""Which group an app or website belongs to. My own choices always win over these lists."""
import re

GROUPS = ("study", "practice", "break", "distraction")

BUILT_IN = {
    "study": """github.com leetcode.com geeksforgeeks.org stackoverflow.com stackexchange.com wikipedia.org arxiv.org
        coursera.org edx.org udemy.com nptel.ac.in khanacademy.org takeuforward.org codeforces.com codechef.com
        hackerrank.com w3schools.com cppreference.com cplusplus.com developer.mozilla.org python.org pytorch.org
        huggingface.co sarvam.ai kaggle.com edu ac.in""",
    "practice": """code.exe cursor.exe devenv.exe pycharm64.exe idea64.exe clion64.exe sublime_text.exe
        windowsterminal.exe cmd.exe powershell.exe pwsh.exe jupyterlab.exe notepad.exe notepad++.exe winword.exe
        excel.exe powerpnt.exe onenote.exe obsidian.exe notion.exe acrobat.exe acrord32.exe sumatrapdf.exe
        colab.research.google.com docs.google.com notion.so localhost""",
    "break": """spotify.exe whatsapp.exe whatsapp.root.exe telegram.exe discord.exe open.spotify.com
        web.whatsapp.com web.telegram.org discord.com music.youtube.com youtube.com""",
    "distraction": """instagram.com facebook.com x.com twitter.com reddit.com snapchat.com netflix.com hotstar.com
        primevideo.com twitch.tv steam.exe steamwebhelper.exe epicgameslauncher.exe robloxplayerbeta.exe
        minecraft.exe javaw.exe valorant-win64-shipping.exe cs2.exe gta5.exe""",
    "neutral": """explorer.exe searchhost.exe startmenuexperiencehost.exe shellexperiencehost.exe lockapp.exe
        systemsettings.exe taskmgr.exe applicationframehost.exe chrome.exe msedge.exe brave.exe ada.exe ada
        google.com bing.com""",
}
KNOWN = {name: group for group, names in BUILT_IN.items() for name in names.split()} | {
    "local file": "practice",   # a PDF or notes opened in the browser
    "": "neutral",              # an empty tab or the desktop
}
# google.com means the search page only, so docs.google.com and others must not fall back to it.
EXACT_ONLY = {"google.com"}


def group_of(key, mine):
    """The group of an app ("code.exe") or website ("en.wikipedia.org"), or None if it isn't known."""
    if key in mine:
        return mine[key]
    if key in KNOWN:
        return KNOWN[key]
    if key.endswith(".exe"):
        return None
    parts = key.split(".")
    for i in range(1, len(parts)):  # en.wikipedia.org, then wikipedia.org, then org
        parent = ".".join(parts[i:])
        if parent in KNOWN and parent not in EXACT_ONLY:
            return KNOWN[parent]
    return None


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
