# AVAW custom character packs

## Import
Run with Python 3.9+:

```bash
python tools/import_characters.py examples/characters
```

The importer copies each character folder into `web/custom-characters/<id>/`
and updates `web/custom-characters/manifest.json`. Commit and push the generated
folder to make those characters appear in the web cast.

## Pack layout
Each character folder needs `character.json`. Optional subfolders such as
`sprites/`, `animations/`, and `effects/` are copied for future asset use.
The current runtime uses the character stats, AI tuning, and skill actions.

## Ability scripting
Abilities are currently authored as a restricted JSON action list, not arbitrary
Python. This is intentional: the browser never executes imported code. Supported
actions: `damage_target`, `heal_self`, `heal_team`, `dash_to_target`,
`area_damage`, and `shield`. Use `cooldown`, `amount`, `radius`, and
`color` to tune them. Unknown actions are rejected by the importer.

See `examples/characters/ember/character.json` for a complete working example.
