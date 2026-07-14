import os
import zipfile
import ffmpeg
from PIL import Image
from AudioVisualization import (
	Audio,
	FrequencyMonitor,
	TrackDisplay,
	MultiTrackDisplay,
	TimeDisplay,
)
from Media import mp3towav

BUILD_FOLDER = "build"
FPS = 24

class Video:
	def __init__(self, song, layout, background=None):
		self.song = song
		self.title = song.title
		self.layout = layout
		self.background = background

		self.width, self.height = layout["size"]

		original_wav = os.path.join(song.album.title, f"{song.title}.wav")
		if os.path.exists(original_wav):
			self.full_mix_audio = Audio(original_wav)
		else:
			mp3_path = os.path.join(song.album.title, f"{song.title}.mp3")
			wav_path = os.path.join(BUILD_FOLDER, f"{self.title}.wav")
			if not os.path.exists(wav_path):
				mp3towav(mp3_path, wav_path)
			self.full_mix_audio = Audio(wav_path)

		stems_zip = os.path.join(song.title, "STEMS.zip")
		self.stems_audios = None
		self.stems_names = []

		if os.path.exists(stems_zip):
			self.build_folder = os.path.join(BUILD_FOLDER, self.title)
			with zipfile.ZipFile(stems_zip, 'r') as zf:
				zf.extractall(self.build_folder)

			wav_files = []
			for name in zf.namelist():
				if name.lower().endswith('.wav') and not name.endswith('/'):
					wav_files.append(name)

			self.stems_audios = []
			for wav_name in wav_files:
				stem_wav_path = os.path.join(self.build_folder, wav_name)
				if os.path.exists(stem_wav_path):
					self.stems_audios.append(Audio(stem_wav_path))
					self.stems_names.append(os.path.splitext(wav_name)[0])
		else:
			self.build_folder = os.path.join(BUILD_FOLDER, self.title)

		os.makedirs(self.build_folder, exist_ok=True)
		self.build_folder = os.path.join(self.build_folder, f"{self.width}x{self.height}")
		os.makedirs(self.build_folder, exist_ok=True)

		self.visual_elements = {}
		self._setup_visual_elements()

	@property
	def landscape(self):
		return self.width > self.height

	def _setup_visual_elements(self):
		for element_name, cfg in self.layout.items():
			if element_name == "size":
				continue

			size = (cfg["width"], cfg["height"])

			if "frequency_monitor" in element_name:
				bars = cfg.get("bars", 12)
				levels = cfg.get("levels", 10)
				visualizer = FrequencyMonitor(
					self.full_mix_audio, fps=FPS, size=size, bars=bars, levels=levels
				)
			elif element_name == "waveform_display":
				if self.stems_audios is not None:
					visualizer = MultiTrackDisplay(self.stems_audios, FPS, size=size)
				else:
					visualizer = TrackDisplay(self.full_mix_audio, FPS, size=size)
			elif element_name == "time_display":
				visualizer = TimeDisplay(self.full_mix_audio, FPS, size=size)
			else:
				continue

			self.visual_elements[element_name] = {
				"visualizer": visualizer,
				"position": (cfg["x"], cfg["y"]),
			}

	def render_frames(self, start=None, end=None, force=False):
		duration = self.full_mix_audio.duration
		start_sec = start if start is not None else 0.0
		end_sec = end if end is not None else duration

		start_frame = int(start_sec * FPS)
		end_frame = int(end_sec * FPS)

		os.makedirs(self.build_folder, exist_ok=True)

		for frame in range(start_frame, end_frame):
			frame_path = os.path.join(self.build_folder, f"{frame:05d}.png")
			if not force and os.path.exists(frame_path):
				continue

			composite = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
			for element_name, element_data in self.visual_elements.items():
				try:
					visualizer = element_data["visualizer"]
					position = element_data["position"]
					element_img = visualizer.frame(frame)
					composite.paste(element_img, position, element_img)
				except Exception as e:
					print(f"Error rendering {element_name} at frame {frame}: {e}")

			composite.save(frame_path)

		return start_frame, end_frame

	def export(self, filename, start=None, end=None, force=False):
		os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)

		start_frame, end_frame = self.render_frames(start, end, force)

		overlay_input = ffmpeg.input(
			os.path.join(self.build_folder, "%05d.png"),
			framerate=FPS,
			start_number=start_frame
		)

		if self.background is not None:
			bg_path = self.background.lower()
			if bg_path.endswith((".png", ".jpg", ".jpeg")):
				bg_stream = ffmpeg.input(self.background, loop=1, framerate=FPS)
			else:
				bg_stream = ffmpeg.input(self.background, stream_loop=-1)
			video = bg_stream.overlay(overlay_input)
			video = video.filter("format", pix_fmts="yuv420p")
		else:
			video = overlay_input.filter("format", pix_fmts="yuv420p")

		if start is None and end is None:
			mp3_path = os.path.join(self.song.album.title, f"{self.song.title}.mp3")
			audio_input = ffmpeg.input(mp3_path)['a']
			acodec = 'copy'
		else:
			audio_input = (
				ffmpeg.input(self.full_mix_audio.filepath)
				.filter('atrim', start=start, end=end)
				.filter('asetpts', 'PTS-STARTPTS')
				.output('pipe:', format='mp3', acodec='libmp3lame', ar=48000, audio_bitrate='192k')
			)
			acodec = 'copy'

		out_kwargs = {
			'vcodec': 'libx264',
			'acodec': acodec,
		}
		if start is not None or end is not None:
			out_kwargs['vframes'] = end_frame - start_frame

		ffmpeg.output(video, audio_input, filename, **out_kwargs).run(overwrite_output=True)

		print(f"Exported: {filename}")
