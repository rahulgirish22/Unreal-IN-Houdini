"""Register the installed folder using SideFX Houdini packages, with rollback."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
NAME = "Unreal_IN_Houdini.json"
HFS = Path(os.environ.get("UNREAL_IN_HOUDINI_HFS") or
           r"C:\Program Files\Side Effects Software\Houdini 22.0.508")
LOG = ROOT / "registration.log"
HDA = ROOT / "houdini/otls/hdue_rendersettings.hda"

def package(root, directory):
    try:
        path = "$HOUDINI_PACKAGE_PATH/" + Path(os.path.relpath(root, directory)).as_posix()
    except ValueError:
        path = root.as_posix()
    flags = ("FUSED_OCIO","FAST_TRANSFER","SHARED_TRANSFER","HOLD_FRAME")
    return {
        "enable": "houdini_version >= '22.0.508' and houdini_version < '22.1.0' and houdini_os == 'windows'",
        "load_package_once": True,
        "env": [
            {"HDUE":path}, {"HDUE_VERSION":"v0.7.1"},
            {"HDUE_HOUDINI_ENABLE":"1"}, {"HDUE_RUNTIME_CONFIG":"$HDUE/runtime.json"},
            {"PXR_PLUGINPATH_NAME":{"value":"$HDUE/plugin/resources","method":"append"}},
            *[{prefix+key:"1"} for prefix in ("UIH_", "RAHDUE_") for key in flags]
        ],
        "hpath":"$HDUE/houdini"
    }

def run(args, env):
    result=subprocess.run([str(HFS/"bin/hython.exe"),*args],cwd=ROOT,env=env,
                          stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
    text=result.stdout.decode("utf-8",errors="replace")
    print(text,flush=True)
    if result.returncode:
        raise RuntimeError("Houdini check failed (exit %s)" % result.returncode)
    return text

def swap(directory, verify):
    directory.mkdir(parents=True,exist_ok=True)
    target=directory/NAME
    candidates=[p for p in directory.iterdir() if p.name.lower() in ("hdue.json","rahdue.json",NAME.lower())]
    for p in candidates:
        data=json.loads(p.read_text(encoding="utf-8-sig"))
        if "HDUE_RUNTIME_CONFIG" not in str(data):
            raise RuntimeError("Unrecognized package, left unchanged: "+str(p))
    backed=[]
    installed=False
    with tempfile.TemporaryDirectory(dir=directory,prefix="uih-") as d:
        temp=Path(d)/"pending.tmp"
        temp.write_text(json.dumps(package(ROOT,directory),indent=2),encoding="utf8")
        try:
            for old in candidates:
                backup=old.with_name(old.name+"."+str(time.time_ns())+".disabled")
                old.rename(backup)
                backed.append((old,backup))
                print("Backup:",backup,flush=True)
            temp.rename(target)
            installed=True
            verify()
        except BaseException:
            if installed:
                target.unlink()
            for old,backup in reversed(backed):
                backup.rename(old)
            raise
    print("Registered",target,flush=True)

def main():
    for rel in ("runtime.json","plugin/Release/hdUE_Houdini22.dll","plugin/resources/plugInfo.json",
                "houdini/UsdRenderers.json","houdini/python3.13libs/unreal_viewport.py","make_settings.py"):
        if not (ROOT/rel).is_file():
            raise RuntimeError("Run registration from the complete installed folder. Missing "+rel)
    cfg=json.loads((ROOT/"runtime.json").read_text(encoding="utf-8-sig"))
    for key in ("backend_dll","runtime_project"):
        if not (ROOT/cfg[key]).is_file():
            raise RuntimeError("Missing "+cfg[key])
    env=dict(os.environ,HFS=str(HFS),PYTHONDONTWRITEBYTECODE="1",PYTHONIOENCODING="utf-8")
    env["PATH"]=str(HFS/"bin")+os.pathsep+env["PATH"]
    for key in ("HDUE","HDUE_RUNTIME_CONFIG","HDUE_HOUDINI_ENABLE","HDUE_VERSION","HOUDINI_PACKAGE_SKIPLIST"):
        env.pop(key,None)
    build=dict(env,HOUDINI_PACKAGE_SKIPLIST="hdUE,RAhdUE,Unreal_IN_Houdini",HDUE=str(ROOT),
        HDUE_RUNTIME_CONFIG=str(ROOT/"runtime.json"),HDUE_HOUDINI_ENABLE="1",HDUE_VERSION="v0.7.1",
        HOUDINI_PATH=str(ROOT/"houdini")+";&",PYTHONPATH="",
        PXR_PLUGINPATH_NAME=";".join(str(p) for p in (HFS/"bin/usd_plugins",HFS/"houdini/dso/usd_plugins",ROOT/"plugin/resources")))
    print("Finding Houdini preferences...",flush=True)
    out=run(["-c","import hou; print('UIH_PREF='+hou.getenv('HOUDINI_USER_PREF_DIR'))"],build)
    prefs=Path(next(l.split("=",1)[1] for l in out.splitlines() if l.startswith("UIH_PREF=")))
    if not prefs.is_absolute() or not prefs.is_dir():
        raise ValueError("Houdini did not report a valid preferences directory")
    print("Preparing Render Settings...",flush=True)
    if not HDA.exists():
        run([str(ROOT/"make_settings.py")],build)
        (ROOT/"Generated"/HDA.name).replace(HDA)
    run([str(ROOT/"brand_assets.py")],build)
    def verify():
        print("Checking a normal Houdini startup...",flush=True)
        out=run(["-c",CHECK],env)
        if "UIH_VERIFIED" not in out:
            raise RuntimeError("Package verification failed")
    swap(prefs.resolve()/"packages",verify)

CHECK = """
import hou
from pathlib import Path
from pxr import Plug
root=Path.cwd().resolve()
assert Path(hou.getenv('HDUE_RUNTIME_CONFIG')).resolve()==root/'runtime.json',hou.getenv('HDUE_RUNTIME_CONFIG')
assert hou.getenv('HDUE_HOUDINI_ENABLE')=='1'
import unreal_viewport
assert Path(unreal_viewport.__file__).resolve().is_relative_to(root)
plugin=Plug.Registry().GetPluginWithName('hdUEHoudini22')
assert plugin and Path(plugin.path).resolve()==root/'plugin/Release/hdUE_Houdini22.dll',plugin
kind=hou.lopNodeTypeCategory().nodeTypes()['hdue::hduerendersettings::1.0']
assert Path(kind.definition().libraryFilePath()).resolve()==root/'houdini/otls/hdue_rendersettings.hda'
assert kind.description()=='Unreal IN Houdini Render Settings',kind.description()
for k in hou.lopNodeTypeCategory().nodeTypes().values():
    if k.name().startswith("hdue::") and k.definition() and Path(k.definition().libraryFilePath()).resolve().parent==root/"houdini/otls":
        print(k.name(), k.description())
        assert "hdUE" not in k.description()
print('UIH_VERIFIED',hou.applicationVersionString(),kind.description(),plugin.path)
"""
if __name__=="__main__":
    import traceback
    with LOG.open("w",encoding="utf8") as log:
        sys.stdout=log
        try:
            main()
        except Exception:
            traceback.print_exc(file=log)
            sys.exit(1)
        finally:
            sys.stdout=sys.__stdout__
