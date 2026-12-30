from urllib.request import urlopen
from xml.etree import ElementTree

from django.core.management.base import BaseCommand, CommandError

from wiki.models import ListeningHistory


class Command(BaseCommand):
    help = "Refresh the footer from the public recent-tracks RSS feed."

    def handle(self, *args, **options):
        try:
            with urlopen("https://lfm.xiffy.nl/alcidesfonseca", timeout=15) as response:
                root = ElementTree.parse(response)
        except (OSError, ElementTree.ParseError) as error:
            raise CommandError(f"Could not read the listening feed: {error}") from error

        tracks = []
        seen = set()
        namespace = {"lfm": "https://www.last.fm/api"}
        for item in root.findall("./channel/item"):
            name = item.findtext("lfm:track", "", namespace).strip()
            artist = item.findtext("lfm:artist", "", namespace).strip()
            url = item.findtext("link", "").strip()
            if not name or not artist or not url.startswith("https://www.last.fm/music/"):
                continue
            if (name, artist) in seen:
                continue
            seen.add((name, artist))
            tracks.append({"name": name, "artist": artist, "url": url})
            if len(tracks) == 13:
                break

        if not tracks:
            raise CommandError("No usable tracks in the listening feed.")
        ListeningHistory.objects.update_or_create(pk=1, defaults={"tracks": tracks})
        self.stdout.write(f"Saved {len(tracks)} recent tracks.")
