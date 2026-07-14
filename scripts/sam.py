import os
import tempfile
import wave
import ffmpeg
from Library import Library

library = Library()
library.load()

for song in library.songs:
    mp3_path = f"{song.album.title}/{song.title}.mp3"
    try:
        fd, tmp_wav = tempfile.mkstemp(suffix='.wav')
        os.close(fd)
        ffmpeg.input(mp3_path).output(tmp_wav).run(overwrite_output=True,
                                                    capture_stdout=True,
                                                    capture_stderr=True)

        with wave.open(tmp_wav, 'r') as wf:
            nframes = wf.getnframes()          # sample frames per channel

        print(f"{song.id} {nframes}")

        os.unlink(tmp_wav)

    except Exception as e:
        print(f"{song.id} ERROR: {e}")