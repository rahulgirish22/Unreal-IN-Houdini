"""Install a private copy. Original hdUE package remains untouched."""
from pathlib import Path
import os, shutil, json, sys, subprocess, tempfile

HERE=Path(__file__).resolve().parent
def validate(base):
    cfg=json.loads((base/'runtime.json').read_text(encoding='utf-8-sig'))
    if cfg.get('hdue_version','').lstrip('v')!='0.7.1' or cfg.get('houdini_build') not in ('22.0.508','22.0.368') or cfg.get('ue_version')!='5.8.4':
        raise ValueError('Expected hdUE 0.7.1 for Houdini 22.0.508.')
    for name in [cfg['backend_dll'],cfg['runtime_project'],'plugin/Release/hdUE_Houdini22.dll']:
        f=(base/name).resolve()
        if not f.is_relative_to(base) or not f.is_file():
            raise ValueError('Missing or external dependency: '+name)
def install(base,dest):
    base=base.resolve()
    dest=dest.resolve()
    validate(base)
    if dest.exists() or dest.is_relative_to(base) or dest.is_relative_to(HERE):
        raise ValueError('Choose a new installation folder outside the package.')
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent,prefix='ra-install-') as tmp:
        out=Path(tmp)/'Unreal IN Houdini'
        out.mkdir()
        for name in ['runtime','plugin','houdini','scripts','licenses','runtime.json','LICENSE','LICENSE-PACKAGE.txt','THIRD_PARTY_NOTICES.md']:
            src=base/name
            if src.is_dir():
                shutil.copytree(src,out/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc','Saved','*.log','*.bak'))
            elif src.is_file():
                shutil.copy2(src,out/name)
        if not (out/'houdini').exists():
            shutil.copytree(base/'integrations/houdini',out/'houdini')
        apply(out)
        validate(out)
        out.rename(dest)
    print('Installed at',dest)

def apply(out):
    h=out/'houdini'
    py=h/'python3.13libs'
    if not (py/'hdue_houdini.py').is_file():
        raise ValueError('Missing Houdini 22 integration.')
    for name in ('Register_Houdini.cmd','register_package.py','make_settings.py','Launch_Unreal_IN_Houdini.cmd','README.md','LICENSE'):
        shutil.copyfile(HERE/name,out/name)
    for name in ('unreal_viewport.py','materials_check.py','uiready.py'):
        shutil.copyfile(HERE/name,py/name)
    for name in ('MainMenuCommon.xml','UsdRenderers.json'):
        shutil.copyfile(HERE/name,h/name)
    shutil.copyfile(HERE/'HdUnrealEngine_Global.ds',h/'soho/parameters/HdUnrealEngine_Global.ds')
    shutil.copyfile(HERE/'aov_table.h',out/'aov_table.h')
    (h/'otls/hdue_rendersettings.hda').unlink(missing_ok=True)
    for name in ('ra_presets','ra_controls','ra_navigation','ra_preview','ra_auto_stage','ra_auto','ra_materials','viewport'):
        (py/(name+'.py')).unlink(missing_ok=True)
    from interface import update_labels
    update_labels(h)
    f=py/'hdue_menu.py'
    text=f.read_text(encoding='utf8')
    if text.rstrip().endswith('ra_controls.action(key)'):
        f.write_text(text.split('def ra_action(key):')[0],encoding='utf8')
    f=py/'hdue_houdini.py'
    text=f.read_text(encoding='utf8').replace('    def poll():\n        if _hdue_selected','    def poll():\n        if hou.hipFile.isLoadingHipFile() or hou.hipFile.isShuttingDown():\n            return\n        if _hdue_selected')
    f.write_text(text,encoding='utf8')

if __name__=='__main__':
    base=Path(sys.argv[1] if len(sys.argv)>1 else input('Path to extracted hdUE folder containing runtime.json: ').strip().strip('"'))
    dest=Path(os.environ['LOCALAPPDATA'])/'Unreal IN Houdini'/'1.0.0'
    install(base,dest)
    print('For normal startup run',dest/'Register_Houdini.cmd')
    subprocess.run(['explorer.exe',str(dest)],check=False)
