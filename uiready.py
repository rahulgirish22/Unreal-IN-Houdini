import os

if os.environ.get("HDUE_HOUDINI_ENABLE") == "1":
    import hdefereval
    import hdue_houdini

    hdefereval.execute_deferred(hdue_houdini.start_when_selected)

    import hou
    import unreal_viewport
    if not getattr(unreal_viewport,'registered',False):
        hou.ui.addEventLoopCallback(unreal_viewport.tick)
        unreal_viewport.registered=True
