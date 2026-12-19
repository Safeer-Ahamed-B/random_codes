import inspect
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


def schema(name, func):
    props = {}
    for key in inspect.signature(func).parameters:
        field = {"type": "string"}
        if key == "app_name":
            field["enum"] = list(tools.APPS)
        if key == "keys":
            field = {"type": "array", "items": {"type": "string"}}
        if key == "steps":
            field = {"type": "array", "items": {"type": "object",
                     "properties": {"tool": {"type": "string", "enum": list(tools.ACTIONS)},
                                    "args": {"type": "object"}},
                     "required": ["tool", "args"]}}
        props[key] = field
    return {"type": "function", "function": {"name": name,
            "description": name.replace("_", " "),
            "parameters": {"type": "object", "properties": props,
                           "required": list(props)}}}


class Brain:
    def __init__(self):
        from ollama import Client
        self.client = Client(host="http://127.0.0.1:11434", timeout=90, trust_env=False)

    def respond(self, command, state):
        if macros.normalize(command) in {"breathe fire", "breath fire", "please breathe fire",
                                          "breathe fire please", "can you breathe fire"}:
            state("FIRING")
            return "Breathing fire!"
        steps = macros.match(command)
        if steps is not None:
            reply = macros.play(steps)
            if reply and "No matching files" not in reply:
                state("FIRING")
            return reply
        reply = direct_browser(command)
        if reply is not None:
            if reply.startswith("Opened "):
                state("FIRING")
            return reply
        prompt = (
            "You understand English, Tamil and Tanglish. "
            "Understand conversational spoken Tamil. "
            "Open pannu means open. "
            "Search pannu means search. "
            "Close pannu means close. "
            "Thora means open. "
            "Understand mixed Tamil and English commands. "
            "Use available tools for requested actions. "
            "Reply in the language used by the user. "
            "You are a local Windows assistant. Answer briefly. For explicit actions use "
            "exactly one tool. Never claim an action without a tool. For 'whenever I say' "
            "or 'teach' only call create_macro, never run its actions now. Example steps: "
            '[{"tool":"open_application","args":{"app_name":"vscode"}},'
            '{"tool":"move_files_by_extension","args":{"ext":".pdf","src":"Downloads",'
            '"dst":"Documents/Study"}}]. Use relative home folders. Use lowercase keys. '
            f"Shortcuts: {tools.SHORTCUTS}. Approved scripts: {list(c.SCRIPTS)}. "
            "If unclear ask for a single rephrased request."
        )
        result = self.client.chat(model=c.OLLAMA, options={"temperature": 0},
            messages=[{"role": "system", "content": prompt},
                      {"role": "user", "content": command}],
            tools=[schema(k, v) for k, v in tools.TOOLS.items()
                   if k != "run_script" or c.SCRIPTS])
        calls = result.message.tool_calls or []
        if not calls:
            if re.match(r"^\s*search_web\b", result.message.content or "", re.I):
                return "Say search for, followed by your topic."
            return result.message.content or "Please repeat that."
        if len(calls) != 1:
            return "Please request one action or teach a macro."
        call = calls[0].function
        reply = tools.dispatch(call.name, call.arguments)
        if reply.startswith(("Opened ", "Launched ", "Pressed ", "Moved ", "Script finished",
                             "Wake word changed to ", "Saved ", "Macro deleted.")):
            state("FIRING")
        return reply
