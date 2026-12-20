import webbrowser
from urllib.parse import urlencode
import config as c


def browse(site, query):
    if c.settings()["allow_web"] is not True:
        raise PermissionError("Web disabled")
    if site == "google":
        url = "https://www.google.com/search?" + urlencode({"q":query})
    elif site == "youtube":
        url = "https://www.youtube.com/results?" + urlencode({"search_query":query})
    elif site == "play":
        return play(query)
    else:
        raise ValueError("Unknown search site")
    if not webbrowser.open(url, new=2):
        raise RuntimeError("Browser unavailable")
    return "Opened " + site + " search"


# Keep Playwright on the single reasoning thread. Never attach to the user's profile.
_session = None
def play(query):
    global _session
    from playwright.sync_api import sync_playwright, Error
    if not _session or not _session[1].is_connected():
        if _session:
            _session[0].stop()
            _session = None
        pw = sync_playwright().start()
        try:
            browser = pw.chromium.launch(channel="msedge", headless=False)
        except Error:
            pw.stop()
            return browse("youtube",query) + ". Edge automation unavailable."
        _session = pw, browser
    page = _session[1].new_page()
    try:
        page.goto("https://www.youtube.com/results?" + urlencode({"search_query":query}),
                  wait_until="domcontentloaded",timeout=15000)
        page.locator("ytd-video-renderer a#video-title[href^='/watch']").first.click(timeout=9000)
        page.wait_for_url("https://www.youtube.com/watch**",timeout=10000)
        page.wait_for_function("() => {const v=document.querySelector('video');return v && !v.paused}",timeout=6000)
        return "Playback detected on YouTube"
    except Error:
        raise ValueError("Check the Edge tab for consent, playback or results. I could not verify playback.")
