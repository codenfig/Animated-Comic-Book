# Listen to the Quiet — Animated Comic Book

An animated story of listening, leadership and friendship in the East African highlands. This version uses the six supplied character designs, with independently animated joints and expressions rather than sliding still panels. **Grounded walking revision:** Tamu, Mara, Zuri and Kito now use measured terrain support profiles and two-link inverse kinematics with counter-rotated ankle controls. Each planted foot holds its world position; the swinging foot lifts and advances before landing. Local foot shadows keep contact readable. Pip and Luma remain airborne.

![The six characters on the mountain at sunrise](cover.jpg)

## Complete song in 3D

[Watch the full 3D animated comic and open the new editable Blender project](project_3d/full_song/README.md). This is the new complete-song version, using the approved modeled cast, ten animated 3D action shots, grounded stepping-stone crossing, and the original full song.

## Real 3D cast prototype

[Explore the six volumetric, rigged Blender character models and seven-second motion preview](project_3d/README.md). This experimental 3D version is separate from the existing full-song 2.5D animation below.

## Watch the movie

[Watch or download the complete 480p viewing copy](video/Listen_to_the_Quiet_Action_Preview.mp4).

The original 1280 × 720, 24 fps HD video is stored losslessly in chunks under [video/hd_parts](video/hd_parts) to keep individual uploads manageable. After cloning or downloading the repository, run:

```sh
python video/assemble_video.py
```

This reconstructs and SHA-256 verifies the exact original 3 min 26 sec MP4 as `video/Listen_to_the_Quiet_Action.mp4`. The song and captions are included in both video versions.

## Open and edit in Blender

1. Clone this repository or download the repository ZIP.
2. Keep the **project** folder and its media subfolders together.
3. Open `project/Listen_to_the_Quiet_Action.blend` in Blender 4.3 or later.
4. Press **Home** over the sequencer to fit the timeline, and **Spacebar** to play.
5. To edit the actual character actions, open `project/Character_Rigs.blend` and select an **ACTION** scene. Each character has separately keyframed hip, knee, ankle, shoulder, elbow, head and mouth controls. Grounded characters also have world-space sole target objects. Pip and Luma have flapping wing controls.
6. Press **Ctrl+F12** in either file to render its animation. If you modify the action scenes, regenerate the cached action clips before rendering the main timeline.

### Character cast

- **Tamu** — thoughtful turtle, wearing an indigo shell and explorer's satchel
- **Mara** — elephant with a red patterned scarf
- **Pip** — blue-and-white bird with a satchel
- **Luma** — glowing golden fairy
- **Zuri** — zebra in turquoise
- **Kito** — horned antelope in golden clothing

All six use the exact supplied character reference artwork as the basis of their articulated textured cutout rigs.

### Action scenes

1. Across the Mist — Tamu and Mara walk along the mountain trail.
2. Mara Calls — expressive mouth and arm movement.
3. Listen to the Bellbird — head and hand gestures, Pip flaps.
4. The Silver Feather — Tamu reaches, Luma flies and the feather flutters.
5. Across the Stepping Stones — Tamu and Mara walk on separate visible near and middle rock surfaces rather than moving through the water. The subsequent shot advances the story to the far trail.
6. The Lesson — Tamu and Mara take turns talking and gesturing.
7. Friends on the Trail — the group walks together; Pip and Luma fly.
8. The Friendship Chorus — all six perform a cheerful final scene.

## Project structure

| File / folder | Contents |
| --- | --- |
| `project/Character_Rigs.blend` | Eight editable animated rig scenes, using the reference artwork |
| `project/Listen_to_the_Quiet_Action.blend` | Full-song editable Blender video timeline |
| `project/cast/` | Supplied character references and transparent rig textures |
| `project/backgrounds/` | Original illustrated mountain environments |
| `project/timeline_clips/` | Cached 24 fps action clips |
| `project/audio/` | Original song |
| `project/fonts/` | Fonts and license notices |
| `project/timeline.json` | Shot timing and captions |
| `project/lyrics.srt` | Subtitle track |
| `project/build_rigs.py` | Rebuild the articulated rigs, with terrain support profiles and planted-foot IK |
| `project/ground_contact_report.json` | Numerical stance and reach checks for each grounded character in each shot |
| `project/export_poses.py` | Export the evaluated Blender joint transforms |
| `project/render_action_cache.py` | Rasterize the actual Blender poses to clean action clips |
| `project/build_timeline.py` | Rebuild the complete video sequencer |
| `project/render_film.py` | Optional fast movie export from the same action timeline |

## Rebuilding the action cache

With Blender 4.3+, Python with NumPy and Pillow, and FFmpeg available:

```sh
cd project
mkdir -p clips timeline_clips
blender -b Character_Rigs.blend --python export_poses.py
python render_action_cache.py
for f in clips/action_*.mp4; do
  ffmpeg -y -i "$f" -vf fps=24 -c:v libx264 -crf 21 "timeline_clips/$(basename "$f")"
done
blender -b --factory-startup --app-template Video_Editing --python build_timeline.py
```

The project is a **2.5D articulated character animation**, not a reconstructed volumetric 3D model. The reference designs are preserved as textural cutouts; separate joints and mouth shapes provide actual action. The grounding is screen-space, based on the painted terrain and reference sole geometry; it is not a 3D terrain collision simulation. The animated mouth timing and lyric captions are editorial approximations, not phoneme-level lip synchronization. The original voice/music track is unchanged.
