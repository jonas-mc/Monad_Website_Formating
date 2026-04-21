"""
Format Logseq export for Monad website upload

Order of operations:
1. Access/validate the exported graph folder
2. Replace selected graphics assets
3. Replace custom.css and custom.js with user-provided files
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


###
# validate and return the Logseq export folder path
###
def access_export_folder(export_folder: Path) -> Path:
    resolved = export_folder.expanduser().resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Export folder does not exist: {resolved}")
    if not resolved.is_dir():
        raise NotADirectoryError(f"Export path is not a directory: {resolved}")
    return resolved

#open a GUI folder picker and return the selected export folder
def prompt_for_export_folder() -> Path:
    
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        if sys.platform == "darwin":
            # Fallback for Python builds without Tk support on macOS.
            script = (
                'POSIX path of (choose folder with prompt "Select Logseq public-pages export folder")'
            )
            result = subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0:
                selected = result.stdout.strip()
                if selected:
                    return Path(selected)
                raise ValueError("No export folder selected.")
            raise RuntimeError(
                "Interactive folder picker failed. "
                "Please use --export-folder '/path/to/export'."
            )

        raise RuntimeError(
            "Interactive folder picker is unavailable. "
            "Please use --export-folder '/path/to/export'."
        )

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    selected = filedialog.askdirectory(title="Select Logseq public-pages export folder")
    root.destroy()

    if not selected:
        raise ValueError("No export folder selected.")

    return Path(selected)


def replace_graphics(export_folder: Path, replacements: list[tuple[Path, str]]) -> None:
    """
    Replace graphics in the export folder

    `replacements` maps:
    - key: source graphic file path on your machine
    - value: target file path relative to export_folder

    """
    for source_path, target_relative_str in replacements:
        source = source_path.expanduser().resolve()
        target = (export_folder / target_relative_str).resolve()

        if not source.exists() or not source.is_file():
            raise FileNotFoundError(f"Graphic source file not found: {source}")

        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        print(f"Replaced graphic: {target_relative_str}")


###
# build default graphics replacements for known Logseq export paths
###
def build_default_graphics_replacements(graphics_folder: Path) -> list[tuple[Path, str]]:
    return [
        (graphics_folder / "logseq_big_sur.png", "static/icons/logseq_big_sur.png"),
        (graphics_folder / "logseq.png", "static/icons/logseq.png"),
        # Reuse base icon files for canary targets unless overridden.
        (graphics_folder / "logseq_big_sur.png", "static/icons/canary/logseq_big_sur.png"),
        (graphics_folder / "logseq.png", "static/icons/canary/logseq.png"),
        (graphics_folder / "logo.png", "static/img/logo.png"),
    ]


###
# replace custom.css and custom.js in the export folder
###
def replace_custom_files(export_folder: Path, css_source: Path, js_source: Path) -> None:
    css_source = css_source.expanduser().resolve()
    js_source = js_source.expanduser().resolve()

    if not css_source.exists() or not css_source.is_file():
        raise FileNotFoundError(f"CSS file not found: {css_source}")
    if not js_source.exists() or not js_source.is_file():
        raise FileNotFoundError(f"JS file not found: {js_source}")

    # Logseq public-pages exports typically use these locations
    preferred_css_target = export_folder / "static" / "css" / "custom.css"
    preferred_js_target = export_folder / "static" / "js" / "custom.js"

    # Fallback support for layouts that store custom files at export root
    fallback_css_target = export_folder / "custom.css"
    fallback_js_target = export_folder / "custom.js"

    css_target = (
        preferred_css_target if preferred_css_target.parent.exists() else fallback_css_target
    )
    js_target = preferred_js_target if preferred_js_target.parent.exists() else fallback_js_target

    css_target.parent.mkdir(parents=True, exist_ok=True)
    js_target.parent.mkdir(parents=True, exist_ok=True)

    shutil.copy2(css_source, css_target)
    shutil.copy2(js_source, js_target)
    print(f"Replaced custom.css -> {css_target.relative_to(export_folder)}")
    print(f"Replaced custom.js -> {js_target.relative_to(export_folder)}")


def parse_args() -> argparse.Namespace:
    script_dir = Path(__file__).resolve().parent
    default_custom_css = (
        script_dir / "Custom" / "custom.css"
        if (script_dir / "Custom" / "custom.css").is_file()
        else (script_dir / "custom.css")
    )
    default_custom_js = (
        script_dir / "Custom" / "custom.js"
        if (script_dir / "Custom" / "custom.js").is_file()
        else (script_dir / "custom.js")
    )
    default_graphics_folder = (
        script_dir / "Graphics"
        if (script_dir / "Graphics").is_dir()
        else (script_dir / "graphics")
    )
    parser = argparse.ArgumentParser(
        description="Format a Logseq public-pages export for website upload."
    )
    parser.add_argument(
        "--export-folder",
        help="Path to the Logseq exported 'public pages' folder. If omitted, a folder picker opens.",
    )
    parser.add_argument(
        "--custom-css",
        default=str(default_custom_css),
        help="Path to your replacement custom.css file (default: ./Custom/custom.css if present, else ./custom.css).",
    )
    parser.add_argument(
        "--custom-js",
        default=str(default_custom_js),
        help="Path to your replacement custom.js file (default: ./Custom/custom.js if present, else ./custom.js).",
    )
    parser.add_argument(
        "--graphics-folder",
        default=str(default_graphics_folder),
        help="Folder containing replacement images (default: ./Graphics if present, else ./graphics).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    script_dir = Path(__file__).resolve().parent
    if args.export_folder:
        export_folder = access_export_folder(Path(args.export_folder))
    else:
        export_folder = access_export_folder(prompt_for_export_folder())
        print(f"Selected export folder: {export_folder}")
    graphics_folder = Path(args.graphics_folder).expanduser().resolve()

    graphics_replacements = build_default_graphics_replacements(graphics_folder)

    if graphics_folder == (script_dir / "Graphics").resolve():
        print("Using default graphics folder: ./Graphics")
    elif graphics_folder == (script_dir / "graphics").resolve():
        print("Using default graphics folder: ./graphics")
    if Path(args.custom_css).expanduser().resolve() == (script_dir / "Custom" / "custom.css").resolve():
        print("Using default custom css file: ./Custom/custom.css")
    if Path(args.custom_js).expanduser().resolve() == (script_dir / "Custom" / "custom.js").resolve():
        print("Using default custom js file: ./Custom/custom.js")

    replace_graphics(export_folder, graphics_replacements)
    replace_custom_files(export_folder, Path(args.custom_css), Path(args.custom_js))

    print("Logseq export formatting complete.")


if __name__ == "__main__":
    main()