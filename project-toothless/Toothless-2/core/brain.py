from core import agent
from controllers import windows, browser
import config as c
from core import tools, macros


import re
import webbrowser
from urllib.parse import urlencode


def direct_browser(command):
    """Only route the verified speaker's own words to fixed HTTPS destinations."""
    text = re.sub(r"^(?:please[, ]+|can you |could you )", "", command.strip(), flags=re.I)
    text = text.strip(" .?!")
    sites = {"browser": "https://www.google.com/", "google": "https://www.google.com/",
             "youtube": "https://www.youtube.com/", "github": "https://github.com/"}
    site = re.fullmatch(r"open (?:the |my )?(browser|google|youtube|github)", text, re.I)
    search = re.fullmatch(
        r"(?:open (?:the |my )?(?:browser|google) and )?"
        r"(?:search(?: (?:on )?(?:google|the web|the internet|the browser))?|google|look up)"
        r"(?: for)?[ ,:]+(.+)", text, re.I)
    youtube = re.fullmatch(r"search (?:on )?you\s*tube(?: for)?[ ,:]+(.+)", text, re.I)
    question = re.match(r"^(?:what(?: is| are|'s|’s)|who is|how (?:do|does|to|can)|why is) ", text, re.I)
    if not (site or search or youtube or question):
        return None
    if c.settings().get("allow_web") is not True:
        return "Web access is off. Enable allow_web in settings."
    if site:
        url = sites[site[1].lower()]
    else:
        query = youtube[1] if youtube else search[1] if search else text
        if not 0 < len(query.strip()) <= 300:
            return "Please give me a short search phrase."
        if youtube:
            url = "https://www.youtube.com/results?" + urlencode({"search_query": query})
        else:
            url = "https://www.google.com/search?" + urlencode({"q": query})
    try:
        if webbrowser.open(url, new=2):
            return "Opened " + (site[1] if site else "YouTube search" if youtube else "Google search")
    except (OSError, webbrowser.Error):
        pass
    return "Could not open your default browser."


class Brain:
    def __init__(self):
        from ollama import Client
        self.client = Client(host="http://127.0.0.1:11434", timeout=90, trust_env=False)

        self.history = []

    def respond(self, command, state):
        agent.guard()
        text = command.strip(" .?!")
        key = macros.normalize(text)
        if key in {"breathe fire","breath fire","bring fire","bringing fire","fire","fire vidu",
                   "please breathe fire","breathe fire please","can you breathe fire",
                   "neruppu vidu","நெருப்பு விடு","தீ விடு","ஃபயர் விடு"}:
            state("FIRING")
            return "Breathing fire!"
        steps = macros.match(command)
        if steps is not None:
            reply = macros.play(steps)
            if reply and "No matching files" not in reply:
                state("FIRING")
            return reply
        saved = c.read("routines.json",{}).get(key)
        if saved:
            return agent.run({"steps":saved,"save_as":"","reply":""},self.client,state)
        compound = re.search(r"\b(?:and|then|after that|next|apram|aprom)\b|[,;]",text,re.I)
        if not compound or re.match(r"^(?:search|google) ",text,re.I):
            reply = direct_browser(text)
            if reply is not None:
                if reply.startswith("Opened "):
                    state("FIRING")
                return reply
        play = re.fullmatch(r"play (.+?) on youtube", text, re.I)
        if play:
            reply = browser.browse("play",play[1])
            state("FIRING")
            return reply
        launch = re.fullmatch(r"(?:please )?(?:open|launch|start) (?:the )?([\w +.-]{1,64})",text,re.I)
        if launch and not compound:
            try:
                reply = windows.launch(launch[1])
            except ValueError as exc:
                if "App not found" not in str(exc):
                    return str(exc)
            else:
                state("FIRING")
                return reply
        if key in ("forget conversation","clear conversation"):
            self.history.clear()
            return "Conversation cleared"
        
        folder_match = re.fullmatch(
            r"(?:create|make) (?:a )?folder "
            r"(?:named |called )?([\w -]+?) "
            r"(?:on|in) (?:my |the )?"
            r"(desktop|documents|downloads)",
            text,
            re.IGNORECASE
        )

        if folder_match:
            from controllers import files

            name = folder_match.group(1).strip()
            location = folder_match.group(2).title()

            result = files.create_folder(
                f"{location}/{name}"
            )

            state("FIRING")
            return result
        plan = agent.ask(self.client,command,self.history)
        if isinstance(plan,str):
            return plan
        routine_keywords = (
            "whenever i say",
            "when i say",
            "save as a routine",
            "create a routine",
            "create a macro",
            "remember this workflow"
        )

        if not any(k in command.lower() for k in routine_keywords):
            plan["save_as"] = ""
        result = agent.run(plan,self.client,state)
        if not plan["steps"]:
            self.history = (self.history + [{"role":"user","content":command},
                            {"role":"assistant","content":result[:700]}])[-6:]
        return result
