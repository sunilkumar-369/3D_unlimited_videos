# Blender 4.2 GitHub Actions Auto-Render Kit

Free unlimited 3D video rendering from your phone using **GitHub Actions** (public repo = unlimited free minutes, no Colab browser needed!).

## Quick Start (Phone or Desktop)

1. Create a new **Public** repository on GitHub (e.g. `blender-3d-videos`).
2. Upload all files from this kit keeping the folder structure:
   - `.github/workflows/render_blender.yml`
   - `scenes/stadium_race.py`
   - `audio/stadium_audio.py`
   - `README.md`
3. Open the **Actions** tab (works in the GitHub Mobile app too!) → tap **Render 3D Blender Video** → tap **Run workflow**.
4. **Pro Tip for First Test:**
   - Set `quality`: `fast_preview` (720p, 12 samples + OpenImageDenoise)
   - Set `end_frame`: `48` (2-second test render finishes in ~2–3 minutes!)
   - Once verified, run `start_frame: 1`, `end_frame: 300` for the full 12.5-second race.
5. When the green checkmark appears, scroll down to **Artifacts** and tap **`blender-3d-video-...`** to download your `final_video.mp4`!

## Adding Unlimited New Videos Later
- Drop any new Blender 4.2 Python script into `scenes/` (e.g. `scenes/my_story.py`).
- Run the workflow and type `scenes/my_story.py` in `scene_file`.
