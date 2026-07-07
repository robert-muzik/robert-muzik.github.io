import WaveSurfer from './wavesurfer/wavesurfer.esm.js';

Handlebars.registerHelper('formatDuration', function(seconds) {
	if (typeof seconds !== 'number' || isNaN(seconds)) return '';
	const mins = Math.floor(seconds / 60);
	const secs = Math.floor(seconds % 60);
	return mins + ':' + secs.toString().padStart(2, '0');
});

class Album {
	constructor(title, description) {
		this.title = title;
		this.description = description;
		this.tracks = [];
	}
}

class Track {
	constructor(title, duration, album, model, version) {
		this.title = title;
		this.duration = duration;
		this.album = album;
		this.model = model;
		this.version = version;
	}
}

class Library {
	constructor() {
		this.albums = [];
	}

	async load() {
		const response = await fetch('/library.json');
		if (!response.ok) {
			throw new Error(`Failed to fetch library data: ${response.statusText}`);
		}
		const json = await response.json();

		this.albums = json.albums.map(albumData => {
			const album = new Album(albumData.title, albumData.description);
			album.tracks = albumData.tracks.map(trackData =>
				new Track(
					trackData.title,
					trackData.duration,
					album,
					trackData.model,
					trackData.version
				)
			);
			return album;
		});
	}
}

class LibraryDisplay {
	constructor(container) {
		this.container = container;
		const templateSource = document.getElementById('album-template').innerHTML;
		this.template = Handlebars.compile(templateSource);
	}

	render(data) {
		this.container.innerHTML = this.template(data);
	}
}

class Player {
	constructor(container, library) {
		this.container = container;
		this.library = library;
		this.currentTrack = null;

		// DOM elements
		this.titleEl = container.querySelector('#player-track');
		this.albumEl = container.querySelector('#player-album');
		this.modelEl = container.querySelector('#player-model');
		this.versionEl = container.querySelector('#player-version');
		this.downloadEl = container.querySelector('#player-download');
		this.imageEl = container.querySelector('#player-image');
		this.timeEl = container.querySelector('#player-time');

		// WaveSurfer setup
		this.wavesurfer = WaveSurfer.create({
			container: '#player-waveform',
			height: 'auto',
			waveColor: '#8b7a94',      // matches --subheading (violet)
			progressColor: '#5e4b6b',  // matches --heading
			cursorColor: 'transparent',
			barWidth: 2,
			barRadius: 3,
			responsive: true,
		});

		// Replace Audio events with WaveSurfer events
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

	play(track) {
		this.currentTrack = track;

		// Static metadata
		this.titleEl.textContent = track.title;
		this.albumEl.textContent = track.album.title;
		this.modelEl.textContent = track.model || '';
		this.versionEl.textContent = track.version || '';
		this.imageEl.src = '/' + track.album.title + '.png';

		// Download link
		const url = '/' + track.album.title + '/' + track.title + '.mp3';
		this.downloadEl.href = url;
		this.downloadEl.textContent = '📥';

		// Load audio into WaveSurfer
		this.wavesurfer.load(url);
		this._playOnReady = true; // will auto‑play when ready
	}

	togglePlay() {
		if (!this.currentTrack) return;
		this.wavesurfer.playPause();
	}

	update() {
		if (!this.currentTrack) return;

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

	_nextTrack() {
		if (!this.currentTrack) return null;

		const albums = this.library.albums;
		for (let i = 0; i < albums.length; i++) {
			const album = albums[i];
			const trackIndex = album.tracks.indexOf(this.currentTrack);
			if (trackIndex === -1) continue;

			// Next track in the same album
			if (trackIndex + 1 < album.tracks.length) {
				return album.tracks[trackIndex + 1];
			}
			// First track of the next album
			if (i + 1 < albums.length) {
				return albums[i + 1].tracks[0] || null;
			}
			// End of library
			return null;
		}
		return null;
	}

	_onEnded() {
		const next = this._nextTrack();
		if (next) {
			this.play(next);
		}
	}
}

// Helper to find a Track by album and track title
function findTrack(library, albumTitle, trackTitle) {
	const album = library.albums.find(a => a.title === albumTitle);
	return album ? album.tracks.find(t => t.title === trackTitle) : null;
}

async function init() {
	try {
		const library = new Library();
		await library.load();

		const appDiv = document.getElementById('app');
		const display = new LibraryDisplay(appDiv);
		display.render({ albums: library.albums });

		// Player setup
		const playerContainer = document.getElementById('player');
		const player = new Player(playerContainer, library);

		// Delegate click events for track links
		appDiv.addEventListener('click', (event) => {
			const link = event.target.closest('a[data-track]');
			if (!link) return;
			event.preventDefault();

			const albumTitle = link.dataset.album;
			const trackTitle = link.dataset.track;
			const track = findTrack(library, albumTitle, trackTitle);
			if (track) {
				player.play(track);
			}
		});
	} catch (error) {
		console.error('Error initializing library:', error);
	}
}

document.addEventListener('DOMContentLoaded', init);
