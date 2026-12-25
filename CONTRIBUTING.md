# Contributing

Thank you for helping. Small fixes are as welcome as new skills.

## Good first contributions

- **Add a component to FDS.** Add it under `skills/fds/components`, then run `sh tools/sync-base.sh`.
  List its files in `tools/ship.txt`, for `fds` and for `hex/base`. The packer stops on a file that is not there.
- **Improve the fork maker.** `skills/hex/scripts/hex.py` has the rules. Add a test with it.
- **Add a skill.** Read `docs/ADD-A-SKILL.md`.

## Before you open a pull request

```sh
sh tools/sync-base.sh        # only if you touched skills/fds
sh tools/release.sh
```

The release script must end with "release: ok".

## House rules

- Python 3 standard library only.
- Scripts never delete a user's files.
- Every colour carries its hex code.
- A claim about a law needs a link. Add the date you read it.
- If you could not open the source, call the claim a lead.
- No personal data and no private links.

## Style

Plain words. Short sentences. No long dashes. No emojis. British spelling.

Explain why a rule exists. A reason travels further than a command.

## Conduct

Be kind. Be specific. Assume good faith. Critique the work, not the person.
