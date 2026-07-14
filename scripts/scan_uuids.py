import re
from Library import Library
from Media import read_id3_tags

library = Library()
library.load()

for track in library.tracks:
    mp3_path = f"{track.album.title}/{track.title}.mp3"
    try:
        tags = read_id3_tags(mp3_path)
        comment = tags.get('comments', '')
        # Extract the id=... part
        match = re.search(r'id=([a-f0-9\-]+)', comment)
        if match:
            uuid = match.group(1)
            print(f"{uuid}  {mp3_path}")
        else:
            print(f"(no id)  {mp3_path}")
    except Exception as e:
        print(f"(error)  {mp3_path}: {e}")