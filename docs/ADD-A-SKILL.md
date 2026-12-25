# Add a skill

A skill is a folder with one file, `SKILL.md`. Scripts and reference files are optional.

## Start

```sh
sh tools/new-skill.sh font
```

This makes `skills/font/SKILL.md` from the template. It changes nothing else.

## Write it

1. **Name.** Lower case letters, digits and hyphens. The folder and the header must match.
2. **Description.** Say what it does, then when to use it. Use the words people type.
3. **Body.** Steps, the shape of a good answer, and the rules.
4. **Scripts.** Put them in `scripts/`. Python 3 standard library only.
5. **References.** Put long notes in `references/`. Point to them from `SKILL.md`.

Keep `SKILL.md` under 500 lines. Move detail into reference files.

## Good habits

- Explain why each rule exists.
- Say what the skill cannot check.
- Mark facts as read, with a link and a date, or as leads.
- Ask the user with choices, not open questions.
- Never delete a user's files.

## List it

Add the skill in four places.

1. `README.md`, in the table under "What it does". Link it as `(skills/<name>)`.
2. `.claude-plugin/marketplace.json`. Add `"./skills/<name>"` to the `rang` plugin, and add a plugin of its own.
3. `tests/test_rang.py`. Add its name to the list in `test_skill_headers`.
4. `tools/ship.txt`. Add one line for each file in the folder. A file that is not listed stops the packer.

## Check it

```sh
sh tools/release.sh
```

It checks the header, the two listings, the tests and the leak scan. Then it packs the skill.

## Test it for real

Give the skill to an agent with a task a real person would ask. Read what it does.
If it wastes steps, cut the part of the skill that caused them.
