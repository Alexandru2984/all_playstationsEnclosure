"""Render camera scenes from the editable Blender file."""
import argparse
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--samples", type=int)
    parser.add_argument("views", nargs="*", help="Scene numbers or exact scene names")
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    opts = parser.parse_args(argv)
    scenes = sorted((s for s in bpy.data.scenes if s.name[:2].isdigit() and s.name[:2] != "00"),
                    key=lambda s: s.name)
    if opts.views:
        scenes = [s for s in scenes if s.name in opts.views or s.name[:2] in opts.views]
    if not scenes:
        parser.error("No camera scenes matched")
    output = ROOT/"renders"
    if opts.preview:
        output /= "previews"
    output.mkdir(parents=True,exist_ok=True)
    for scene in scenes:
        bpy.context.window.scene = scene
        scene.render.filepath = str(output/(scene.name+".png"))
        if opts.preview:
            scene.render.resolution_percentage = 34
        scene.cycles.samples = opts.samples or (4 if opts.preview else 12)
        bpy.ops.render.render(write_still=True,scene=scene.name)
        print(f"Rendered {scene.name} at {scene.render.resolution_percentage}% to {scene.render.filepath}",flush=True)


if __name__ == "__main__":
    main()
