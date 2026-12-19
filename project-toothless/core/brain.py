import inspect
import config as c
from core import tools, macros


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
        steps = macros.match(command)
        if steps is not None:
            state("FIRING")
            return macros.play(steps)
        prompt = (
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
            return result.message.content or "Please repeat that."
        if len(calls) != 1:
            return "Please request one action or teach a macro."
        call = calls[0].function
        return tools.dispatch(call.name, call.arguments)
