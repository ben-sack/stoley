"""Frames to mp4: blender -b --factory-startup --python art/proto-a/film.py -- <frames folder> <out.mp4>. Works on the processor only."""
import bpy, sys, os
src, out = [os.path.abspath(p) for p in sys.argv[sys.argv.index('--') + 1:]]
names = sorted(f for f in os.listdir(src) if f.endswith('.jpg')); s = bpy.context.scene; s.sequence_editor_create(); ed = s.sequence_editor
strips = ed.strips if hasattr(ed, 'strips') else ed.sequences
W, H = bpy.data.images.load(os.path.join(src, names[0])).size
m = strips.new_image('m', os.path.join(src, names[0]), 1, 1, fit_method='FIT'); [m.elements.append(f) for f in names[1:]]
r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = W - W % 2, H - H % 2, 100, 30; s.frame_start, s.frame_end = 1, len(names); s.view_settings.view_transform = 'Standard'
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = 'MEDIUM'; r.ffmpeg.ffmpeg_preset = 'GOOD'; r.ffmpeg.gopsize = 30; r.ffmpeg.audio_codec = 'NONE'
r.filepath = out; r.use_file_extension = False; r.use_sequencer = True; bpy.ops.render.render(animation=True); print('done', out, W, H, len(names))
