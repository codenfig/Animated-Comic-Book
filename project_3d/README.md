# Listen to the Quiet — volumetric character prototype

**The complete 3D song film is now in [full_song](full_song/README.md).** The short prototype remains available below.

A separate 3D proof of concept, based on the six user-provided T-pose character references in the original project's cast folder. The existing complete 2.5D film is preserved.

- Six original **solid mesh characters** with dimensional heads, eyes, limbs, accessories, shell, ears, trunk, horns, feathers and fairy wings.
- Six named Blender armatures with articulated root, pelvis, spine, head, jaw, hip, knee, ankle, arm and wing controls. Segmented rounded mesh pieces follow the relevant bones; this is not a production-quality unified sculpt with fully weighted organic skin.
- Four walkers travel on a genuine 3D support plane. Two-link leg IK and independent ankle position/orientation targets hold planted feet stable. Pip and Luma fly with animated wings.
- First 96 frames show a group walking; frames 97–168 show Tamu and Mara exchanging mouth/head and arm gestures.
- Original approximate designs and costumes are modeled procedurally. The single front reference cannot establish the exact unseen back and side; these details and the stylized toy-like aesthetic are creative interpretations. Facial animation is a simple jaw/gesture test, not phoneme-level lip sync.

## Preview

[Full 3D cast view](cast_preview.jpg) · [Dialogue view](dialogue_preview.jpg) · [Tamu shell profile](profile_preview.jpg)

[Seven-second 3D motion preview](Listen_to_the_Quiet_3D_Preview.mp4) — 360p review render, with the start of the original song. This is a proof of concept, not a full 3D rerender of the 3:26 song.

## Open in Blender

1. Download or clone this repository.
2. Open **Listen_to_the_Quiet_3D_Cast.blend** in Blender 4.3 or later.
3. Select a character's collection in the Outliner, expand it, and select its RIG object (Pose Mode to inspect individual bones). Orbit the camera or use the viewport's Material or Solid shading. Materials are internal procedural shaders; no external texture files are required.
4. Press Spacebar to play frames 1–168 at 24 fps. Camera markers select the group and talking shots.
5. Render using Cycles. The saved scene is set to 1280x720; enable denoising if the local Blender build supports it.

To rebuild: `blender -b --factory-startup --python build_3d_cast.py`

To confirm IK targets in the evaluated rig: `blender -b Listen_to_the_Quiet_3D_Cast.blend --python verify_rigs.py`. The included report samples 256 foot poses on four walking characters. Evaluated planted sole heights are within 0.00003 Blender units of the support plane; ankle position errors are below 0.00008 Blender units.
