import json
import os

class Song:
	def __init__(self, album=None):
		self.title = ""
		self.album = album
		self.samples = 0
		self.uuid = ""
		self.model = ""
		self.model_version = ""
		if self.album is not None and self not in self.album.songs:
			self.album.songs.append(self)

	@property
	def duration(self):
		return self.samples / 48000.0


class Album:
	def __init__(self):
		self.title = ""
		self.description = ""
		self.model = ""
		self.model_version = ""
		self.songs = []
		self.sounds = []


class Sound:
	def __init__(self, song, start, end):
		self.song = song
		self.start = start
		self.end = end


class Library:
	def __init__(self):
		self.albums = []

	def load(self):
		with open('library.json', 'r', encoding='utf-8') as f:
			data = json.load(f)

		self.albums = []

		for album_data in data['albums']:
			album = Album()
			album.title = album_data['title']
			album.description = album_data.get('description', '')

			for song_data in album_data['songs']:
				song = Song(album=album)
				song.title = song_data['title']
				song.samples = song_data.get('samples', 0)
				song.uuid = song_data.get('uuid', '')
				song.model = song_data.get('model', '')
				song.model_version = song_data.get('version', '')

			self.albums.append(album)

		if os.path.exists('sounds.json'):
			with open('sounds.json', 'r', encoding='utf-8') as f:
				sounds_data = json.load(f)
			for item in sounds_data:
				uuid = item['uuid']
				start = item['start']
				end = item['end']
				song = self.search(uuid)
				if song:
					sound = Sound(song, start, end)
					song.album.sounds.append(sound)

	@property
	def songs(self):
		return [song for album in self.albums for song in album.songs]

	@property
	def sounds(self):
		return [sound for album in self.albums for sound in album.sounds]

	def search(self, value):
		for song in self.songs:
			if song.uuid == value or song.title == value:
				return song
		return None

	def __getitem__(self, uuid):
		return self.search(uuid)

	def __contains__(self, uuid):
		return self.search(uuid) is not None
