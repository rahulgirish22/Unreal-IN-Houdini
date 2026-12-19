"""Run with hython from this directory. No GUI or Unreal runtime required."""
import unittest
from unittest.mock import Mock, patch
import sys
from pxr import Usd, UsdGeom, UsdRender, Gf
import unreal_viewport as v


class TestViewport(unittest.TestCase):
    def test_camera_motion_and_stop(self):
        for path in ("/cameras/camera1", "", "/__HoudiniFreeCamera__"):
            node, vp, hou = Mock(), Mock(), Mock()
            hou.hipFile.isLoadingHipFile.return_value = False
            hou.hipFile.isShuttingDown.return_value = False
            hou.frame.return_value = 1
            vp.cameraPath.return_value = path
            cam=vp.defaultCamera()
            cam.focalLength.return_value=50
            cam.orthoWidth.return_value=1
            cam.windowOffset.return_value=(0,0)
            cam.windowSize.return_value=(1,1)
            state = {}
            node.cachedUserData.side_effect = state.get
            node.setCachedUserData.side_effect = state.__setitem__
            with patch.dict(sys.modules, hou=hou), patch.multiple(
                    v, _active=None, _poll=0, _check=0, _last=None, _since=0, _drag=False,
                    _dlss=False, _rr=False, _reason="", current=lambda _: (node, vp),
                    trace=Mock(),dragging=lambda *_: held, capabilities=lambda: (True, True, "ready")):
                for n in range(560):
                    held=150<=n<390
                    hou.playbar.isPlaying.return_value=n>=540
                    vp.viewTransform().asTuple.return_value=(min(max(0,n-150),60),)
                    with patch.object(v.time, "monotonic", return_value=1+n/50):
                        v.tick()
                    self.assertEqual(state[v._KEY], (125<=n<150 or 515<=n<540, True, True), n)
                self.assertEqual(node.invalidateOutput.call_count,5)
                vp.setCamera.assert_not_called()
                vp.setDefaultCamera.assert_not_called()

    def test_camera_and_product(self):
        for quality, size in [(False, (1500,844)), (True, (3840,2160))]:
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
            self.assertFalse(attr.Get())
            self.assertEqual(settings.GetPrim().GetAttribute("unreal:cvar:r:HdUE:DLSS:RayReconstruction").Get(),quality)


if __name__ == "__main__":
    unittest.main()
