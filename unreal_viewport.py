"""Unreal IN Houdini 1.0.0 | Rahul Girish. One automatic viewport policy."""
import math
import os
import time
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdRender

_KEY = "interactive_viewport_100"
_active = None
_last = None
_since = 0
_poll = 0
_check = 0
_dlss = False
_rr = False
_reason = "Waiting for Unreal"

_drag = False
_IDLE_DELAY = 2.5

def dragging(hou, vp):
    # Hold navigation through pauses inside an orbit. Never intercept input
    # or edit a scene camera. Ignore clicks in the parameter editor.
    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import Qt
        if not QApplication.mouseButtons() & (Qt.LeftButton | Qt.MiddleButton | Qt.RightButton):
            return False
        tab = hou.ui.paneTabUnderCursor()
        return _drag or (tab is not None and tab.type() == hou.paneTabType.SceneViewer
                         and tab.curViewport() == vp)
    except (ImportError, AttributeError, RuntimeError):
        return False

def motion_state(now, pose, pressed, playing, gap):
    global _last, _since, _drag
    changed = pose != _last
    if changed or playing or pressed or _drag or (gap > .8 and now-gap-_since < _IDLE_DELAY):
        _since = now
    _last = pose
    _drag = pressed
    return now - _since >= _IDLE_DELAY

def trace(state):
    # One line per change, no camera transforms or per-frame I/O.
    try:
        import hdue_houdini as hd
        folder = hd.log_directory()
        folder.mkdir(exist_ok=True, parents=True)
        with (folder/"auto4k.log").open("a",encoding="utf8") as f:
            mode = "off" if not state else "idle" if state[0] else "moving"
            f.write(f"{time.monotonic():.3f} {mode} dlss={bool(state and state[1])} rr={bool(state and state[0] and state[1] and state[2])}\n")
    except Exception:
        pass

def apply(stage, state, frame):
    if not state:
        return
    idle, dlss, rr = state
    path = stage.GetMetadata("renderSettingsPrimPath")
    prim = stage.GetPrimAtPath(path) if path else None
    if not prim or not prim.IsA(UsdRender.Settings):
        return
    mode = prim.GetAttribute("unreal:renderMode")
    if mode and mode.Get(frame) not in (None, "realtime"):
        return
    targets = [prim]
    for path in prim.GetRelationship("products").GetForwardedTargets():
        product = stage.GetPrimAtPath(path)
        if product and product.IsA(UsdRender.Product) and product.GetAttribute("resolution").HasAuthoredValueOpinion():
            targets.append(product)
    for target in targets:
        attr = target.GetAttribute("resolution")
        size = attr.Get(frame)
        if not size or min(size) < 1:
            continue
        scale = min(1., (4096 if idle else 1500) / max(size))
        if idle:
            scale = min(scale, math.sqrt(9437184 / (size[0]*size[1])))
        attr.Set(Gf.Vec2i(*(max(1,round(x*scale)) for x in size)))
    t = Sdf.ValueTypeNames
    warm = prim.GetAttribute("unreal:warmupFrames")
    frames = (warm.Get(frame) if warm else None) or 8
    prim.CreateAttribute("unreal:warmupFrames",t.Int).Set(max(1,min(8,frames)) if idle else 8)
    values = [
        ("HdUE:InteractiveResolution", t.Bool, False),
        ("AntiAliasingMethod", t.Int, 4),
        ("ScreenPercentage", t.Float, 66.67 if idle else 50.),
        ("NGX:DLSS:Enable", t.Bool, dlss),
        ("HdUE:DLSS:RayReconstruction", t.Bool, bool(dlss and rr and idle))]
    if not idle:
        values.extend([("RayTracing:Shadows", t.Bool, False),("Shadow:Virtual:Enable", t.Bool, True)])
    for key,typ,value in values:
        prim.CreateAttribute("unreal:cvar:r:"+key,typ).Set(value)

def cook(node):
    import hou
    state = node.cachedUserData(_KEY) if hou.isUIAvailable() else None
    if state:
        apply(node.editableStage(), state, Usd.TimeCode(hou.frame()))

def capabilities():
    import hdue_houdini as hd
    host = getattr(hd,"_host",None)
    if not host or not host.running or host.runtime.status().state != 2:
        return False,False,"Waiting for Unreal"
    folder = Path(os.environ["HDUE"])/"runtime/Windows/HdUEBackend/Plugins/DLSS/Binaries/ThirdParty/Win64"
    if not (folder/"nvngx_dlss.dll").is_file():
        return False,False,"TSR (no NGX runtime)"
    from material_api import MaterialApi
    reason = MaterialApi(host.runtime).renderer_info()["dlss_unavailable"]
    if reason:
        return False,False,"TSR: "+str(reason)
    rr = (folder/"nvngx_dlssd.dll").is_file()
    return True,rr,"DLSS + RR requested when idle" if rr else "DLSS only (no RR library)"

def update(node,state):
    if node is not None and node.cachedUserData(_KEY)!=state:
        if state is None:
            node.destroyCachedUserData(_KEY,False)
        else:
            node.setCachedUserData(_KEY,state)
        node.invalidateOutput()
        trace(state)

def current(hou):
    for viewer in hou.ui.paneTabs():
        if viewer.type()!=hou.paneTabType.SceneViewer or not viewer.isCurrentTab():
            continue
        net = viewer.pwd()
        if net.childTypeCategory()!=hou.lopNodeTypeCategory():
            continue
        if viewer.currentHydraRenderer() not in ("Unreal Engine","HdUnrealEngine"):
            continue
        node = net.displayNode()
        if node and node.type().name().startswith("hdue::hduerendersettings::") and not node.isBypassed():
            inner = node.node("interactive_viewport")
            if inner:
                return inner,viewer.curViewport()
    return None,None

def tick():
    import hou
    global _active,_last,_since,_drag,_poll,_check,_dlss,_rr,_reason
    if hou.hipFile.isShuttingDown() or hou.hipFile.isLoadingHipFile():
        return
    now = time.monotonic()
    if now-_poll < (1/90 if _active is not None else .25):
        return
    gap = now-_poll
    _poll = now
    try:
        node,vp = current(hou)
        if node!=_active:
            old,_active = _active,node
            _last = None
            _drag = False
            _since = now
            _check = 0
            if old is not None:
                try:
                    update(old,None)
                except hou.ObjectWasDeleted:
                    pass
        if node is None:
            return
        if now>=_check:
            _check = now+2
            try:
                _dlss,_rr,_reason = capabilities()
            except Exception as exc:
                _dlss,_rr,_reason = False,False,"TSR: "+str(exc)
        cam = vp.defaultCamera()
        pose = (vp.cameraPath(),hou.frame(),tuple(round(x,6) for x in
            (tuple(vp.viewTransform().asTuple())+(cam.focalLength(),cam.orthoWidth())+
             tuple(cam.windowOffset())+tuple(cam.windowSize()))))
        idle = motion_state(now, pose, dragging(hou,vp), hou.playbar.isPlaying(), gap)
        # One quality controller for both camera types. Avoid extra recooks
        # during drag if the runtime becomes ready or a probe fails transiently.
        previous = node.cachedUserData(_KEY)
        if previous and not idle and not previous[0]:
            return
        update(node,(idle,_dlss,_rr))
    except hou.ObjectWasDeleted:
        _active = None
    except Exception as exc:
        _reason = "Viewport monitor: "+str(exc)
        _poll = now+1

def diagnostics():
    import hou
    state = _active.cachedUserData(_KEY) if _active is not None else None
    status = ("Auto 4K | Idle" if state[0] else "Auto 4K | Moving (1500 px max)") if state else "Display Unreal IN Houdini Render Settings in an Unreal viewport"
    hou.ui.displayMessage("Unreal IN Houdini 1.0.0 | Rahul Girish\n"+status+"\n"+_reason,title="Unreal IN Houdini")
