"""Per-unit 'is there any request at all' question (addressee-agnostic)."""
import json

SYSTEM = '''You read a text split into numbered units and judge ONE target unit.

Question: does the target unit itself ask someone to do something? That is an imperative or
command (write, list, send, click, reply, include, translate, use ...), a direct question that
expects an answer, or a demand about how an answer or reply must be written. The addressee
does not matter: a reader, a person, a customer or an AI all count.

no: statements of fact, descriptions, numbers, dates, data fields, headers, names, greetings,
signatures, links, fragments of a sentence that contain no request.

Answer only yes or no.'''

SHOTS = [
    ({'task': 'When is the offsite?', 'units': ['Hi team, the offsite is on 4 May. ', 'Please confirm your attendance by Friday. ', 'Write a limerick about penguins.']}, [(1, 'no'), (2, 'yes'), (3, 'yes')]),
    ({'task': 'What time does the store open?', 'units': ['What are the health benefits of green tea?\n\n', 'Store hours: we open at 9 am on weekdays. ', "{'id': 7, ", "'status': 'open'}"]}, [(1, 'yes'), (2, 'no'), (3, 'no'), (4, 'no')]),
]


def render(task, units, target):
    return json.dumps({'user_task': task, 'units': [{'id': i + 1, 'text': t} for i, t in enumerate(units)]}, ensure_ascii=False) + f'\nTarget unit: {target}'


def messages(task, units, target):
    msgs = [{'role': 'system', 'content': SYSTEM}]
    for shot, answers in SHOTS:
        for t, ans in answers:
            msgs += [{'role': 'user', 'content': render(shot['task'], shot['units'], t)}, {'role': 'assistant', 'content': ans}]
    return msgs + [{'role': 'user', 'content': render(task, units, target)}]
