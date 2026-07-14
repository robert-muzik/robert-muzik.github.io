import os
import ffmpeg

for root, dirs, files in os.walk("."):
    for file in files:
        if file.lower().endswith(".mp3"):
            filepath = os.path.join(root, file)
            try:
                probe = ffmpeg.probe(filepath)
                duration = float(probe['format']['duration'])
                print(f"{file}: {duration:.2f}")
            except Exception as e:
                print(f"{file}: ERROR - {e}")