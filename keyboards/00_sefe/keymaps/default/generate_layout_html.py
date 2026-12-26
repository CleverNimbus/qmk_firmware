#!/usr/bin/env python3
"""Generate an HTML view of QMK layers using keymap.c or keymap.json."""

from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
from pathlib import Path


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def read_json(path: Path) -> dict:
    return json.loads(read_text(path))


def run_qmk_json2c(keymap_json_path: Path) -> str:
    try:
        result = subprocess.run(
            ["qmk", "json2c", str(keymap_json_path)],
            capture_output=True,
            text=True,
            check=True,
        )
    except FileNotFoundError as exc:
        raise SystemExit("qmk CLI is not available in PATH; cannot convert keymap.json") from exc
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or "").strip()
        raise SystemExit(
            f"Failed to convert {keymap_json_path} with `qmk json2c`.\n{stderr}"
        ) from exc
    return result.stdout


def list_available_sources(script_dir: Path) -> str:
    candidates: list[str] = []
    for name in ("keymap.c", "keymap.json"):
        candidate = script_dir / name
        if candidate.exists():
            candidates.append(str(candidate))
    for candidate in sorted(script_dir.glob("*.c")):
        candidate_str = str(candidate)
        if candidate_str not in candidates:
            candidates.append(candidate_str)
    if not candidates:
        return "none"
    return ", ".join(candidates)


def resolve_keymap_source(script_dir: Path, keymap_arg: Path | None) -> tuple[Path, str, Path | None]:
    if keymap_arg is not None:
        candidate = keymap_arg
        if not candidate.exists() and not candidate.is_absolute():
            script_relative = script_dir / candidate
            if script_relative.exists():
                candidate = script_relative
        if not candidate.exists():
            available = list_available_sources(script_dir)
            raise SystemExit(
                f"Keymap source not found: {keymap_arg}\n"
                f"Available sources in {script_dir}: {available}"
            )
        if candidate.suffix.lower() == ".json":
            return candidate, run_qmk_json2c(candidate), candidate
        return candidate, read_text(candidate), None

    keymap_c = script_dir / "keymap.c"
    if keymap_c.exists():
        return keymap_c, read_text(keymap_c), None

    keymap_json = script_dir / "keymap.json"
    if keymap_json.exists():
        return keymap_json, run_qmk_json2c(keymap_json), keymap_json

    candidates = sorted(script_dir.glob("*.c"))
    if not candidates:
        raise SystemExit(
            f"No keymap source found in {script_dir}. Expected keymap.c or keymap.json."
        )
    for candidate in candidates:
        source = read_text(candidate)
        if "keymaps[][MATRIX_ROWS][MATRIX_COLS]" in source:
            return candidate, source, None
    if len(candidates) == 1:
        return candidates[0], read_text(candidates[0]), None
    formatted = ", ".join(str(p.name) for p in candidates)
    raise SystemExit(
        "Could not auto-detect keymap source file. "
        f"Found: {formatted}. Pass --keymap /path/to/file.c or .json."
    )


def parse_layer_blocks(source: str) -> list[tuple[str, str, str]]:
    entries: list[tuple[str, str, str]] = []
    pattern = re.compile(r"\[([^\]]+)\]\s*=\s*([A-Za-z0-9_]+)\s*\(")
    for match in pattern.finditer(source):
        layer_name = match.group(1).strip()
        layout_name = match.group(2).strip()
        idx = match.end()
        depth = 1
        while idx < len(source) and depth > 0:
            ch = source[idx]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            idx += 1
        if depth != 0:
            raise ValueError(f"Unbalanced parentheses while parsing layer {layer_name}")
        body = source[match.end() : idx - 1]
        entries.append((layer_name, layout_name, body))
    return entries


def split_keys(args_body: str) -> list[str]:
    tokens: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in args_body:
        if ch == "(":
            depth += 1
            buf.append(ch)
            continue
        if ch == ")":
            depth -= 1
            buf.append(ch)
            continue
        if ch == "," and depth == 0:
            token = "".join(buf).strip()
            if token:
                tokens.append(token)
            buf = []
            continue
        buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        tokens.append(tail)
    return tokens


def extract_layer_target(expression: str) -> str | None:
    expr = expression.strip()
    direct_patterns = [
        r"^(?:MO|TO|TG|DF|OSL)\s*\(\s*([A-Za-z0-9_]+)\s*\)$",
        r"^LT\s*\(\s*([A-Za-z0-9_]+)\s*,",
        r"^LM\s*\(\s*([A-Za-z0-9_]+)\s*,",
    ]
    for pattern in direct_patterns:
        match = re.match(pattern, expr)
        if match:
            return match.group(1)
    return None


def parse_layer_key_macros(source: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    define_pattern = re.compile(r"^\s*#define\s+([A-Za-z_][A-Za-z0-9_]*)\s+(.+?)\s*$", re.MULTILINE)
    for match in define_pattern.finditer(source):
        alias = match.group(1).strip()
        mapping[alias] = match.group(2).strip()
    return mapping


def resolve_alias(alias: str, layer_macro_targets: dict[str, str]) -> str:
    seen: set[str] = set()
    while alias in layer_macro_targets and alias not in seen:
        seen.add(alias)
        alias = layer_macro_targets[alias].strip()
    return alias


def layer_target_for_key(key: str, layer_macro_targets: dict[str, str], layer_names: set[str]) -> str | None:
    key = key.strip()
    candidates: list[str] = []
    call_match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*\((.*)\)$", key)
    if call_match and call_match.group(1) in {"MO", "TO", "TG", "DF", "OSL", "LM", "LT", "TT", "OLSW"}:
        args = split_keys(call_match.group(2))
        if args:
            candidates.append(resolve_alias(args[0].strip(), layer_macro_targets))
    candidates.append(resolve_alias(key, layer_macro_targets))
    layer_stems = {name.lstrip("_") for name in layer_names}
    for candidate in candidates:
        target = extract_layer_target(candidate)
        if target and (target in layer_names or target.lstrip("_") in layer_stems):
            return target
        if candidate in layer_names or candidate.lstrip("_") in layer_stems:
            return candidate
    return None


def find_repo_root(start_dir: Path) -> Path | None:
    current = start_dir
    while True:
        if (current / ".git").exists():
            return current
        if current.parent == current:
            return None
        current = current.parent


def find_keyboard_json_upwards(start_dir: Path) -> Path | None:
    current = start_dir
    while True:
        candidate = current / "keyboard.json"
        if candidate.exists():
            return candidate
        if current.parent == current:
            return None
        current = current.parent


def candidate_layout_sources(keymap_dir: Path, keymap_json_data: dict | None) -> list[Path]:
    seen: set[Path] = set()
    candidates: list[Path] = []

    def add(path: Path | None) -> None:
        if path is None:
            return
        resolved = path.resolve()
        if resolved not in seen and path.exists():
            seen.add(resolved)
            candidates.append(path)

    add(keymap_dir / "keyboard.json")

    if keymap_json_data:
        keyboard_name = keymap_json_data.get("keyboard")
        if isinstance(keyboard_name, str) and keyboard_name:
            repo_root = find_repo_root(keymap_dir)
            if repo_root:
                add(repo_root / "keyboards" / keyboard_name / "keyboard.json")

    add(find_keyboard_json_upwards(keymap_dir))

    return candidates


def find_layout(layout_name: str, layout_sources: list[Path]) -> tuple[list[dict], Path]:
    for source in layout_sources:
        data = read_json(source)
        layout = data.get("layouts", {}).get(layout_name, {}).get("layout")
        if layout:
            return layout, source
    searched = ", ".join(str(p) for p in layout_sources) if layout_sources else "<none>"
    raise SystemExit(f"Layout {layout_name} not found. Searched: {searched}")


def resolve_title(keymap_json_data: dict | None, layout_sources: list[Path]) -> str:
    if keymap_json_data and isinstance(keymap_json_data.get("keyboard"), str):
        return f"{keymap_json_data['keyboard']} Layers"
    for source in layout_sources:
        data = read_json(source)
        name = data.get("keyboard_name")
        if isinstance(name, str) and name:
            return f"{name} Layers"
    return "QMK Layers"


KEYCODE_LABELS = {
    "APP": "Menu",
    "AMPR": "&",
    "ASTR": "*",
    "AT": "@",
    "BSPC": "Backspace",
    "BSLS": "\\",
    "CAPS": "Caps Lock",
    "CIRC": "^",
    "COLN": ":",
    "COMM": ",",
    "DEL": "Delete",
    "PDOT": "Numpad .",
    "DLR": "$",
    "DOT": ".",
    "DOWN": "Down",
    "DQUO": "\"",
    "END": "End",
    "ENT": "Enter",
    "EQL": "=",
    "ESC": "Esc",
    "EXLM": "!",
    "GRV": "`",
    "GT": ">",
    "HASH": "#",
    "HOME": "Home",
    "INS": "Insert",
    "LCBR": "{",
    "LT": "<",
    "LBRC": "[",
    "LALT": "Left Alt",
    "LCTL": "Left Ctrl",
    "LEFT": "Left",
    "LGUI": "Left GUI",
    "LPRN": "(",
    "LSFT": "Left Shift",
    "MINS": "-",
    "MUTE": "Mute",
    "NUM": "Num Lock",
    "PAUS": "Pause",
    "PAST": "*",
    "PEQL": "=",
    "PERC": "%",
    "PGDN": "Page Down",
    "PGUP": "Page Up",
    "PIPE": "|",
    "PLUS": "+",
    "PMNS": "-",
    "PPLS": "+",
    "PSCR": "Print Screen",
    "PSLS": "/",
    "QK_BOOT": "Bootloader Reset",
    "QUES": "?",
    "CAPS": "Caps Lock",
    "QUOT": "'",
    "RALT": "Right Alt",
    "RCBR": "}",
    "RBRC": "]",
    "RCTL": "Right Ctrl",
    "RGHT": "Right",
    "RGUI": "Right GUI",
    "RPRN": ")",
    "RSFT": "Right Shift",
    "SCRL": "Scroll Lock",
    "SCLN": "ñ",
    "SLSH": "-",
    "SPC": "Space",
    "TAB": "Tab",
    "TILD": "~",
    "UNDS": "_",
    "UP": "Up",
    "VOLD": "Volume Down",
    "VOLU": "Volume Up",
    "MS_BTN1": "Mouse Left Click",
    "MS_BTN2": "Mouse Right Click",
    "MS_BTN3": "Mouse Middle Click",
    "MS_LEFT": "Mouse Left",
    "MS_RGHT": "Mouse Right",
    "MS_UP": "Mouse Up",
    "MS_DOWN": "Mouse Down",
    "MS_WHLL": "Wheel Left",
    "MS_WHLR": "Wheel Right",
    "MS_WHLU": "Wheel Up",
    "MS_WHLD": "Wheel Down",
    "P0": "Numpad 0",
    "P1": "Numpad 1",
}


def extract_tap_key(expr: str) -> str | None:
    match = re.match(r"^([A-Za-z0-9_]+)\((.*)\)$", expr.strip())
    if not match:
        return None
    fn = match.group(1).strip()
    args = split_keys(match.group(2).strip())
    if not args:
        return None
    if fn.endswith("_T"):
        return args[0]
    if fn in {"LT", "MT", "TT"} and len(args) >= 2:
        return args[1]
    return None


ES_OUTPUT_LABELS = {
    # Output characters for QMK keymap_spanish.h codes (es-ES host layout)
    "ES_MORD": "º", "ES_QUOT": "'", "ES_IEXL": "¡", "ES_GRV": "` (dead)",
    "ES_PLUS": "+", "ES_NTIL": "ñ", "ES_ACUT": "´ (dead)", "ES_LABK": "<",
    "ES_FORD": "ª", "ES_EXLM": "!", "ES_DQUO": '"', "ES_BULT": "·",
    "ES_DLR": "$", "ES_PERC": "%", "ES_AMPR": "&", "ES_SLSH": "/", "ES_LPRN": "(",
    "ES_RPRN": ")", "ES_EQL": "=", "ES_QUES": "?", "ES_IQUE": "¿",
    "ES_CIRC": "^ (dead)", "ES_ASTR": "*", "ES_DIAE": "¨ (dead)", "ES_RABK": ">",
    "ES_SCLN": ";", "ES_COLN": ":", "ES_UNDS": "_", "ES_BSLS": "\\",
    "ES_PIPE": "|", "ES_AT": "@", "ES_HASH": "#", "ES_TILD": "~ (dead)",
    "ES_EURO": "€", "ES_NOT": "¬", "ES_LBRC": "[", "ES_RBRC": "]",
    "ES_LCBR": "{", "ES_RCBR": "}", "ES_MINS": "-", "ES_COMM": ",", "ES_DOT": ".",
    "ES_CCED": "ç",
}

MOD_NAMES = {    "LCTL": "Ctrl",
    "LSFT": "Shift",
    "LALT": "Alt",
    "LGUI": "GUI",
    "RCTL": "Ctrl",
    "RSFT": "Shift",
    "RALT": "Alt",
    "RGUI": "GUI",
    "C": "Ctrl",
    "S": "Shift",
    "A": "Alt",
    "G": "GUI",
    "HYPR": "Hyper",
    "MEH": "Meh",
    "LCA": "Ctrl+Alt",
    "LSA": "Shift+Alt",
    "RSA": "Shift+Alt",
    "RCS": "Ctrl+Shift",
}


def human_label(alias: str) -> str:
    # Output labels assume an es-ES host layout (keycodes remapped accordingly)
    if alias in {"KC_TRNS", "_______"}:
        return ""
    if alias in {"KC_NO", "XXXXXXX"}:
        return "No Key"
    if alias in KEYCODE_LABELS:
        return KEYCODE_LABELS[alias]
    if alias.startswith("ES_"):
        return ES_OUTPUT_LABELS.get(alias, alias[3:].replace("_", " "))
    tap_hold_match = re.match(r"^([A-Z]+)_T\s*\(\s*([A-Za-z0-9_]+)\s*\)$", alias)
    if tap_hold_match and tap_hold_match.group(1) in MOD_NAMES:
        tap_hold_mod = MOD_NAMES[tap_hold_match.group(1)]
        return human_label(tap_hold_match.group(2)) + f"|{tap_hold_mod}"
    tap_key = extract_tap_key(alias)
    if tap_key:
        return human_label(tap_key)
    mod_match = re.match(
        r"^(" + "|".join(MOD_NAMES) + r")\s*\((.*)\)$", alias
    )
    if mod_match:
        inner = human_label(mod_match.group(2))
        for side in ("Left ", "Right "):
            inner = inner.replace(side, "")
        return "+".join([*MOD_NAMES[mod_match.group(1)].split("+"), inner])
    df_match = re.match(r"^DF\s*\(\s*([A-Za-z0-9_]+)\s*\)$", alias)
    if df_match:
        return f"Default: {df_match.group(1).lstrip('_')}"
    osm_mod_match = re.match(r"^OSM\s*\(\s*MOD_([A-Za-z0-9_]+)\s*\)$", alias)
    if osm_mod_match:
        return human_label(f"KC_{osm_mod_match.group(1)}")
    if alias.startswith("KC_"):
        key = alias[3:]
        if len(key) == 1 and key.isalnum():
            return key
        if key.startswith("F") and key[1:].isdigit():
            return key
        return KEYCODE_LABELS.get(key, key.replace("_", " "))
    if alias.startswith("MO_"):
        return f"Momentary {alias[3:]}"
    if alias.startswith("OS_"):
        return f"One-shot {alias[3:]}"
    return alias.replace("_", " ")


def is_hold_switch(key: str) -> bool:
    return not re.match(r"^(DF|TO|TG)\s*\(", key)


def build_html(layers: list[dict], title: str) -> str:
    incoming_by_layer: dict[str, dict[tuple[int, int], list[tuple[str, str]]]] = {}
    for source_layer in layers:
        targets_by_index = source_layer.get("targets_by_index", [])
        for key, pos, target in zip(
            source_layer["keys"], source_layer["positions"], targets_by_index
        ):
            if not target:
                continue
            layer_positions = incoming_by_layer.setdefault(target, {})
            coord = (int(pos["x"]), int(pos["y"]))
            layer_positions.setdefault(coord, []).append((source_layer["name"], key))

    max_x = max(pos["x"] for layer in layers for pos in layer["positions"]) + 1
    max_y = max(pos["y"] for layer in layers for pos in layer["positions"]) + 1

    base_labels = [human_label(key) for key in layers[0]["keys"]] if layers else []
    layer_sections = []
    for i, layer in enumerate(layers):
        layer_name = layer["name"]
        incoming_positions = incoming_by_layer.get(layer_name, {})
        targets_by_index = layer.get("targets_by_index", [])
        keys = []
        layer_switches: list[str] = []
        hold_switches: list[str] = []
        switch_switches: list[str] = []
        seen_holds: set[tuple[str, str]] = set()
        for idx, (key, pos) in enumerate(zip(layer["keys"], layer["positions"])):
            alias_label = html.escape(key)
            real_label = human_label(key)
            if key in {"KC_TRNS", "_______"} and idx < len(base_labels):
                real_label = f"{base_labels[idx]} ↵" if base_labels[idx] else ""
            label_plain = re.sub(r"\|([A-Za-z+]+)", r" (\1)", real_label)
            mod_marker = re.match(r"^(.+)\|([A-Za-z+]+)( ↵)?$", real_label)
            if mod_marker:
                real_label = (
                    html.escape(mod_marker.group(1))
                    + ' <span class="hold-mod">'
                    + html.escape(mod_marker.group(2))
                    + "</span>"
                    + (mod_marker.group(3) or "")
                )
            else:
                real_label = html.escape(real_label)
            target_layer = None
            if idx < len(targets_by_index):
                target_layer = targets_by_index[idx]
            if target_layer is None:
                target_layer = layer["targets"].get(key)
            incoming_sources = incoming_positions.get((int(pos["x"]), int(pos["y"])), [])
            hold_sources = [s for s in incoming_sources if is_hold_switch(s[1])]
            switch_sources = [s for s in incoming_sources if not is_hold_switch(s[1])]
            classes = ["key"]
            if key in {"KC_TRNS", "_______"}:
                classes.append("transparent-key")
            if target_layer:
                classes.append("layer-key")
            if hold_sources:
                classes.append("hold-layer-key")
            class_attr = " ".join(classes)
            attrs = [f'data-alias="{alias_label}"', f'data-real="{html.escape(label_plain)}"']
            title_parts = []
            if target_layer:
                attrs.append(f'data-target-layer="{html.escape(target_layer)}"')
                title_parts.append(f"Activates layer {target_layer}")
            if target_layer:
                layer_switches.append(
                    f"<li><code>{alias_label}</code> activates <strong>{html.escape(target_layer)}</strong></li>"
                )
            if hold_sources:
                for source_layer_name, source_key in hold_sources:
                    hold_key = (source_layer_name, source_key)
                    if hold_key not in seen_holds:
                        seen_holds.add(hold_key)
                        hold_switches.append(
                            "<li><code>"
                            + html.escape(source_key)
                            + "</code> from <strong>"
                            + html.escape(source_layer_name)
                            + "</strong> holds this layer</li>"
                        )
            if incoming_sources:
                for source_layer_name, source_key in switch_sources:
                    switch_key = (source_layer_name, source_key)
                    if switch_key not in seen_holds:
                        seen_holds.add(switch_key)
                        switch_switches.append(
                            "<li><code>"
                            + html.escape(source_key)
                            + "</code> from <strong>"
                            + html.escape(source_layer_name)
                            + "</strong> switches the default layer to this</li>"
                        )
                if hold_sources:
                    hold_desc = ", ".join(
                        f"{source_key} ({source_layer_name})"
                        for source_layer_name, source_key in hold_sources
                    )
                    attrs.append(f'data-hold-keys="{html.escape(hold_desc)}"')
                    title_parts.append(f"Hold: {hold_desc}")
            if title_parts:
                attrs.append(f'title="{html.escape(" | ".join(title_parts))}"')
            attr_str = " ".join(attrs)
            keys.append(
                f'<div class="{class_attr}" {attr_str} '
                f'style="grid-column:{pos["x"] + 1};grid-row:{pos["y"] + 1};">{real_label}</div>'
            )
        switches_html = "<p>No layer-switch keys on this layer.</p>"
        if layer_switches:
            switches_html = "<ul>" + "".join(layer_switches) + "</ul>"
        hold_switches_html = "<p>No dedicated hold keys found for this layer.</p>"
        if hold_switches:
            hold_switches_html = "<ul>" + "".join(hold_switches) + "</ul>"
        if switch_switches:
            hold_switches_html += "<ul>" + "".join(switch_switches) + "</ul>"
        hidden_class = " active" if i == 0 else ""
        layer_sections.append(
            f'<section class="layer{hidden_class}" id="layer-{i}"><h2>{html.escape(layer["name"])}</h2>'
            f'<div class="board" style="--cols:{max_x};--rows:{max_y};">{"".join(keys)}</div>'
            f'<div class="layer-map"><h3>Layer activation map</h3>{switches_html}'
            f'<h3>Keys that hold this layer</h3>{hold_switches_html}</div></section>'
        )

    buttons = "".join(
        f'<button type="button" class="tab{" active" if i == 0 else ""}" data-layer="{i}">{html.escape(layer["name"])}</button>'
        for i, layer in enumerate(layers)
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
    body {{ font-family: system-ui, sans-serif; margin: 20px; background: #111; color: #eee; }}
    .controls {{ display: flex; gap: 16px; margin-bottom: 12px; align-items: center; flex-wrap: wrap; }}
    .controls label {{ display: inline-flex; gap: 6px; align-items: center; }}
    .tabs {{ display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }}
    .tab {{ border: 1px solid #444; background: #222; color: #ddd; padding: 6px 10px; cursor: pointer; border-radius: 6px; }}
    .tab.active {{ background: #3a78ff; border-color: #3a78ff; color: #fff; }}
    .layer {{ display: none; }}
    .layer.active {{ display: block; }}
    .board {{
      display: grid;
      grid-template-columns: repeat(var(--cols), minmax(46px, 1fr));
      grid-template-rows: repeat(var(--rows), 46px);
      gap: 6px;
      max-width: 860px;
    }}
    .key {{
      border: 1px solid #444;
      border-radius: 8px;
      background: #1d1d1d;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.75rem;
      padding: 2px;
      text-align: center;
      overflow: hidden;
    }}
    .key.transparent-key {{
      background: #3d3d3d;
      border-color: #666;
    }}
    .key .hold-mod {{
      font-weight: bold;
      color: #7ec8ff;
    }}
    .key.layer-key {{
      background: #4a2d0b;
      border-color: #f1a340;
      color: #ffd9a0;
    }}
    .key.hold-layer-key {{
      background: #103828;
      border-color: #3bd18d;
      color: #d7ffe9;
    }}
    .key.layer-key.hold-layer-key {{
      background: #394020;
      border-color: #e7c56e;
      color: #fff0c8;
    }}
    .layer-map {{
      margin-top: 12px;
      max-width: 860px;
      border: 1px solid #333;
      border-radius: 8px;
      background: #1a1a1a;
      padding: 10px 12px;
    }}
    .layer-map h3 {{ margin: 0 0 8px; font-size: 0.95rem; }}
    .layer-map p {{ margin: 0; color: #bbb; }}
    .layer-map ul {{ margin: 0; padding-left: 20px; }}
    .layer-map code {{ color: #8ed4ff; }}
  </style>
</head>
<body>
  <h1>{html.escape(title)}</h1>
  <div class="controls">
    <strong>Labels:</strong>
    <label><input type="radio" name="label-mode" value="real" checked> Real key names</label>
    <label><input type="radio" name="label-mode" value="alias"> QMK aliases</label>
  </div>
  <div class="tabs">{buttons}</div>
  {''.join(layer_sections)}
  <script>
    const tabs = document.querySelectorAll('.tab');
    const layers = document.querySelectorAll('.layer');
    const keyEls = document.querySelectorAll('.key');
    const modeRadios = document.querySelectorAll('input[name="label-mode"]');

    function setLabelMode(mode) {{
      keyEls.forEach(el => {{
        el.textContent = mode === 'alias' ? el.dataset.alias : el.dataset.real;
      }});
    }}

    tabs.forEach(tab => {{
      tab.addEventListener('click', () => {{
        tabs.forEach(t => t.classList.remove('active'));
        layers.forEach(l => l.classList.remove('active'));
        tab.classList.add('active');
        document.getElementById(`layer-${{tab.dataset.layer}}`).classList.add('active');
      }});
    }});

    modeRadios.forEach(radio => {{
      radio.addEventListener('change', () => setLabelMode(radio.value));
    }});

    setLabelMode('real');
  </script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--keymap",
        type=Path,
        default=None,
        help="Path to keymap source file (.c or .json). Auto-detected if omitted.",
    )
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).with_name("layout_layers.html")
    )
    args = parser.parse_args()

    source_path, keymap_source, keymap_json_path = resolve_keymap_source(
        Path(__file__).parent, args.keymap
    )
    parsed_layers = parse_layer_blocks(keymap_source)
    if not parsed_layers:
        raise SystemExit(
            f"No layers found in {source_path}. "
            "Use --keymap with a file that contains keymaps[][MATRIX_ROWS][MATRIX_COLS]."
        )

    keymap_json_data = read_json(keymap_json_path) if keymap_json_path else None
    layout_sources = candidate_layout_sources(source_path.parent, keymap_json_data)
    if not layout_sources:
        raise SystemExit("Could not find any keyboard.json to map physical key positions.")

    layer_macro_targets = parse_layer_key_macros(keymap_source)
    layer_names = {name for name, _, _ in parsed_layers}
    layers = []
    for layer_name, layout_name, body in parsed_layers:
        keys = split_keys(body)
        layout, layout_source = find_layout(layout_name, layout_sources)
        if len(keys) != len(layout):
            raise SystemExit(
                f"Layer {layer_name} has {len(keys)} keys, but {layout_name} in "
                f"{layout_source} expects {len(layout)}."
            )
        positions = [{"x": int(k["x"]), "y": int(k["y"])} for k in layout]
        key_targets: dict[str, str] = {}
        targets_by_index: list[str | None] = []
        for key in keys:
            layer_target = layer_target_for_key(key, layer_macro_targets, layer_names)
            if layer_target:
                key_targets[key] = layer_target
                targets_by_index.append(layer_target)
            else:
                targets_by_index.append(None)
        layers.append(
            {
                "name": layer_name,
                "keys": keys,
                "positions": positions,
                "targets": key_targets,
                "targets_by_index": targets_by_index,
            }
        )

    title = resolve_title(keymap_json_data, layout_sources)
    args.output.write_text(build_html(layers, title), encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
