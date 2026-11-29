#!/usr/bin/env python3
"""Automatically add new Django apps to .importlinter."""
import logging
import re
from pathlib import Path

logger = logging.getLogger("importlinter_add_apps")

IMPORTLINTER_TEMPLATE = """[importlinter]
root_package = {{cookiecutter.project_slug}}

[importlinter:layers]
name = Satellite app layers (higher layers may import lower layers)
type = layers
layers =
"""


def extract_apps_from_settings():
    """Extract all Django apps from settings/base.py."""
    settings_path = Path("config/settings/base.py")
    if not settings_path.exists():
        raise FileNotFoundError("config/settings/base.py not found")

    apps = []
    with open(settings_path) as f:
        in_local_apps = False
        in_installed_apps = False
        for line in f:
            line = line.strip()
            if line.startswith("LOCAL_APPS = ["):
                in_local_apps = True
                continue
            if line.startswith("INSTALLED_APPS = ["):
                in_installed_apps = True
                continue
            if in_local_apps or in_installed_apps:
                if line == "]":
                    in_local_apps = False
                    in_installed_apps = False
                    continue
                # Extract app names
                matches = re.findall(r'"([^"]+)"', line)
                apps.extend(matches)
                matches = re.findall(r"'([^']+)'", line)
                apps.extend(matches)
    return apps


def extract_existing_layers(importlinter_path):
    """Extract existing layers (module paths) from the [importlinter:layers] contract."""
    existing_layers = set()
    if not importlinter_path.exists():
        return existing_layers
    with open(importlinter_path) as f:
        in_layers_list = False
        for line in f:
            stripped = line.strip()
            if stripped.startswith("[") and stripped.endswith("]"):
                in_layers_list = False
                continue
            if stripped == "layers =":
                in_layers_list = True
                continue
            if in_layers_list and stripped:
                existing_layers.add(stripped)
    return existing_layers


def main():
    """Main function: Add missing apps to .importlinter."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    apps = extract_apps_from_settings()
    importlinter_path = Path(".importlinter")
    existing_layers = extract_existing_layers(importlinter_path)

    new_layers = []
    for app in apps:
        # Skip third-party packages
        if app.startswith("django") or app.startswith("allauth") or app.startswith("crispy"):
            continue

        # Check if layer already exists
        if app not in existing_layers:
            new_layers.append(app)
            existing_layers.add(app)

    if new_layers:
        # Create .importlinter if missing
        if not importlinter_path.exists():
            with open(importlinter_path, "w") as f:
                f.write(IMPORTLINTER_TEMPLATE)

        # Append new layers to the layers list (as lowest layers)
        with open(importlinter_path, "a") as f:
            for layer in new_layers:
                f.write(f"    {layer}\n")

        logger.info("Added the following layers to .importlinter:")
        for layer in new_layers:
            logger.info("  %s", layer)
    else:
        logger.info("All apps are already registered in .importlinter.")


if __name__ == "__main__":
    main()
