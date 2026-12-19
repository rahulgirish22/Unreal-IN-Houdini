"""On-demand USD checks. Never author changes to the inspected stage."""
from collections import Counter
from pxr import UsdShade, Sdf

def report(stage):
    if stage is None:
        raise ValueError('The upstream stage did not cook.')
    models=Counter()
    issues=[]
    count=displaced=absolute=0
    fallback=0
    visited=set()
    def walk(port):
        nonlocal absolute
        links,broken=port.GetConnectedSources()
        for path in broken:
            issues.append('Broken shader link: '+str(path))
        for link in links:
            shader=link.source
            path=shader.GetPath()
            if path in visited:
                continue
            visited.add(path)
            for inp in shader.GetInputs():
                if inp.GetTypeName()==Sdf.ValueTypeNames.Asset:
                    asset=inp.Get()
                    if asset and asset.path and (asset.path.startswith(('/', chr(92))) or asset.path[1:3] in (':/', ':'+chr(92))):
                        absolute+=1
                    if asset and asset.path and not asset.resolvedPath and not any(mark in asset.path for mark in ('<UDIM>','op:','<UVTILE>')):
                        issues.append('Unresolved texture: '+str(path)+' / '+asset.path)
                walk(inp)
            if shader.GetPrim().IsA(UsdShade.NodeGraph):
                for out in shader.GetOutputs():
                    walk(out)
    for prim in stage.Traverse():
        if not prim.IsA(UsdShade.Material):
            continue
        count+=1
        mat=UsdShade.Material(prim)
        surface=set()
        for port in mat.GetSurfaceOutputs():
            for link in port.GetConnectedSources()[0]:
                sid=UsdShade.Shader(link.source.GetPrim()).GetIdAttr().Get()
                surface.add({'ND_open_pbr_surface_surfaceshader':'OpenPBR',
                             'ND_standard_surface_surfaceshader':'Standard Surface',
                             'UsdPreviewSurface':'USD Preview'}.get(sid,sid or 'Graph / custom'))
            walk(port)
        if not surface:
            issues.append('No connected surface: '+str(prim.GetPath()))
        if surface.intersection(('OpenPBR','Standard Surface')) and 'USD Preview' in surface:
            fallback+=1
        models.update(surface)
        ports=[p for p in mat.GetDisplacementOutputs() if p.HasConnectedSource()]
        # USD Preview Surface uses an input rather than a material displacement terminal.
        preview_height=False
        for port in mat.GetSurfaceOutputs():
            for link in port.GetConnectedSources()[0]:
                shader=UsdShade.Shader(link.source.GetPrim())
                if shader and shader.GetIdAttr().Get()=='UsdPreviewSurface':
                    height=shader.GetInput('displacement')
                    if height and (height.HasConnectedSource() or height.Get()):
                        preview_height=True
        displaced+=bool(ports) or preview_height
        for p in ports:
            walk(p)
    return '\n'.join([f'{count} materials | {displaced} with displacement',
        ', '.join(f'{name}: {n}' for name,n in sorted(models.items())),
        f'{fallback} MaterialX materials with USD Preview fallback | {absolute} absolute asset paths to check before moving',
        f'{len(issues)} items to review (first 12 shown).',
        *issues[:12], 'Checks upstream surface and displacement networks at default time. UDIM and op: paths skipped.'])

def inspect_scene():
    import hou
    nodes=hou.selectedNodes()
    if len(nodes)!=1 or nodes[0].type().category()!=hou.lopNodeTypeCategory():
        hou.ui.displayMessage("Select one Solaris LOP to inspect.")
        return
    hou.ui.displayMessage(report(nodes[0].stage()),title="Unreal IN Houdini | Materials")
