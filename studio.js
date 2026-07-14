import WaveSurfer from '/wavesurfer/wavesurfer.esm.js';
import Regions from '/wavesurfer/plugins/regions.esm.js';

export class SoundEditor {
	constructor(container, sound) {
		this.container = container;
		this.sound = sound;

		this._setInitialZoom();
		this.zoom = Math.min(this.minZoom + 1, 8);
		const visibleDuration = 480 / Math.pow(2, this.zoom);
		const pxPerSec = container.clientWidth / visibleDuration;

		this.regions = Regions.create();

		this.wavesurfer = WaveSurfer.create({
			container: container,
			waveColor: '#8b7a94',
			progressColor: '#5e4b6b',
			height: 200,
			barWidth: 2,
			barRadius: 3,
			minPxPerSec: pxPerSec,
			autoScroll: false,
			plugins: [ this.regions ],
		});

		const url = `/cache/${sound.song.uuid}.wav`;
		this.wavesurfer.load(url);

		this.wavesurfer.on('ready', () => {
			this._placeMarkers();
		});

		this.regions.on('region-out', (region) => {
			if (region === this.loopRegion) {
				region.play();
			}
		});
	}

	_setInitialZoom() {
		const songDurationSec = this.sound.song.samples / 48000;
		let z = 0;
		while (z < 8 && 480 / Math.pow(2, z + 1) >= songDurationSec) {
			z++;
		}
		this.minZoom = z;
	}

	_placeMarkers() {
		const startSec = this.sound.start / 48000;
		const endSec = this.sound.end / 48000;

		this.loopRegion = this.regions.addRegion({
			start: startSec,
			end: endSec,
			color: 'rgba(0, 255, 0, 0.2)',
			drag: false,
			resize: true,
			id: 'loop',
		});
	}

	togglePlay() {
		if (this.wavesurfer.isPlaying()) {
			this.wavesurfer.pause();
		} else {
			this.loopRegion.play();
		}
	}

	zoomIn() {
		if (this.zoom < 10) {
			this.zoom++;
			this.update();
		}
	}

	zoomOut() {
		if (this.zoom > this.minZoom) {
			this.zoom--;
			this.update();
		}
	}

	update() {
		const visibleDuration = 480 / Math.pow(2, this.zoom);
		const pxPerSec = this.container.clientWidth / visibleDuration;
		this.wavesurfer.setOptions({ minPxPerSec: pxPerSec });
	}
}
