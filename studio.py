import os
import json
import ffmpeg
from flask import Flask, render_template, request, send_file, redirect, url_for
from Library import Library
from Video import Video

app = Flask(__name__, template_folder='.')

def mmss(seconds):
	m = int(seconds) // 60
	s = int(seconds) % 60
	return f"{m}:{s:02d}"

app.jinja_env.filters['mmss'] = mmss

YOUTUBE_LANDSCAPE = {
	"size": (1280, 720),
	"left_frequency_monitor":  {"x": 20,  "y": 640, "width": 610, "height": 60, "bars": 12, "levels": 10},
	"right_frequency_monitor": {"x": 650, "y": 640, "width": 610, "height": 60, "bars": 12, "levels": 10},
	"waveform_display":		{"x": 20,  "y": 20,  "width": 1240, "height": 620},
	"time_display":			{"x": 1080, "y": 20,  "width": 180,  "height": 40},
}

TIKTOK_VERTICAL = {
	"size": (720, 1280),
	"left_frequency_monitor":  {"x": 150, "y": 897, "width": 200, "height": 60, "bars": 12, "levels": 10},
	"right_frequency_monitor": {"x": 370, "y": 897, "width": 200, "height": 60, "bars": 12, "levels": 10},
	"waveform_display":		{"x": 150, "y": 192, "width": 420, "height": 655},
	"time_display":			{"x": 270, "y": 847, "width": 180, "height": 40},
}

@app.route('/')
def index():
	library = Library()
	library.load()
	return render_template('studio.html', albums=library.albums)


@app.route('/sound/<uuid>')
def sound_editor(uuid):
	library = Library()
	library.load()
	song = library.search(uuid)
	if song is None:
		return "Song not found", 404
	return render_template('manage.html', song=song)


@app.route('/save_sound/<uuid>', methods=['POST'])
def save_sound(uuid):
	start_str = request.form.get('start', '0')
	end_str = request.form.get('end', '0')
	try:
		start = int(start_str)
		end = int(end_str)
	except ValueError:
		return "Invalid start/end values", 400

	sounds_data = []
	if os.path.exists('sounds.json'):
		with open('sounds.json', 'r', encoding='utf-8') as f:
			sounds_data = json.load(f)

	found = False
	for item in sounds_data:
		if item['uuid'] == uuid:
			item['start'] = start
			item['end'] = end
			found = True
			break
	if not found:
		sounds_data.append({'uuid': uuid, 'start': start, 'end': end})

	with open('sounds.json', 'w', encoding='utf-8') as f:
		json.dump(sounds_data, f, indent=2)

	return redirect(url_for('sound_editor', uuid=uuid))


@app.route('/cache/<uuid>.wav')
def serve_cache_wav(uuid):
	library = Library()
	library.load()
	song = library.search(uuid)
	if song is None:
		return "Song not found", 404

	mp3_path = os.path.join(song.album.title, f"{song.title}.mp3")
	cache_dir = "cache"
	os.makedirs(cache_dir, exist_ok=True)
	wav_path = os.path.join(cache_dir, f"{uuid}.wav")

	if not os.path.exists(wav_path):
		ffmpeg.input(mp3_path).output(wav_path).run(overwrite_output=True)

	return send_file(wav_path, mimetype='audio/wav')


@app.route('/generate_video/landscape/<uuid>')
def generate_landscape(uuid):
	library = Library()
	library.load()
	song = library.search(uuid)
	if song is None:
		return "Track not found", 404
	video = Video(song, YOUTUBE_LANDSCAPE, background=None)
	output_path = os.path.join("output", f"{song.title}_landscape.mp4")
	video.export(output_path, force=False)
	return redirect(url_for('index'))


@app.route('/generate_video/landscape/<uuid>/force')
def generate_landscape_force(uuid):
	library = Library()
	library.load()
	song = library.search(uuid)
	if song is None:
		return "Track not found", 404
	video = Video(song, YOUTUBE_LANDSCAPE, background=None)
	output_path = os.path.join("output", f"{song.title}_landscape.mp4")
	video.export(output_path, force=True)
	return redirect(url_for('index'))


@app.route('/generate_video/vertical/<uuid>')
def generate_vertical(uuid):
	library = Library()
	library.load()
	song = library.search(uuid)
	if song is None:
		return "Track not found", 404
	video = Video(song, TIKTOK_VERTICAL, background=None)
	output_path = os.path.join("output", f"{song.title}_vertical.mp4")
	video.export(output_path, force=False)
	return redirect(url_for('index'))


@app.route('/generate_video/vertical/<uuid>/force')
def generate_vertical_force(uuid):
	library = Library()
	library.load()
	song = library.search(uuid)
	if song is None:
		return "Track not found", 404
	video = Video(song, TIKTOK_VERTICAL, background=None)
	output_path = os.path.join("output", f"{song.title}_vertical.mp4")
	video.export(output_path, force=True)
	return redirect(url_for('index'))


@app.route('/<path:filename>')
def serve_file(filename):
	if not os.path.isfile(filename):
		return "File not found", 404
	return send_file(filename)

if __name__ == '__main__':
	app.run(debug=True)
