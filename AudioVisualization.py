import colorsys
import numpy as np
from scipy.io import wavfile
from scipy.fft import fft
from scipy.signal import get_window
from PIL import Image, ImageDraw, ImageFont
import os


class Audio:
	def __init__(self, filepath):
		self.filepath = filepath
		self.data = []
		self.sample_rate = 0
		self.duration = 0
		self.load()

	def load(self):
		self.sample_rate, audio_data = wavfile.read(self.filepath)
		if len(audio_data.shape) == 1:
			self.data = [audio_data]
		else:
			self.data = [audio_data[:, 0], audio_data[:, 1]]
		max_val = np.iinfo(audio_data.dtype).max
		for i in range(len(self.data)):
			self.data[i] = self.data[i].astype(np.float32) / max_val
		self.duration = len(self.data[0]) / self.sample_rate

	def channel(self, n):
		return self.data[n]

	def mono(self):
		return np.mean(self.data, axis=0)


class FrequencyMonitor:
	def __init__(self, audio, fps, size=(286, 60), padding=2, bars=12, levels=10):
		self.audio = audio
		self.fps = fps
		self.width, self.height = size
		self.padding = padding
		self.bars = bars
		self.levels = levels
		self.data = []
		self.led_width = (self.width - (self.bars - 1) * self.padding) // self.bars
		self.led_height = (self.height - (self.levels - 1) * self.padding) // self.levels
		self.analyze()

	def analyze(self):
		self.data = []
		for frame in range(int(self.audio.duration * self.fps)):
			self.data.append(self._analyze(frame))

	def _analyze(self, frame):
		fps = self.fps
		sample_rate = self.audio.sample_rate
		bars = self.bars
		samples_per_frame = int(sample_rate / fps)
		fft_size = 2048
		freq_bands = self._create_log_bands(fft_size, sample_rate, bars)
		window = get_window('hann', fft_size)
		pos = frame * samples_per_frame
		channel_data = self.audio.channel(0)
		if pos + fft_size <= len(channel_data):
			chunk = channel_data[pos:pos + fft_size].astype(float)
			windowed = chunk * window
			spectrum = fft(windowed)
			magnitude = np.abs(spectrum[:fft_size // 2]) / 8
			db_spectrum = 20 * np.log10(magnitude + 1e-10)
			band_levels = []
			for i in range(bars):
				start_bin = freq_bands[i]
				end_bin = freq_bands[i + 1]
				if end_bin > start_bin:
					band_magnitude = np.mean(db_spectrum[start_bin:end_bin])
				else:
					band_magnitude = -80
				band_levels.append(band_magnitude)
			return band_levels
		return [-80] * bars

	def _create_log_bands(self, fft_size, sample_rate, num_bands):
		min_freq = 20
		max_freq = 16000
		log_min = np.log10(min_freq)
		log_max = np.log10(max_freq)
		freq_points = np.logspace(log_min, log_max, num_bands + 1)
		bin_width = sample_rate / fft_size
		band_bins = [int(f / bin_width) for f in freq_points]
		band_bins = [min(b, fft_size // 2 - 1) for b in band_bins]
		return band_bins

	def _db_to_level(self, db_value):
		min_db = -30
		max_db = 0
		db_value = max(min_db, min(max_db, db_value))
		db_range = max_db - min_db
		normalized = ((db_value - min_db) / db_range) ** 0.5
		level = int(normalized * self.levels)
		return max(0, min(self.levels - 1, level))

	def colors(self, levels):
		color_list = []
		for i in range(levels):
			if i < 0.4 * levels:
				h = 120 - (i / (0.4 * levels)) * 60
			elif i < 0.7 * levels:
				h = 60 - ((i - 0.4 * levels) / (0.3 * levels)) * 30
			else:
				h = 30 - ((i - 0.7 * levels) / (0.3 * levels)) * 30
			r, g, b = colorsys.hsv_to_rgb(h / 360, 1.0, 1.0)
			r, g, b = int(r * 255), int(g * 255), int(b * 255)
			color_list.append((r << 16) | (g << 8) | b)
		return color_list

	def darken_color(self, color, factor=0.5):
		r = int(((color >> 16) & 0xFF) * factor)
		g = int(((color >> 8) & 0xFF) * factor)
		b = int((color & 0xFF) * factor)
		return (r << 16) | (g << 8) | b

	def frame(self, frame):
		led_width, led_height = self.led_width, self.led_height
		total_width = self.bars * (led_width + self.padding)
		total_height = self.levels * (led_height + self.padding)
		img = Image.new('RGBA', (total_width, total_height))
		draw = ImageDraw.Draw(img)
		channel_data = self.data[frame]
		color_gradient = self.colors(self.levels)
		for bar_index in range(self.bars):
			db_value = channel_data[bar_index]
			level = self._db_to_level(db_value)
			x1 = bar_index * (led_width + self.padding)
			x2 = x1 + led_width
			for led_index in range(self.levels):
				y1 = (self.levels - 1 - led_index) * (led_height + self.padding)
				y2 = y1 + led_height
				color_hex = color_gradient[led_index]
				if led_index <= level:
					color = (color_hex >> 16, (color_hex >> 8) & 0xFF, color_hex & 0xFF)
				else:
					darkened = self.darken_color(color_hex)
					color = (darkened >> 16, (darkened >> 8) & 0xFF, darkened & 0xFF)
				draw.rectangle([x1, y1, x2, y2], fill=color)
		return img


class TrackDisplay:
	def __init__(self, audio, fps, size, bar_width=1,
				 color=(255, 255, 255, 255),
				 background_color=(0, 0, 0, 0),
				 border=None):
		self.color = color
		self.background_color = background_color
		self.border = border
		self.audio = audio
		self.fps = fps
		self.width, self.height = size
		self.bar_width = bar_width
		self.WINDOW = 10
		self.pixel_duration = self.WINDOW / self.width
		audio_data = self.audio.mono()
		sample_rate = self.audio.sample_rate
		samples_per_pixel = int(sample_rate * self.pixel_duration)
		self.data = []
		for i in range(0, len(audio_data), samples_per_pixel):
			block = audio_data[i:i + samples_per_pixel]
			if len(block) > 0:
				val = np.sqrt(np.mean(block**2))
				self.data.append(val)
		if self.data:
			max_val = max(self.data)
			if max_val > 0:
				self.data = [x / max_val for x in self.data]

	def frame(self, frame):
		current_time = frame / self.fps
		window_start = current_time - (self.WINDOW / 2)
		img = Image.new('RGBA', (self.width, self.height), self.background_color)
		draw = ImageDraw.Draw(img)
		center_y = self.height // 2
		start_index = int(window_start / self.pixel_duration)
		for x in range(self.width):
			data_idx = start_index + x
			if 0 <= data_idx < len(self.data):
				amplitude = self.data[data_idx]
				bar_height = int(amplitude * self.height * 0.8)
				y1 = center_y - bar_height // 2
				y2 = center_y + bar_height // 2
				draw.line([x, y1, x, y2], fill=self.color, width=self.bar_width)
		progress_x = self.width // 2
		draw.line([progress_x, 0, progress_x, self.height], fill=(255, 0, 0, 192), width=1)
		if self.border is not None:
			draw.rectangle([0, 0, self.width - 2, self.height - 2],
						   outline=self.border, width=4)
		return img


class TimeDisplay:
	def __init__(self, audio, fps, size=(180, 40), color=(255, 255, 255), bg_color=(0, 0, 0, 0)):
		self.audio = audio
		self.fps = fps
		self.width, self.height = size
		self.color = color
		self.bg_color = bg_color
		try:
			self.font = ImageFont.truetype("fonts/Ubuntu-Regular.ttf", self.height - 15)
		except:
			self.font = ImageFont.load_default()

	def frame(self, frame):
		img = Image.new('RGBA', (self.width, self.height), self.bg_color)
		draw = ImageDraw.Draw(img)
		current_time = frame / self.fps
		minutes = int(current_time // 60)
		seconds = int(current_time % 60)
		milliseconds = int((current_time - int(current_time)) * 1000)
		time_str = f"{minutes:02d}:{seconds:02d}.{milliseconds:03d}"
		bbox = draw.textbbox((0, 0), time_str, font=self.font)
		text_width = bbox[2] - bbox[0]
		text_height = bbox[3] - bbox[1]
		x = (self.width - text_width) // 2
		y = (self.height - text_height) // 2
		draw.text((x, y), time_str, fill=self.color, font=self.font)
		return img


class MultiTrackDisplay:
	COLOR_MAP = {
		"Lead Vocals": (132, 72, 96, 255),
		"Backing Vocals": (120, 120, 60, 255),
		"Backup Vocals": (120, 120, 60, 255),
		"Drums": (72, 96, 72, 255),
		"Percussion": (102, 126, 66, 255),
		"Bass": (126, 90, 54, 255),
		"Guitar": (102, 66, 30, 255),
		"Synth": (72, 96, 126, 255),
		"Other": (102, 126, 102, 255),
	}

	def __init__(self, audios, fps, size):
		self.audios = audios
		self.fps = fps
		self.width, self.height = size
		self.gap = 6
		n = len(audios)
		self.track_height = (self.height - self.gap * (n - 1)) // n
		self.tracks = []
		for audio in audios:
			filename = os.path.basename(audio.filepath)
			color = (255, 255, 255, 255)
			for key, col in self.COLOR_MAP.items():
				if key.lower() in filename.lower():
					color = col
					break
			self.tracks.append(
				TrackDisplay(audio, fps, (self.width, self.track_height), border=color)
			)

	def frame(self, frame):
		canvas = Image.new('RGBA', (self.width, self.height))
		y = 0
		for td in self.tracks:
			track_img = td.frame(frame)
			canvas.paste(track_img, (0, y))
			y += self.track_height + self.gap
		return canvas
