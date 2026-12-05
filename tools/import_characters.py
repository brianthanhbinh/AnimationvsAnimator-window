#!/usr/bin/env python3
"""Import AVAW character folders into web/custom-characters.

A pack is a folder containing character.json. Optional PNG assets and JSON
animation/effect files are copied unchanged. No imported Python code is executed.
"""
from __future__ import annotations
import argparse, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "web" / "custom-characters"

def safe_id(value: str) -> str:
    value = re.sub(r"[^a-z0-9_-]+", "-", value.lower()).strip("-_")
    if not value or len(value) > 40:
        raise ValueError(f"Invalid character id: {value!r}")
    return value

def validate_pack(folder: Path) -> dict:
    path = folder / "character.json"
    if not path.is_file():
        raise ValueError(f"{folder}: missing character.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["id"] = safe_id(str(data.get("id") or folder.name))
    if not str(data.get("name", "")).strip():
        raise ValueError(f"{folder}: character name is required")
    color = data.get("color", "#8fc9ff")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
        raise ValueError(f"{folder}: color must be #RRGGBB")
    data["color"] = color
    data["hp"] = max(1, min(10000, int(data.get("hp", 100))))
    skill = data.get("skill", {})
    if not isinstance(skill, dict) or not isinstance(skill.get("actions", []), list):
        raise ValueError(f"{folder}: skill.actions must be a list")
    allowed = {"damage_target", "heal_self", "heal_team", "dash_to_target", "area_damage", "shield"}
    for action in skill.get("actions", []):
        if not isinstance(action, dict) or action.get("type") not in allowed:
            raise ValueError(f"{folder}: unsupported skill action {action!r}")
    behavior = data.get("behavior", {})
    if not isinstance(behavior, dict):
        raise ValueError(f"{folder}: behavior must be an object")
    return data

def main() -> None:
    parser = argparse.ArgumentParser(description="Import one or more AVAW character packs")
    parser.add_argument("folder", type=Path, help="Folder containing character folders, or one character folder")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT, help="Output folder (default: repository web/custom-characters)")
    args = parser.parse_args()
    source = args.folder.resolve()
    candidates = [source] if (source / "character.json").is_file() else sorted(p for p in source.iterdir() if p.is_dir())
    if not candidates:
        raise SystemExit("No character folders found.")
    args.output.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"characters": []}
    entries = {item["id"]: item for item in manifest.get("characters", [])}
    imported = 0
    for folder in candidates:
        data = validate_pack(folder)
        char_id = data["id"]
        destination = args.output / char_id
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(folder, destination, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (destination / "character.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        entries[char_id] = {"id": char_id}
        print(f"Imported {data['name']} -> {destination}")
        imported += 1
    manifest["characters"] = sorted(entries.values(), key=lambda item: item["id"])
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Done: {imported} pack(s). Commit the generated web/custom-characters folder and push the site.")

if __name__ == "__main__":
    main()
