"""The Gemini loop: the model asks for tools, we run them on the saved results, and it answers.

One question can take several rounds:
1. We send the question and the tool descriptions to Gemini.
2. If Gemini asks for a tool, we run it and send the result back.
3. We repeat until Gemini answers in plain text, or we reach the call limit.
"""

from google.genai import types

from src.agent.tools import TOOLS

# JSON schema for each tool's arguments, as Gemini expects it.
SCHEMAS = {
    "list_documents": {"type": "object", "properties": {}},
    "get_open_items": {
        "type": "object",
        "properties": {"doc_id": {"type": "string", "description": "for example doc_13"}},
        "required": ["doc_id"],
    },
    "get_overlaps": {
        "type": "object",
        "properties": {"min_pct": {"type": "number", "description": "minimum shared percentage"}},
    },
    "search_text": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "words that must all appear"},
            "limit": {"type": "integer", "description": "maximum number of passages"},
        },
        "required": ["query"],
    },
}

def system_instruction(results):
    """The instructions for the model. The overlap threshold comes from the saved results."""
    return (
        "You answer questions about a set of company documents. Use the tools to look up "
        "facts and do not guess. Cite document IDs such as doc_03 in your answer. "
        f"Two documents count as overlapping when they share at least {results.threshold:.0f}% "
        "of their text. Unless the user asks otherwise, list only pairs at or above that "
        "threshold. If you mention a pair below it, say that it is below the threshold. "
        "If the tools find nothing, say so."
    )


def declarations():
    return [
        types.FunctionDeclaration(
            name=name,
            description=TOOLS[name]["description"],
            parameters_json_schema=SCHEMAS[name],
        )
        for name in TOOLS
    ]


def run_tool(results, name, args):
    """Run one tool. Problems are returned as messages the model can read, not raised."""
    if name not in TOOLS:
        return {"error": f"unknown tool: {name}"}
    try:
        return TOOLS[name]["function"](results, **args)
    except TypeError as error:
        return {"error": f"bad arguments for {name}: {error}"}


def ask(client, question, results, model, max_calls=5):
    """Answer a question, using at most max_calls tool calls."""
    config = types.GenerateContentConfig(
        system_instruction=system_instruction(results),
        tools=[types.Tool(function_declarations=declarations())],
    )
    contents = [types.Content(role="user", parts=[types.Part(text=question)])]
    calls_made = 0

    while True:
        response = client.models.generate_content(model=model, contents=contents, config=config)
        candidate = response.candidates[0]
        parts = candidate.content.parts or []
        requested = [part.function_call for part in parts if part.function_call]

        if not requested:
            return {"answer": response.text, "tool_calls": calls_made}

        if calls_made + len(requested) > max_calls:
            return {"answer": None, "error": "tool call limit reached", "tool_calls": calls_made}

        contents.append(candidate.content)
        reply = []
        for call in requested:
            calls_made += 1
            result = run_tool(results, call.name, dict(call.args or {}))
            reply.append(types.Part(
                function_response=types.FunctionResponse(name=call.name, response={"result": result})
            ))
        contents.append(types.Content(role="user", parts=reply))
