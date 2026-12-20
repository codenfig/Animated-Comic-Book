# Listen to the Quiet — enhanced 3D animation

This is a **new, editable full-song Blender project**, keeping the six original handcrafted 3D character models and the earlier full-song revision intact. The enhanced scene contains **4,942 live 3D frames at 24 fps** (205.92 seconds) with 31 lyric/camera markers. All footage rendered from the scene is original geometry and armatures, not moving images.

## Full-song rendered draft (user-approved faster delivery)

The full-song draft covers the original 3:26 recording, 31 lyric cues, and 4,942 frames at 24 fps. It uses seven uniquely rendered full-timeline cues, 22 re-used/retimed enhanced 3D action clips, and two closer reframings of the enhanced river crossing. All footage is actual enhanced 3D animation; the repeated visual action does not have new per-cue facial timing. Captions and source audio follow the original song timeline. This is a **draft**, not the completed unique-frame render.

- [Direct smaller MP4 (480p)](Listen_to_the_Quiet_Enhanced_Draft_480p.mp4)
- [720p master parts and reconstruction instructions](draft_720p_parts/README.md)
- [Per-cue source and timing map](draft_source_map.json)
- [Render and playback verification](draft_video_verification.json)
- [Unique render checkpoint](full_render_checkpoint.json): 321 of 1,245 planned native 3D samples were completed before switching to the requested quicker draft. The raw cache remains in the authoring workspace, not in the repository.

The editable `Listen_to_the_Quiet_Enhanced.blend` still contains the complete 4,942-frame 3D animation timeline and per-cue facial channels, so a native full render can be produced without re-using rendered shots. For a CPU-friendly 6-sample/s unique render, run these commands in separate terminals in the enhanced project directory. The renderer resumes matching completed triples.

```bash
FULL=1 STEP=4 WIDTH=640 SAMPLES=3 SHARD_COUNT=2 SHARD_INDEX=0 blender -b Listen_to_the_Quiet_Enhanced.blend -t 4 --python render_enhanced.py
FULL=1 STEP=4 WIDTH=640 SAMPLES=3 SHARD_COUNT=2 SHARD_INDEX=1 blender -b Listen_to_the_Quiet_Enhanced.blend -t 4 --python render_enhanced.py
python assemble_full_cpu.py --live --workers 2 --encode-workers 1
```

For maximum quality, render every frame with the full-quality GPU instructions further below. On a fresh checkout, rendered cache folders must first be regenerated. `assemble_full_draft.py` documents the faster draft assembly from locally rendered full/review clips.

## Rendered review

The 14-second review montage includes walking in mist, stepping-stone crossing, Mara’s lesson and the six-character friendship chorus, using corresponding original song excerpts. [Review video](Listen_to_the_Quiet_Enhanced_Review.mp4). [River](review_stills/river_crossing.jpg) · [Close-up](review_stills/leadership_closeup.jpg) · [Ensemble](review_stills/friendship_chorus.jpg).

## Open and play

Clone or download the repository so the folder structure is preserved. Open `project_3d/enhanced/Listen_to_the_Quiet_Enhanced.blend` in Blender 4.3 or newer. The sound strip points to the original `../full_song/audio/Listen_to_the_Quiet.mp3` (205.92 s). If the track is missing, use File > External Data > Find Missing Files, pointing to the repository's audio folder. The scene has a camera marker for every lyric cue; the prior subtitle SRT and original audio remain in `full_song`. Use the timeline, Dope Sheet, or Graph Editor to adjust animation. Enable Pose Library and Node Wrangler in Preferences for interactive authoring.

## What is new

| Area | Implementation |
| --- | --- |
| Character quality | Existing Tamu, Mara, Pip, Luma, Zuri and Kito meshes retained, with revised physically based skin, fur, feather, leather, woven cloth and eye materials. Real geometry, separate bone-parented parts and reflections. |
| Movement | Original independently constrained, world-space foot IK remains intact, including rock-height support. FK arm/wings/head/spine motion uses eased interpolation, with damped ear follow-through and separate facial animation. |
| Facial performance | Original MP3 midrange envelope sampled at 24 fps, combined with lyric-derived closed, rounded, open, stretched and consonant mouth shapes. Every character has frame-wise jaw channels, separate blink/gaze and eyebrow keys. Listening characters mostly keep their mouths closed. |
| Water | A 9,715-vertex river surface with native Ocean spectral displacement, advancing water shader, moving foam and wakes around the 22 support stones. The geometry is moving in 3D. |
| Physics | Planted supports, explicit collision modifiers, damped secondary ear motion and spectral wave motion. This is not a Mantaflow fluid bake or cloth simulation. |
| Nature | Native Geometry Nodes instance cedar trees, alpine grass and wildflowers with randomized scale and rotation. Animated wind flex on vegetation and altitude-dependent volumetric mist. |
| Camera | Smooth camera curves, dedicated lesson/leadership close-ups, shot-level depth of field and existing 31 cue-specific camera cuts. |
| Add-ons | Rigify, Pose Library, Node Wrangler, Copy Global Transform and Cycles registered successfully in the authoring environment. Pose Library's asset creator generated 8 reusable performance assets; Node Wrangler's autolink connected new surfaces. Cycles renders the live 3D geometry. Rigify remains available for future retargeting; the existing animal IK skeletons were intentionally not replaced. |

## Playback and rendering

Blender 4.3.2 was used. For the complete live render, run the commands below from this directory (Linux/macOS shell; adapt environment variables for PowerShell). Install FFmpeg, Python, NumPy, SciPy and Pillow as required by the scripts.

```bash
# Optional: regenerate the audio features and scene from the original 3D actions.
python analyze_audio.py
blender -b ../full_song/Listen_to_the_Quiet_3D_Actions.blend --python enhance_film.py

# Preview reel: 4 selections, 8 native rendered samples/s, 24fps interpolated review.
blender -b Listen_to_the_Quiet_Enhanced.blend --python render_enhanced.py
python assemble_enhanced.py

# Complete film: unique native 24fps render samples.
# Rendering 4,942 Cycles frames can take considerable time; render on a GPU workstation if possible.
FULL=1 STEP=1 SAMPLES=48 WIDTH=1240 GPU=1 blender -b Listen_to_the_Quiet_Enhanced.blend --python render_enhanced.py
python assemble_enhanced.py --full

# Ground-contact and still verification (optional).
CONTACT_ONLY=1 blender -b Listen_to_the_Quiet_Enhanced.blend --python check_and_render.py
```

Set GPU=1 to enable a supported local Cycles compute device, falling back to CPU if unavailable. On Blender builds with a working native denoiser, set NATIVE_DENOISE=1. The default CPU-compatible path uses normal/albedo-guided denoising.

The assembly uses existing comic panel art, captions and the original song. The review reel is an excerpt only; the editable .blend is the full 3:26 song project. The prior rendered full-length film remains under `full_song/video/`; fully rendering the enhanced project is a separate render operation.

## Verification and limitations

- 31 cues, 82 visible-grounded character/cue combinations, 1,708 planted-foot samples validated. Maximum ankle/IK residual: 0.00007713 Blender units; maximum sole/support height error: 0.00003195. See `contact_verification.json`.
- The re-opened .blend verification measured 9,690 moving river vertices out of 9,715 at two sampled frames, with maximum sampled water height 0.127 below the 0.31 support tops. The audio strip has 4,942 frames, there are 31 camera markers, and 2,441 evaluated botanical/geometry instances. See `effects_verification.json`.
- Eight local Pose Library assets preserve reusable performance poses, while existing world-space IK goals are left untouched.
- Mouth movement is **approximate lyric-guided lip sync**, not phoneme-verified alignment or precision singing lip sync. Rhubarb/Papagayo and forced vocal alignment software were unavailable. The mix includes instruments, so envelope extraction cannot isolate the vocals.
- The original six user-reference-inspired characters are still the approved stylized handmade rigged models; material and animation refinement does not create scan-quality fur or skin.
- River waves, foam and obstacle wakes are live procedural motion, not a cached CFD or full fluid solver. The vegetation and wind are stylized procedural geometry.
- `enhancement_report.json` documents all cues, tools and controls. The project contains no third-party proprietary character, motion-capture or commercial vegetation assets.

