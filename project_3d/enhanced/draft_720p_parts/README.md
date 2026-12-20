# Full-song enhanced 720p draft

The complete original 3:26 song in a 1280×720, 24 fps motion draft (4,942 frames). This master contains seven uniquely rendered cues and retimed/reframed enhanced 3D motion in the remaining cues. The 720p master is stored as ordered binary parts because of file transfer constraints.

**To reconstruct the MP4:**

1. Clone or download the repository, keeping this folder and every `.partNN` file.
2. From this directory, run:

   ```bash
   python assemble_draft_video.py
   ```

The script validates each part and the SHA-256 and byte length of the assembled MP4. It writes `Listen_to_the_Quiet_Enhanced_Draft_720p.mp4` one directory above this folder.

For a directly downloadable smaller version, use the [480p MP4](../Listen_to_the_Quiet_Enhanced_Draft_480p.mp4). The complete editable Blender project is also in the parent folder.
