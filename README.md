# Hermes deletion approval

One plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent), `hermes-deletion-approval`: an assistant that manages the other assistants of a Hermes deletes nothing before its person says yes. Hermes's code is untouched: the plugin uses its documented plugin interfaces. It does one thing; our other plugins are separate repositories, so an agent takes only the ones it needs.

## What it does

Hermes asks in the chat before a command it takes for dangerous. It does not take every deletion for one. A `pre_tool_call` hook makes it ask for the rest: the concierge script's purge, Hermes's profile delete, Docker's removals and a deletion under Hermes's home. In a scheduled job nobody can answer, so these are refused there.

## Install

The repository is the plugin, so Hermes installs it from the repository itself:

```sh
hermes plugins install starknet-innovation/hermes-deletion-approval --enable
```

Remove it with `hermes plugins remove hermes-deletion-approval`. On a Hermes with several profiles, each profile lists the plugin in its own `plugins.enabled`.

The plugin carries a self check that needs no network and no model. Run it on the interpreter Hermes runs on, after installing:

```sh
python ~/.hermes/plugins/hermes-deletion-approval/check.py --source /path/to/hermes-agent
```

It exits 0 when this Hermes knows everything the plugin asks for. `--source` is only needed when Hermes's modules are not already importable.

## Update

```sh
hermes plugins update --yes
```

That pulls the tip of `main`, which is always the version to run. Keep the plugin at the root of its repository: `hermes plugins update --yes` skips a plugin that was installed from a folder of a repository. Hermes loads plugins when its process starts: a gateway that is already running needs a restart to pick up a plugin that was installed or changed.

## Tests

The tests need nothing beyond Python 3:

```sh
python3 -B -m unittest discover -s tests
```

## License

[MIT](LICENSE)
