import re
import config as c


def normalize(text):
    return " ".join(re.findall(r"[a-z0-9\u0b80-\u0bff]+", text.casefold()))


def phrase(text):
    result = normalize(text)
    if not 1 <= len(result.split()) <= 12:
        raise ValueError("Use one to twelve words")
    return result


def update_wake_word(new_wake_word):
    word = phrase(new_wake_word)
    c.save(c.DATA / "settings.json", {**c.settings(), "wake_word": word})
    return "Wake word changed to " + word


def all_macros():
    return c.read("macros.json", {})


def validate(steps):
    from core.tools import check
    if not isinstance(steps, list) or not 1 <= len(steps) <= 12:
        raise ValueError("Expected 1 to 12 steps")
    for step in steps:
        check(step["tool"], step["args"], action_only=True)


def create_macro(trigger_phrase, steps):
    key = phrase(trigger_phrase)
    validate(steps)
    items = all_macros()
    if key in items:
        return "That macro exists. Delete it before replacing it."
    c.save(c.DATA / "macros.json", {**items, key: steps})
    return "Saved " + key


def delete_macro(trigger_phrase):
    items = all_macros()
    if items.pop(phrase(trigger_phrase), None) is None:
        return "No such macro."
    c.save(c.DATA / "macros.json", items)
    return "Macro deleted."


def match(command):
    return all_macros().get(normalize(command))


def play(steps):
    from core.tools import dispatch
    validate(steps)
    from core.agent import guard
    results = []
    for step in steps:
        guard()
        results.append(dispatch(step["tool"], step["args"]))
    return ". ".join(results)
