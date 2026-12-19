# Unreal IN Houdini 1.0.0

**Rahul Girish** · Houdini Solaris · Windows x64

Navigate a scene in Unreal directly from Solaris. Display the Unreal IN Houdini Render Settings LOP and choose Unreal Engine. The viewport automatically trades resolution for responsiveness while you move, then refines the picture when you stop. No preset selection or separate camera branch is required.

[Install](#install) | [Auto 4K](#auto-4k)

## Demos

### Foliage and textured spheres - 0:48

https://github.com/user-attachments/assets/42cb3a41-3fb5-413f-9a6b-96348d43303c

### Navigating a planted courtyard - 1:14

https://github.com/user-attachments/assets/fedc6bb0-40cc-484d-a588-9c53ebc6a065

### Fabric and material variations - 0:39

https://github.com/user-attachments/assets/497265d9-c5a4-4a8b-8127-212cd1ec4af0

## Auto 4K

| Viewport | Long edge | Internal screen percentage | Ray Reconstruction |
| --- | --- | --- | --- |
| Scene camera or free view, moving or playing | Up to 1500 px | 50% | Off |
| Scene camera or free view, still for 2.5 seconds | Up to 4096 px, 9.44 MP cap | 66.67% | Requested when supported |

Auto 4K keeps the lower resolution active throughout a drag or playback. To check framing, lock a scene camera to the viewport, dolly in and pause. The image should sharpen at the new position. Repeat in free perspective.

Open **Unreal IN Houdini Diagnostics** to check the current mode. Mode changes are logged in `$HOUDINI_TEMP_DIR/hdUE/<process ID>/auto4k.log`.

### Updating existing scenes

Registration and first portable launch update the embedded TAB labels and submenus to **Unreal IN Houdini**. Internal operator IDs remain compatible with saved scenes. Restart Houdini after updating.

The source resolution is an upper bound. Set 3840 × 2160 on the LOP for UHD. Lighting stays under your control. The automatic policy is for the real-time Unreal viewport with the settings LOP displayed. It does not run in headless renders. Use **Unreal IN Houdini → Check Materials** on a selected LOP to inspect MaterialX, OpenPBR, USD Preview Surface and displacement connections.

## Install

1. Install Houdini Indie 22.0.508 on Windows. Obtain and extract a licensed **hdUE 0.7.1** package for UE 5.8.4 and Houdini 22. See [upstream installation](https://healkeiser.github.io/HdUnrealEngine/0.7/getting-started/installation/) for download access and build instructions. You need a folder containing runtime.json, plugin, scripts and runtime. The installer recognizes 22.0.368 and 22.0.508 package metadata. Prefer a matching 22.0.508 build.
2. Use the current main branch for package registration. On this repository choose **Code → Download ZIP**. Extract the ZIP. Double-click **Install.cmd** and paste the path of the extracted hdUE folder. The installer copies it into a new folder at `%LOCALAPPDATA%\Unreal IN Houdini\1.0.0`. Allow 3 GB of free space. The original stays intact.
3. Close Houdini and run **Register_Houdini.cmd** in the installed folder. Start Houdini normally after registration succeeds.
4. In Solaris, connect **Unreal IN Houdini Render Settings** after your scene and set its display flag. Choose **Unreal Engine** in the viewport. Orbit, then pause. **Unreal IN Houdini → Unreal IN Houdini Diagnostics** shows the current request and fallback reason. In older scenes display the settings LOP instead of a legacy camera branch. Existing scene nodes are left alone.

### Houdini packages

Follow the [SideFX Houdini packages documentation](https://www.sidefx.com/docs/houdini/ref/plugins.html). Run **Register_Houdini.cmd** from the complete installation folder with Houdini closed. The script asks Houdini for its actual preferences directory and writes `$HOUDINI_USER_PREF_DIR/packages/Unreal_IN_Houdini.json`. On Windows this is usually in Documents under `houdini22.0/packages`.

- The JSON sets `hpath` to the Houdini integration and appends the delegate resources to `PXR_PLUGINPATH_NAME`. It uses `$HOUDINI_PACKAGE_PATH` for same-drive installs. No edits to houdini.env or system PATH are needed.
- The installer builds the settings asset if missing, renames recognized old user registrations to timestamped .disabled backups and checks the runtime path, delegate and HDA in a fresh hython process. A failed check restores the previous registration. See registration.log in the installation folder.
- Open Houdini normally. Check Houdini's **Package Browser** or look for **Unreal Engine** in the Solaris viewport. If a studio or site-wide package also provides hdUE, ask its administrator to resolve the duplicate first.
- **Moving or uninstalling**. Close Houdini. Move the entire installation folder together and run Register_Houdini.cmd again at the destination. To uninstall, remove only Unreal_IN_Houdini.json from the packages folder before removing the installed copy. Restore the old package if needed by renaming its backup to hdUE.json. Keep the original runtime for rollback.
- **Portable launch only**. Skip registration and run Launch_Unreal_IN_Houdini.cmd directly. The launcher changes paths for its own session.

### Move to another workstation

Close Houdini. Copy the entire installed 1.0.0 folder to a writable path on the other PC. Keep runtime.json and all subfolders together. Install the same Houdini build and compatible graphics drivers. Run Register_Houdini.cmd at the new location for normal startup, or use Launch_Unreal_IN_Houdini.cmd for a single session. No global Houdini package or editor is required. Carry each project and its external textures separately. Share source publicly and obtain the licensed runtime separately on each authorized machine.

### What is included

This repository provides the Houdini integration changes and an optional native source patch. It contains no Unreal runtime, NVIDIA libraries, Houdini binaries or prebuilt renderer. A packaged backend is required. The Unreal Editor is unnecessary for daily use.

- DLSS needs an RTX GPU, compatible driver and an hdUE backend built with the matching NVIDIA plugin. Without DLSS the viewport requests TSR. Ray Reconstruction additionally requires the denoiser library and backend support. Diagnostics report requests, not measured GPU execution. Frame Generation is not included.
- Stock hdUE retains its own native capabilities. The additional displacement subdivision, zero level and transfer optimizations require the patched delegate. To build it, apply `git apply --ignore-space-change /path/to/native.patch` in a clean hdUE v0.7.1 source checkout and follow the [upstream build instructions](https://healkeiser.github.io/HdUnrealEngine/0.7/getting-started/installation/). Install the resulting matched package. The patch does not install DLSS.
- Keep displacement strength in the material. On a patched build, find subdivision and zero level under **Rendering → Geometry** in the advanced settings.
- If a custom Houdini path is needed, set UNREAL_IN_HOUDINI_HFS to the Houdini installation directory before installing and launching. If first launch fails, review settings.log in the installed folder.
- For a reinstall, rename the previous installation first. Use the package removal instructions above to uninstall.

## Credits and licensing

Unreal IN Houdini is an independent derivative of [hdUE / HdUnrealEngine](https://github.com/healkeiser/HdUnrealEngine) by **K240 (@healkeiser)**. The original Hydra delegate, Unreal integration and Houdini tools are the foundation of this project. Unreal IN Houdini changes by **Rahul Girish**.

See [LICENSE](LICENSE) for the MIT terms and original copyright, and [third-party notices](THIRD_PARTY_NOTICES.md) for vendor acknowledgements. Unreal Engine, NVIDIA software and Houdini remain subject to their respective licenses.
