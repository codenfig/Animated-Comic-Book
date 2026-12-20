# Listen to the Quiet — complete 3D animated comic film

The approved six-character volumetric prototype is now used throughout the original 3:26 song. The earlier 2.5D movie and short 3D proof of concept are preserved in the repository.

## Movie and project

- [Watch or download the complete 480p viewing copy](video/Listen_to_the_Quiet_3D_480p.mp4).
- **Full HD 1280 × 720, 24fps:** the 36,712,766-byte final movie is preserved as lossless 6 MB chunks. From a cloned/downloaded repository, run `python project_3d/full_song/video/assemble_video.py` to reconstruct and SHA-256 verify `Listen_to_the_Quiet_3D_Full.mp4`.
- [See all ten scene previews](scene_previews.jpg).
- `Listen_to_the_Quiet_3D_Actions.blend`: ten editable 6-second 3D story actions in one native Blender scene, with separate camera markers, character armatures, joint controls, posed mouth/arms/wings, real geometry, lights, mountain trail, river and modeled stepping stones.
- `Listen_to_the_Quiet_3D_Film.blend`: full-song editable Blender Video Sequencer project, with the original soundtrack and each timed lyric caption.

The six fully dimensional characters are the exact approved stylized 3D models from the prototype; these are interpreted from the supplied character-design artwork, not an exact photoreal sculpt. The character meshes are articulated bone-parented volumes rather than a unified textured skin sculpt. The original artist's audio is included without changing its speed; captions are editorially timed to the song. Lip movements are illustrative jaw gestures, not phoneme-accurate lip-sync.

## Story actions

| Action | Story content |
|---|---|
| 01 | Tamu and Mara walk through the misty mountain trail |
| 02 | Mara calls and gestures while Tamu listens |
| 03 | Pip flaps and calls, accompanied by little 3D musical notes |
| 04 | A modeled silver feather floats toward Tamu; Luma flies nearby |
| 05 | Tamu and Mara cross the blue mountain stream on solid rock surfaces |
| 06 | Tamu and Mara exchange conversational gestures |
| 07 | The full cast walks or flies to the summit |
| 08 | All six celebrate friendship |
| 09 | Alternate camera angle on the stepping stones |
| 10 | Mara's leadership lesson in a closer camera angle |

Each action shot is six seconds of actual 3D movement, retimed to the lyric-line durations. Recurring choruses revisit those action motifs, with two different river/lesson camera angles to advance the narrative. The final 720p movie was assembled from 768 × 340 artwork-window Cycles renders sampled at 8fps, albedo/normal-guided lighting denoise, motion interpolation to 24fps, and a crisp 720p comic-book caption frame. The motion interpolation is a finishing process; all source poses are editable and genuinely 3D.

## Foot contact

The four walkers use world-space foot IK goals on the trail or the flat tops of individual stone meshes. The validation report checks 1,964 planted-foot samples across 24 character appearances: maximum evaluated planted-sole height error is 0.000033 Blender units and maximum adjacent planted-foot drift is 0.00000049 units. Pip and Luma are airborne by design.

## Open in Blender

Download or clone the full repository, including the media folders below. Use Blender 4.3 or later. Open the action file to inspect the rigs and use the camera markers to jump to the ten shots. Open the film file to play or edit the whole song. Press Home over the sequencer to fit the timeline. The action file and film file are independently editable. The full-resolution source scene can be re-rendered natively with higher Cycles samples and denoising on a compatible local Blender installation.

## Rebuild

With Blender 4.3+, FFmpeg, Python, Pillow and NumPy:

```sh
cd project_3d/full_song
blender -b ../Listen_to_the_Quiet_3D_Cast.blend --python build_story.py
blender -b Listen_to_the_Quiet_3D_Actions.blend --python check_story.py
blender -b Listen_to_the_Quiet_3D_Actions.blend --python render_actions.py
python clean_and_cache.py
python prepare_edit.py
blender -b --factory-startup --app-template Video_Editing --python build_timeline.py
python render_film.py
```

`render_actions.py` emits the true 3D beauty/albedo/normal passes, optionally using `SHOTS=1,2,...` to render subsets. `clean_and_cache.py` waits for all 480 rendered pass triples to become available and caches finished action clips. It needs those raw frame files (not committed to Git); if all caches already exist, start at `prepare_edit.py` or open the finished VSE. Use `SAMPLES` to choose render quality. The original completed movie can be assembled from the split HD data without rerendering.

## Media folders

- `timeline_clips/`: ten 6-second 24fps action caches.
- `edit_clips/`: exact-duration retimed/padded edits for the song (unique action/frame-duration pairs).
- `audio/`, `art/`, `fonts/`: original song and editorial assets.
- `shot_manifest.json`, `timeline.json`, `ground_contact_check.json`: shot ranges, lyric timing, and measured contact evidence.
