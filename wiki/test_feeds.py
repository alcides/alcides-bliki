from datetime import timedelta
from xml.etree import ElementTree

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from wiki.models import Language, Page, Tag


class TagFeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user('feed-author', first_name='Feed', last_name='Author')
        cls.english = Language.objects.create(name='English', code='en')
        cls.portuguese = Language.objects.create(name='Portuguese', code='pt')
        cls.tag = Tag.objects.create(name='AI & Software', slug='ai-software')

    def make_page(self, title, pubdate, tagged=True, language=None):
        page = Page.objects.create(
            title=title, slug=f'blog/{title}', text='A post.',
            author=self.author, lang=language or self.english, pubdate=pubdate,
        )
        if tagged:
            page.tags.add(self.tag)
        return page

    def get_feed(self, tag=None):
        response = self.client.get(reverse('tag_feed', args=[(tag or self.tag).slug]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/rss+xml; charset=utf-8')
        return ElementTree.fromstring(response.content).find('channel')

    def test_feed_includes_only_published_category_posts_in_both_languages(self):
        now = timezone.now()
        older = self.make_page('older', now - timedelta(days=1))
        newer = self.make_page('newer', now, language=self.portuguese)
        self.make_page('draft', None)
        self.make_page('scheduled', now + timedelta(days=1))
        other_tag = Tag.objects.create(name='Travel', slug='travel')
        other_page = self.make_page('other-category', now, tagged=False)
        other_page.tags.add(other_tag)

        channel = self.get_feed()
        self.assertEqual(channel.findtext('title'), 'Alcides Fonseca — AI & Software')
        self.assertTrue(channel.findtext('link').endswith(reverse('tag_page_list', args=[self.tag.slug])))
        self.assertIn(self.tag.name, channel.findtext('description'))
        items = channel.findall('item')
        self.assertEqual([item.findtext('title') for item in items], [newer.title, older.title])
        self.assertTrue(items[0].findtext('link').endswith(f'{newer.get_absolute_url()}?utm_source=rss_tag'))
        self.assertEqual(items[0].findtext('{http://purl.org/dc/elements/1.1/}creator'), 'Feed Author')
        self.assertIsNotNone(items[0].find('pubDate'))
        self.assertEqual(
            [item.findtext('title') for item in self.get_feed(other_tag).findall('item')],
            [other_page.title],
        )

    def test_feed_is_limited_to_ten_most_recent_posts(self):
        now = timezone.now()
        for index in range(12):
            self.make_page(f'post-{index}', now - timedelta(days=index))
        self.assertEqual(
            [item.findtext('title') for item in self.get_feed().findall('item')],
            [f'post-{index}' for index in range(10)],
        )

    def test_empty_category_has_valid_feed_and_subscription_link(self):
        self.assertEqual(self.get_feed().findall('item'), [])
        response = self.client.get(reverse('tag_page_list', args=[self.tag.slug]))
        feed_url = reverse('tag_feed', args=[self.tag.slug])
        self.assertContains(response, f'<link rel="alternate" type="application/rss+xml" title="Alcides Fonseca — AI &amp; Software" href="{feed_url}" />', html=True)
        self.assertContains(response, f'<a href="{feed_url}" type="application/rss+xml">Subscribe to the RSS Feed for new AI &amp; Software posts.</a>', html=True)

    def test_category_subscription_is_present_on_later_pages_only_for_that_category(self):
        now = timezone.now()
        for index in range(21):
            self.make_page(f'post-{index}', now - timedelta(days=index))
        response = self.client.get(reverse('tag_page_list', args=[self.tag.slug]), {'page': 2})
        self.assertContains(response, 'Subscribe to the RSS Feed for new AI &amp; Software posts.')
        self.assertNotContains(self.client.get('/'), 'Subscribe to the RSS Feed for new')

    def test_unknown_category_returns_404(self):
        response = self.client.get(reverse('tag_feed', args=['missing']))
        self.assertEqual(response.status_code, 404)
