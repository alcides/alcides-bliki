from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from wiki.models import Language, Page, Tag


class CategorySelectorTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        author = User.objects.create_user('category-author')
        language = Language.objects.create(name='English', code='en')
        cls.top_tags = [
            Tag.objects.create(name=f'Topic {index}', slug=f'topic-{index}')
            for index in range(10)
        ]
        cls.music = Tag.objects.create(name='Music', slug='music')
        cls.empty = Tag.objects.create(name='Empty', slug='empty')
        now = timezone.now()
        for index, pubdate in enumerate((now, now, now, None, now + timedelta(days=1))):
            page = Page.objects.create(
                title=f'Post {index}', slug=f'blog/post-{index}',
                text='Post body.', author=author, lang=language, pubdate=pubdate,
            )
            page.tags.add(*(cls.top_tags if index < 2 else [cls.music]))

    def test_selected_category_outside_top_ten_is_added_and_highlighted(self):
        home = self.client.get('/')
        self.assertEqual(set(home.context['top_tags']), set(self.top_tags))

        response = self.client.get(reverse('tag_page_list', args=[self.music.slug]))
        tags = response.context['top_tags']
        self.assertEqual(set(tags[:10]), set(self.top_tags))
        self.assertEqual(tags[-1], self.music)
        self.assertEqual(tags[-1].page_count, 1)
        self.assertContains(response, '<a href="/tag/music/" class="tag is-selected" aria-current="page">Music <span class="tag-count">1</span></a>', html=True)

    def test_selected_top_category_is_not_duplicated(self):
        response = self.client.get(reverse('tag_page_list', args=[self.top_tags[0].slug]))
        tags = response.context['top_tags']
        self.assertEqual(len(tags), 10)
        self.assertEqual(sum(tag.pk == self.top_tags[0].pk for tag in tags), 1)

    def test_empty_selected_category_is_added_with_zero_count(self):
        response = self.client.get(reverse('tag_page_list', args=[self.empty.slug]))
        self.assertEqual(response.context['top_tags'][-1], self.empty)
        self.assertContains(response, '<a href="/tag/empty/" class="tag is-selected" aria-current="page">Empty <span class="tag-count">0</span></a>', html=True)
