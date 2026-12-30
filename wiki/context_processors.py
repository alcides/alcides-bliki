import logging
import os
from threading import Lock, Thread
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

from django.core.cache import cache

from .models import ListeningHistory, Page


logger = logging.getLogger(__name__)

BGG_USER = "alcides"

_activity_refresh_lock = Lock()
_activity_refreshes = set()
_ACTIVITY_FRESH_SECONDS = 15 * 60
_ACTIVITY_STALE_SECONDS = 24 * 60 * 60
_ACTIVITY_RETRY_SECONDS = 60


def _recent_bgg_plays():
    token = os.environ.get("BGG_API_TOKEN")
    if not token:
        return None

    request = Request(
        f"https://boardgamegeek.com/xmlapi2/plays?{urlencode({'username': BGG_USER, 'subtype': 'boardgame'})}",
        headers={"Authorization": f"Bearer {token}"},
    )
    try:
        with urlopen(request, timeout=5) as response:
            root = ElementTree.parse(response).getroot()
        collection_request = Request(
            f"https://boardgamegeek.com/xmlapi2/collection?{urlencode({'username': BGG_USER, 'stats': 1})}",
            headers={"Authorization": f"Bearer {token}"},
        )
        with urlopen(collection_request, timeout=5) as response:
            collection = ElementTree.parse(response).getroot()
        ratings = {
            item.get("objectid"): item.find("stats/rating").get("value")
            for item in collection.findall("item")
            if item.find("stats/rating") is not None
            and item.find("stats/rating").get("value") != "N/A"
        }
        plays = []
        seen_games = set()
        for play in root.findall("./play"):
            item = play.find("item")
            if item is None or item.get("objectid") in seen_games:
                continue
            seen_games.add(item.get("objectid"))
            plays.append({
                "name": item.get("name"),
                "url": f"https://boardgamegeek.com/boardgame/{item.get('objectid')}/",
                "rating": ratings.get(item.get("objectid")),
            })
            if len(plays) == 13:
                break
        return plays
    except (ElementTree.ParseError, OSError, ValueError) as error:
        logger.warning("Could not retrieve BoardGameGeek activity: %s", error)
        return None


def _refresh_activity(key, fetcher):
    """Refresh outside the request, keeping the last good value on failure."""
    try:
        value = fetcher()
        if value is not None:
            cache.set(key, value or False, _ACTIVITY_STALE_SECONDS)
        cache.set(
            f"{key}:fresh", True,
            _ACTIVITY_FRESH_SECONDS if value is not None else _ACTIVITY_RETRY_SECONDS,
        )
    except Exception as error:
        logger.warning("Activity refresh failed for %s (%s)", key, type(error).__name__)
        cache.set(f"{key}:fresh", True, _ACTIVITY_RETRY_SECONDS)
    finally:
        with _activity_refresh_lock:
            _activity_refreshes.discard(key)


def _cached_activity(key, fetcher):
    """Return immediately; only one refresh per provider runs in each worker."""
    value = cache.get(key)
    fresh_key = f"{key}:fresh"
    if cache.get(fresh_key) is None:
        with _activity_refresh_lock:
            if key not in _activity_refreshes and cache.get(fresh_key) is None:
                _activity_refreshes.add(key)
                try:
                    Thread(target=_refresh_activity, args=(key, fetcher), daemon=True).start()
                except RuntimeError:
                    _activity_refreshes.discard(key)
                    cache.set(fresh_key, True, _ACTIVITY_RETRY_SECONDS)
                    logger.warning("Could not start activity refresh for %s", key)
    return value or None


def blogroll(request):
	"""Make the editable blog-roll page available to shared templates."""
	return {
		'blogroll_page': Page.objects.filter(
			slug__in=('blogroll', '/blogroll'),
		).first(),
	}


def current_activity(request):
    """Expose recent listening and playing activity to the shared footer."""
    return {
        "lastfm_tracks": ListeningHistory.objects.filter(pk=1).values_list("tracks", flat=True).first(),
        "bgg_plays": _cached_activity("bgg-recent-plays", _recent_bgg_plays),
    }
