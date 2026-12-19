# Listen to the Quiet – Animated Comic Book

A three-minute illustrated motion comic following Tamu and Mara as they discover the value of listening, kindness, and friendship in the misty mountains.

![Listen to the Quiet — opening comic panel](cover.png)

## Watch the film

[Download the rendered HD music video](video/Listen_to_the_Quiet.mp4).

- 1280 × 720 pixels, 24 fps
- Approximately 3 minutes 26 seconds
- Original supplied soundtrack and lyric captions
- 30 illustrated shots, animated camera moves, mist and glints

## Edit the Blender project

1. Clone this repository (or download the ZIP from GitHub).
2. Keep the files in the `project/` folder together.
3. Open `project/Listen_to_the_Quiet.blend` in Blender 4.3 or later.
4. In the Video Editing workspace, press Home to fit the timeline and Spacebar to preview.
5. Press Ctrl+F12 (Render > Render Animation) to render the complete animation.

The project contains the illustrated panels, original song, typefaces, editable text strips, the lyric subtitle file, and the optional Python rebuild script.

## Project structure

- `project/Listen_to_the_Quiet.blend` — editable Blender project
- `project/art/` — illustrated scenes and graphic overlays
- `project/audio/` — original supplied track
- `project/fonts/` — typefaces and license notices
- `project/lyrics.srt` — lyric captions
- `project/timeline.json` — shot timeline
- `project/build_project.py` — optional Blender rebuild script
- `video/Listen_to_the_Quiet.mp4` — final rendered movie

## Production notes

The animation uses an illustrated motion-comic style rather than rigged 3D characters. The lyric timing is an editorial approximation and can be adjusted in Blender to align more precisely with the vocals. The font license notices are included in the project.
