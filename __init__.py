"""hermes-deletion-approval: an assistant that manages a Hermes with several profiles deletes nothing before its person says yes.

Its one module registers what it needs through Hermes's documented hooks and middleware. Nothing here changes Hermes's code.
"""
import importlib

MODULES = ('deletions',)


def register(ctx):
    for name in MODULES:
        importlib.import_module(f'.{name}', __name__).register(ctx)
