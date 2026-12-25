"""The rule offline. Invented paths and names only; no Hermes, no VM and no model. Hermes's two modules
the rule may import are stood in for here."""
import importlib.util
import os
from pathlib import Path
import sys
import types
import unittest
from unittest import mock

# Importing the plugin files must not leave __pycache__ beside them.
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(f'plugin_{name}', ROOT / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Rule(unittest.TestCase):
    ROOT_HOME = '/home/agent/.hermes'

    def setUp(self):
        self.home = f'{self.ROOT_HOME}/profiles/ana'
        self.cron = ''
        constants = types.ModuleType('hermes_constants')
        constants.get_hermes_home = lambda: Path(self.home)
        constants.get_default_hermes_root = lambda: Path(self.ROOT_HOME)
        context = types.ModuleType('gateway.session_context')
        context.get_session_env = lambda name, default='': self.cron
        patch = mock.patch.dict(sys.modules, {'hermes_constants': constants, 'gateway': types.ModuleType('gateway'), 'gateway.session_context': context})
        patch.start()
        self.addCleanup(patch.stop)
        self.deletions = load('deletions')

    def ask(self, command, tool='terminal'):
        return self.deletions.ask(tool, {'command': command, 'patch': command})

    def test_the_admin_is_asked_before_a_deletion(self):
        self.home = f'{self.ROOT_HOME}/profiles/admin'
        script = 'sh ~/.hermes/scripts/hermes-python /home/agent/.hermes/scripts/concierge.py'
        for command in (f'{script} purge "Familia García"', 'hermes profile delete ana -y', 'docker rm -f abc', 'docker volume rm x', 'docker system prune -af',
                        'cd ~/.hermes/profiles/ana && rm memories/a.md', 'find ~/.hermes/profiles/ana -name "*.md" -delete',
                        'python3 -c "import os; os.remove(\'/home/agent/.hermes/profiles/ana/state.db\')"', 'sqlite3 state.db "DELETE FROM messages"',
                        ': > ~/.hermes/profiles/ana/memories/MEMORY.md', 'cd ~/.hermes/profiles/ana; > state.db'):
            with self.subTest(command):
                self.assertEqual(self.ask(command)['action'], 'approve')
        self.assertIn('Familia García', self.ask(f'{script} purge "Familia García"')['message'])
        # Every spelling of the header that Hermes's parser takes for a deletion.
        for patch in ('*** Delete File: a.md', '***Delete File: a.md', '*** Delete  File: a.md', '***\tDelete\tFile:a.md', '*** Delete File: a.md\r',
                      '*** Begin Patch\n*** Update File: b.md\n@@\n-old\n+new\n***Delete File: a.md\n*** End Patch'):
            with self.subTest(patch):
                self.assertEqual(self.ask(patch, 'patch')['action'], 'approve')
        # Not a header to the parser: it is at the start of a line and in these letters. A move keeps the file.
        for patch in ('*** Update File: b.md\n@@\n-old\n+*** Delete File: a.md', ' *** Delete File: a.md', '*** delete file: a.md',
                      '*** Move File: a.md -> b.md', '*** Update File: a.md\n@@\n-old\n+new'):
            with self.subTest(patch):
                self.assertIsNone(self.ask(patch, 'patch'))
        # A yes to one is not a yes to another.
        self.assertNotEqual(self.ask(f'{script} purge ana')['rule_key'], self.ask(f'{script} purge ben')['rule_key'])
        # Reading the command's usage deletes nothing.
        for command in (f'{script} purge --help', f'{script} purge -h', f'{script} purge --removed --help',
                        f'{script} remove ana', f'{script} list', 'rm /tmp/a.txt', 'docker restart abc', 'docker ps', 'sudo apt remove -y cowsay',
                        'rm ~/.hermes/scratch/a.txt', 'cat ~/.hermes/profiles/ana/SOUL.md', 'docker run --rm alpine true',
                        'echo hello > ~/.hermes/profiles/ana/SOUL.md', 'hermes --version >> ~/.hermes/concierge/maintenance.md'):
            with self.subTest(command):
                self.assertIsNone(self.ask(command))

    def test_a_yes_to_one_patch_deletion_is_not_a_yes_to_another(self):
        self.home = f'{self.ROOT_HOME}/profiles/admin'
        one, other = (self.ask(f'*** Delete File: {name}', 'patch') for name in ('a.md', 'notes/b.md'))
        self.assertNotEqual(one['rule_key'], other['rule_key'])
        self.assertIn('a.md', one['message'])
        both = self.ask('*** Delete File: a.md\n***Delete File: notes/b.md\r', 'patch')
        self.assertTrue(both['message'].endswith('a.md, notes/b.md'), both)

    def test_nothing_is_deleted_in_a_scheduled_job(self):
        self.home, self.cron = f'{self.ROOT_HOME}/profiles/admin', '1'
        self.assertEqual(self.ask('hermes profile delete ana -y')['action'], 'block')


if __name__ == '__main__':
    unittest.main()
