# AVA Python Character Builder

Desktop editor for the original Python AVA project (not the Stickworld web app).

## Run on Windows

```powershell
py -m pip install -r requirements.txt
py character_builder.py
```

Tkinter is included with standard Windows Python installations. Pillow is the only extra dependency.

## Features
- Draw on separate transparent layers: head, torso, arms, legs, and extra
- Pen, eraser, color picker, brush size, undo, and clear
- Assembled preview
- Character name, ID, HP, and movement speed
- Edit real Python behavior hooks
- Import and export character folders

## Exported pack layout

```text
character_id/
  character.json
  README.txt
  scripts/
    behavior.py
  sprites/
    parts/
      head.png
      torso.png
      left_arm.png
      right_arm.png
      left_leg.png
      right_leg.png
      extra.png
```

The script exports `on_update(character, world, dt)` and `on_ability(character, world, target)` hooks. The original AVA runtime still needs an adapter to load these exported packs and call those hooks; this editor does not silently modify or replace `ava.py`.
