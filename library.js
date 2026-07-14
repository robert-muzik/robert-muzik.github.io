import WaveSurfer from '/wavesurfer/wavesurfer.esm.js';

export class Album {
	constructor(title, description) {
		this.title = title;
		this.description = description;
		this.songs = [];
	}
}

export class Song {
	constructor(title, samples, album, uuid, model, version) {
		this.title = title;
		this.samples = samples;
		this.duration = samples / 48000.0;
		this.album = album;
		this.uuid = uuid || '';
		this.model = model;
		this.version = version;
	}
}

export class Sound {
	constructor(song, start, end) {
		this.song = song;
		this.start = start;
		this.end = end;
	}
}

export class Library {
	constructor() {
		this.albums = [];
		this.songs = [];
		this.sounds = [];
	}

	async load() {
		const songResponse = await fetch('/library.json');
		if (!songResponse.ok) {
			throw new Error(`Failed to fetch library data: ${songResponse.statusText}`);
		}
		const json = await songResponse.json();

		this.albums = json.albums.map(albumData => {
			const album = new Album(albumData.title, albumData.description);
			album.songs = albumData.songs.map(songData => {
				const song = new Song(
					songData.title,
					songData.samples,
					album,
					songData.uuid,
					songData.model,
					songData.version
				);
				this.songs.push(song);
				return song;
			});
			return album;
		});

		try {
			const soundResponse = await fetch('/sounds.json');
			if (soundResponse.ok) {
				const soundsData = await soundResponse.json();
				this.sounds = soundsData.map(item => {
					const song = this.songs.find(s => s.uuid === item.uuid);
					if (song) {
						return new Sound(song, item.start, item.end);
					}
					return null;
				}).filter(s => s !== null);
			}
		} catch (e) {
			this.sounds = [];
		}
	}

	getSong(uuid) {
		return this.songs.find(s => s.uuid === uuid) || null;
	}
}

export class LibraryDisplay {
	constructor(container) {
		this.container = container;
		const templateSource = document.getElementById('album-template').innerHTML;
		this.template = Handlebars.compile(templateSource);
	}

	render(data) {
		this.container.innerHTML = this.template(data);
	}
}

export class Player {
	constructor(container, library) {
		this.container = container;
		this.library = library;
		this.currentSong = null;

		this.titleEl = container.querySelector('#player-track');
		this.albumEl = container.querySelector('#player-album');
		this.modelEl = container.querySelector('#player-model');
		this.versionEl = container.querySelector('#player-version');
		this.downloadEl = container.querySelector('#player-download');
		this.imageEl = container.querySelector('#player-image');
		this.timeEl = container.querySelector('#player-time');

		this.wavesurfer = WaveSurfer.create({
			container: '#player-waveform',
			height: 'auto',
			waveColor: '#8b7a94',
			progressColor: '#5e4b6b',
			cursorColor: 'transparent',
			barWidth: 2,
			barRadius: 3,
			responsive: true,
		});

		this.wavesurfer.on('finish', () => this._onEnded());
		this.wavesurfer.on('ready', () => {
			if (this._playOnReady) {
				this.wavesurfer.play();
				this._playOnReady = false;
				if (this._rafId === null) {
					this._rafId = requestAnimationFrame(this._tick);
				}
			}
		});

		this._playOnReady = false;
		this._tick = this._tick.bind(this);
		this._rafId = null;
	}

	play(song) {
		this.currentSong = song;

		this.titleEl.textContent = song.title;
		this.albumEl.textContent = song.album.title;
		this.modelEl.textContent = song.model || '';
		this.versionEl.textContent = song.version || '';
		this.imageEl.src = '/gfx/' + song.album.title + '.png';

		const url = '/' + song.album.title + '/' + song.title + '.mp3';
		this.downloadEl.href = url;
		this.downloadEl.textContent = '📥';

		this.wavesurfer.load(url);
		this._playOnReady = true;
	}

	togglePlay() {
		if (!this.currentSong) return;
		this.wavesurfer.playPause();
	}

	update() {
		if (!this.currentSong) return;

		const elapsed = this.wavesurfer.getCurrentTime();
		const total = this.wavesurfer.getDuration();

		if (isNaN(elapsed) || isNaN(total)) {
			this.timeEl.textContent = '';
		} else {
			const fmt = (s) => {
				const m = Math.floor(s / 60);
				const sec = Math.floor(s % 60);
				return m + ':' + sec.toString().padStart(2, '0');
			};
			this.timeEl.textContent = fmt(elapsed) + ' / ' + fmt(total);
		}
	}

	_tick() {
		this.update();
		if (this.wavesurfer.isPlaying()) {
			this._rafId = requestAnimationFrame(this._tick);
		} else {
			this._rafId = null;
		}
	}

	_nextSong() {
		if (!this.currentSong) return null;

		const albums = this.library.albums;
		for (let i = 0; i < albums.length; i++) {
			const album = albums[i];
			const songIndex = album.songs.indexOf(this.currentSong);
			if (songIndex === -1) continue;

			if (songIndex + 1 < album.songs.length) {
				return album.songs[songIndex + 1];
			}
			if (i + 1 < albums.length) {
				return albums[i + 1].songs[0] || null;
			}
			return null;
		}
		return null;
	}

	_onEnded() {
		const next = this._nextSong();
		if (next) {
			this.play(next);
		}
	}
}
