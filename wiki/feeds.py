from django.contrib.syndication.views import Feed
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from .models import Page, Language, Tag


NUMBER_OF_ITEMS = 10

class WikiFeed(Feed):
    link = "/"
    description = "A Maelstrom of Ideas, Code and Politics"
    title_template = 'feeds/title.html'
    description_template = 'feeds/description.html'
    utm_source = "rss"

    def item_link(self, obj):
        return "/%s?utm_source=%s" % (obj.slug, self.utm_source)
        
    def item_title(self, obj):
        return "%s" % obj.title
        
    def item_description(self,obj):
        return "%s" % obj.text
        
    def item_author_name(self, obj):
        full_name = obj.author.get_full_name()
        return full_name or obj.author.username

    def item_pubdate(self, obj):
        return obj.pubdate


class English(WikiFeed):
    title = "Alcides Fonseca (english feed)"
    utm_source = "rss_en"

    def items(self):
        en = Language.objects.get(code="en")
        return Page.objects.filter(lang=en).exclude(pubdate=None).exclude(pubdate__gt=timezone.now()).order_by('-pubdate')[:NUMBER_OF_ITEMS]

        
class Portuguese(WikiFeed):
    title = "Alcides Fonseca (feed em Portugues)"
    utm_source = "rss_pt"

    def items(self):
        pt = Language.objects.get(code="pt")
        return Page.objects.filter(lang=pt).exclude(pubdate=None).exclude(pubdate__gt=timezone.now()).order_by('-pubdate')[:NUMBER_OF_ITEMS]

        
class All(WikiFeed):
    title = "Alcides Fonseca"
    utm_source = "rss_all"

    def items(self):
        return Page.objects.exclude(pubdate=None).exclude(pubdate__gt=timezone.now()).order_by('-pubdate')[:NUMBER_OF_ITEMS]


class TagFeed(WikiFeed):
    utm_source = "rss_tag"

    def get_object(self, request, slug):
        return get_object_or_404(Tag, slug=slug)

    def title(self, tag):
        return f"Alcides Fonseca — {tag.name}"

    def link(self, tag):
        return reverse('tag_page_list', kwargs={'slug': tag.slug})

    def description(self, tag):
        return f"Latest posts in {tag.name} by Alcides Fonseca."

    def items(self, tag):
        return Page.objects.filter(
            tags=tag,
            pubdate__lte=timezone.now(),
        ).select_related('author').order_by('-pubdate', '-pk')[:NUMBER_OF_ITEMS]

    def item_link(self, obj):
        return f"{obj.get_absolute_url()}?utm_source={self.utm_source}"
