"""The admin's assistant deletes nothing before the admin says yes.

WORKAROUND: Hermes asks in the chat before a command it takes for dangerous (approvals.mode: smart, with
the rule in the admin's settings). Its patterns do not take every deletion for one, so this makes it ask
for the rest: the concierge script's purge, Hermes's profile delete, Docker's removals, and a quieter
deletion under Hermes's home. What Hermes already flags is left to it, so that the admin is asked once.
In a scheduled job nobody can answer: these are refused. Remove when: Hermes's settings can name the
commands and patches to ask about and to refuse in a scheduled job. Its patterns will not get there: they
flag `find -delete` and Docker's container and volume removals, leave image removals out on purpose and
have none for its own profile delete, and the purge and the data paths are ours.
"""
import os
from pathlib import Path
import re

from hermes_constants import get_hermes_home

# A name, never an option: `purge --help` only prints the usage.
PURGE = re.compile(r'concierge\.py["\']?\s+purge\s+(--removed\s+)?("[^"]*"|\'[^\']*\'|[^\s-]\S*)')
ALWAYS = (
    (re.compile(r'\bhermes\b[^\n;|&]*\bprofile\s+delete\b'), 'Delete an assistant with everything it has'),
    (re.compile(r'\bdocker\b[^\n;|&]*\s(?:rm|remove|rmi|prune)\b|\bdocker\b[^\n;|&]*\bdown\b[^\n;|&]*\s(?:-v|--volumes)\b'),
     'Delete containers, images or volumes'),
)
VERB = re.compile(r'\b(?:rm|unlink|shred|rmdir|rmtree|truncate)\b|\bos\.remove\b|\s-delete\b|--remove-source-files\b|\bDROP\s+TABLE\b|\bDELETE\s+FROM\b', re.I)
# A file emptied by a redirection of nothing.
EMPTY = re.compile(r'(?:^|[;&|\n])\s*(?::|true|cat\s+/dev/null|echo\s+-n|printf\s+(?:""|\'\'))?\s*>\s*[^>&\s]|\bcp\s+/dev/null\s')
DATA = re.compile(r'\.hermes\b|\bprofiles/|\bsandboxes/|\bbackups\b|\bmemories\b|\bsessions\b|state\.db')
# The assistant's own scratch, where it may clean up by itself.
SCRATCH = re.compile(r'\.hermes/(?:scratch|profiles/admin/(?:scratch|cache/scratch))(?:/|\b)')
# The header as Hermes's V4A parser reads it: at the start of a line, with any spacing.
DELETE = re.compile(r'^\*\*\*\s*Delete\s+File:[ \t]*(.*)', re.M)


def flagged(command):
    """Whether Hermes itself will ask about this command."""
    try:
        from approval.detection.patterns import detect_dangerous_command
        return bool(detect_dangerous_command(command)[0])
    except Exception:
        return False


def question(tool_name, args):
    """What to ask the admin about this call, or ''."""
    if tool_name == 'patch':
        files = [name.strip() for name in DELETE.findall(str(args.get('patch', '')))]
        return f'Delete {", ".join(files)[:300]}' if files else ''
    if tool_name != 'terminal':
        return ''
    command = str(args.get('command', ''))
    if found := PURGE.search(command):
        return f'Delete everything of {"the removed " if found[1] else ""}{found[2]} for good: its conversations, memory, files and container'
    for pattern, text in ALWAYS:
        if pattern.search(command):
            return f'{text}: {command[:300]}'
    if (VERB.search(command) or EMPTY.search(command)) and DATA.search(SCRATCH.sub('', command)):
        return f'Delete data: {command[:300]}'
    return ''


def scheduled():
    try:
        from gateway.session_context import get_session_env
        return bool(get_session_env('HERMES_CRON_SESSION', ''))
    except ImportError:
        return bool(os.environ.get('HERMES_CRON_SESSION'))


def ask(tool_name='', args=None, **context):
    if Path(get_hermes_home()).name != 'admin':
        return None
    args = args if isinstance(args, dict) else {}
    text = question(tool_name, args)
    if not text:
        return None
    if scheduled():
        return {'action': 'block', 'message': 'Nothing is deleted in a scheduled job. Leave it, and tell the admin what you would delete and why.'}
    if tool_name == 'terminal' and flagged(str(args.get('command', ''))):
        return None
    # A key of its own per question: a yes is for this deletion, not for the next.
    return {'action': 'approve', 'message': text, 'rule_key': f'concierge-delete:{text}'}


def register(ctx):
    ctx.register_hook('pre_tool_call', ask)
