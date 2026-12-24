"""Website prototype A: smaller copies of the supplied clips, without sound.
  blender -b --factory-startup --python art/proto-a/clips.py -- <in.mp4> <out.mp4> <width> <height> <crf: LOW|MEDIUM|HIGH...>"""
import bpy, sys, os
src, out, w, h, q = sys.argv[sys.argv.index('--') + 1:]
s = bpy.context.scene; s.sequence_editor_create(); ed = s.sequence_editor
strips = ed.strips if hasattr(ed, 'strips') else ed.sequences
clip = bpy.data.movieclips.load(src); fps = clip.fps; W, H = clip.size
m = strips.new_movie('m', src, 1, 1, fit_method='FILL')
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = int(w), int(h), 100
s.render.fps = round(fps); s.render.fps_base = round(fps) / fps; s.frame_start = 1; s.frame_end = m.frame_final_duration
s.view_settings.view_transform = 'Standard'
r = s.render
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = q; r.ffmpeg.ffmpeg_preset = 'GOOD'; r.ffmpeg.gopsize = 30; r.ffmpeg.audio_codec = 'NONE'
r.filepath = os.path.abspath(out); r.use_file_extension = False; r.use_sequencer = True
bpy.ops.render.render(animation=True); print('done', out, W, H, fps, s.frame_end)
