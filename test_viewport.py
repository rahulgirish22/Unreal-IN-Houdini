"""Run with hython from this directory. No GUI or Unreal runtime required."""
import unittest
from unittest.mock import Mock, patch
import sys
from pxr import Usd, UsdGeom, UsdRender, Gf
import unreal_viewport as v


class TestViewport(unittest.TestCase):
    def test_camera_motion_and_stop(self):
        node, vp, hou = Mock(), Mock(), Mock()
        hou.hipFile.isLoadingHipFile.return_value = False
        hou.hipFile.isShuttingDown.return_value = False
        state = {}
        node.cachedUserData.side_effect = state.get
        node.setCachedUserData.side_effect = state.__setitem__
        with patch.dict(sys.modules, hou=hou), patch.multiple(
                v, _active=None, _poll=0, _check=0, _last=None, _since=0,
                _dlss=False, _rr=False, _reason="", current=lambda _: (node, vp),
                capabilities=lambda: (True, True, "ready")):
            for t, path in [(1, "/cameras/camera1"), (1.1, "/cameras/camera1"),
                            (4, "/cameras/camera1"), (6, "/cameras/camera2")]:
                vp.cameraPath.return_value = path
                with patch.object(v.time, "monotonic", return_value=t):
                    v.tick()
                self.assertEqual(state[v._KEY], ("camera", True, True))
            node.invalidateOutput.assert_called_once()
            for path in ("", "/__HoudiniFreeCamera__"):
                vp.cameraPath.return_value = path
                self.assertFalse(v.scene_camera(vp))

    def test_camera_and_product(self):
        for quality, size in [("camera", (3840,2160)), (False, (1500,844)), (True, (3840,2160))]:
            s = Usd.Stage.CreateInMemory()
            settings = UsdRender.Settings.Define(s, "/Render/Settings")
            product = UsdRender.Product.Define(s, "/Render/Product")
            settings.CreateProductsRel().SetTargets([product.GetPath()])
            s.SetMetadata("renderSettingsPrimPath", str(settings.GetPath()))
            cam = UsdGeom.Camera.Define(s, "/cameras/camera1")
            move = cam.AddTranslateOp()
            move.Set(Gf.Vec3d(10, 2, 3))
            for obj in (settings, product):
                obj.CreateResolutionAttr().Set(Gf.Vec2i(3840,2160))
                obj.CreateCameraRel().SetTargets([cam.GetPath()])
            v.apply(s, (quality, True, True), Usd.TimeCode(1))
            for obj in (settings, product):
                self.assertEqual(tuple(obj.GetResolutionAttr().Get()), size)
                self.assertEqual(obj.GetCameraRel().GetTargets(), [cam.GetPath()])
            self.assertEqual(tuple(move.Get()), (10, 2, 3))
            attr = settings.GetPrim().GetAttribute("unreal:cvar:r:HdUE:InteractiveResolution")
            self.assertEqual(attr.Get(), quality == "camera")


if __name__ == "__main__":
    unittest.main()
