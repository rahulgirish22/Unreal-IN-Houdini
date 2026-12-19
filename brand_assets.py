"""Run with hython. Preserve serialized operator names and scripting identifiers."""
from pathlib import Path
import re
import shutil
import tempfile
import hou

ROOT = Path(__file__).resolve().parent
BRAND = "Unreal IN Houdini"

def label(s):
    return re.sub(r"\bhdUE\b", BRAND, s)

def shelf(s):
    return re.sub(r'<toolSubmenu>[^<]*|label="[^"]*"', lambda m: label(m.group()), s)

def edit(d, verify=False):
    changes = []
    title = label(d.description())
    if title != d.description():
        changes.append((d.setDescription, title))
    for key, fn in (("Tools.shelf", shelf), ("Help", lambda s: re.sub(
            r"(?m)^= hdUE\b", "= " + BRAND, s))):
        section = d.sections().get(key)
        if section:
            old = section.contents()
            if fn(old) != old:
                changes.append((section.setContents, fn(old)))
    if verify and changes:
        raise RuntimeError("Incomplete label update for " + d.nodeTypeName())
    for setter, value in changes:
        setter(value)
    return bool(changes)

def main():
    marker = ROOT / "Generated/labels-v1.ok"
    marker.parent.mkdir(exist_ok=True)
    marker.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(dir=marker.parent) as temp:
        pending = []
        for path in sorted((ROOT/"houdini/otls").glob("hdue_*.hda")):
            copy = Path(temp) / path.name
            shutil.copyfile(path, copy)
            defs = hou.hda.definitionsInFile(str(copy))
            ids = sorted(d.nodeTypeName() for d in defs)
            if not ids:
                raise ValueError(path)
            changed = [edit(d) for d in defs]
            check = hou.hda.definitionsInFile(str(copy))
            if sorted(d.nodeTypeName() for d in check) != ids:
                raise ValueError(path)
            for d in check:
                edit(d, True)
            if any(changed):
                pending.append((copy, path))
            print(path.name, len(ids), "definitions checked", flush=True)
        for copy, path in pending:
            copy.replace(path)
    marker.write_text(BRAND, encoding="utf8")

if __name__ == "__main__":
    main()
