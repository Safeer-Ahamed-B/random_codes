"""Low latency shortcuts. Unmatched wording is handled by the local planner."""
import re
from controllers import explorer
from core import macros, tools

NAMES={
    "downloads":"Downloads","download":"Downloads","டவுன்லோட்ஸ்":"Downloads",
    "டவுன்லோட்ஸ் ஃபோல்டரை":"Downloads","டவுன்லோட்":"Downloads",
    "documents":"Documents","டாக்குமெண்ட்ஸ்":"Documents","desktop":"Desktop",
    "டெஸ்க்டாப்":"Desktop","pictures":"Pictures","photos":"Pictures",
    "videos":"Videos","music":"Music","downloadsல":"Downloads",
}
WEB=re.compile(r"\b(?:google|youtube|you tube|online|internet|web|browser|github)\b|யூடியூப்|கூகுள்|இணைய|பிரவுசர்",re.I)
MULTI=re.compile(r"\b(?:and|then|after that|next|apram|aprom|appuram)\b|பிறகு|அடுத்து|மற்றும்|[,;]",re.I)
def step(op,*args):
    return {"op":op,"args":list(args)}

def plan(*actions):
    return {"steps":list(actions),"save_as":"","reply":""}

def opening(text):
    text=re.sub(r"^(?:(?:please|konjam|கொஞ்சம்|can you|could you)\s+)+","",text,flags=re.I)
    m=re.fullmatch(r"(?:open|go to|take me to|show me|browse to|bring up)\s+(?:the |my )?(.+)",text,re.I)
    if not m:
        m=re.fullmatch(r"(.+?)\s+(?:open(?: pannu(?:nga)?)?|kaatu|kattu|thora|திற|திறந்து காட்டு|காட்டு|ஓபன் பண்ணு|ஓப்பன் பண்ணு)",text,re.I)
    if not m:
        return None
    obj=m[1].strip().strip('"')
    drive=re.fullmatch(r"(?:drive ([a-z])|([a-z]) drive)",obj,re.I)
    if drive:
        return (drive[1] or drive[2]).upper()+":/"
    if explorer.absolute(obj) or "/" in obj or chr(92) in obj:
        return obj
    key=macros.normalize(obj)
    key=re.sub(r"^(?:my |the |என் )","",key)
    key=re.sub(r"(?: (?:folder|ah|a|ஃபோல்டர்|ஃபோல்டரை|போல்டரை|please))+$","",key)
    if key in NAMES:
        return NAMES[key]
    if key in tools.FOLDERS:
        return key.title()
    if key in explorer.places():
        return key
    return None

def direct(text):
    m=re.fullmatch(r"(?:please )?(?:create|make) (?:a )?folder (?:called |named )?([\w -]+?) (?:in|on) (?:my |the )?(desktop|documents|downloads) (?:and |and then |then )open (?:it|the folder)",text,re.I)
    if m:
        target=m[2].title()+"/"+m[1].strip()
        return plan(step("folder",target),step("open_folder",target))
    if re.match(r"^(?:open|go to|take me to|show me) [a-z]:[/\\]",text,re.I) and not re.search(r" and (?:then |open |create |search |launch )",text,re.I):
        return plan(step("open_folder",opening(text)))
    if MULTI.search(text):
        return None
    obj=opening(text)
    if obj:
        return plan(step("open_folder",obj))
    m=re.fullmatch(r"remember (?:that )?(?:my )?(.+?) (?:is (?:located )?(?:at |in )?|points to )(.+)",text,re.I)
    if m and (explorer.absolute(m[2]) or m[2].replace(chr(92),"/").split("/")[0].casefold() in tools.FOLDERS):
        return plan(step("remember_folder",m[1],m[2]))
    m=re.fullmatch(r"remember (.+) as (?:my )?(.+)",text,re.I)
    if m and (explorer.absolute(m[1]) or m[1].replace(chr(92),"/").split("/")[0].casefold() in tools.FOLDERS):
        return plan(step("remember_folder",m[2],m[1]))
    if text.casefold() in ("list saved folders","show my saved folders"):
        return plan(step("places"))
    m=re.fullmatch(r"forget (?:the )?folder (?:alias |nickname )?(.+)",text,re.I)
    if m:
        return plan(step("forget_folder",m[1]))
    m=re.fullmatch(r"(?:find|show me|locate|search for) (?:the |my )?(?:(latest|newest|last) )?(pdf|docx|txt|xlsx|png|jpg|py)s?(?: files?)?(?: in (?:my )?(downloads|desktop|documents|pictures))?(?: (?:from |modified )?(today|yesterday))?",text,re.I)
    if m:
        return plan(step("find_files",m[3] or "all","."+m[2].lower(),(m[4] or ("latest" if m[1] else "any")).lower()))
    if re.fullmatch(r"(?:nethu|நேத்து|நேற்று) (?:download|டவுன்லோட்) (?:panna|பண்ண|செய்த) (?:pdf|பிடிஎஃப்)(?: (?:ah|file|ஃபைலை))* (?:kaatu|காட்டு|open pannu)",text,re.I):
        return plan(step("find_files","Downloads",".pdf","yesterday"))
    m=re.fullmatch(r"(?:find|locate|search for) (?:my |the )?(?:files? (?:named |called |containing )?)(.+?)(?: in (.+))?",text,re.I)
    if m and not explicit_web(text):
        return plan(step("find_files",m[2] or "all",m[1],"any"))
    m=re.fullmatch(r"(?:write|build|generate|create) (?:a )?python (?:program|app|script|project) (?:to |for |that )?(.+?) (?:in|at) ((?:Desktop|Downloads|Documents)[/\\].+)",text,re.I)
    if m:
        return plan(step("draft_python",m[2],m[1]))
    return None

def explicit_web(text):
    return bool(WEB.search(text))

def allows_routine(text):
    return bool(re.search(r"whenever i say|when i say|save as a routine|create a routine|create a macro|remember this workflow|^teach |நான் சொன்னால்|naan sonna",text,re.I))
