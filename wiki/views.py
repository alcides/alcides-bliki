import datetime
from django.utils import timezone
from django.db.models import BooleanField, Case, Count, Prefetch, When
from django.shortcuts import get_object_or_404
from django.views.generic.detail import DetailView
from django.views.generic.list import ListView
from django.utils.html import strip_tags

from .metadata import default_preview_image, preview_description, preview_image
from .models import Page, Tag


def _published_pages():
    now = timezone.now()
    return Page.objects.filter(
        pubdate__isnull=False
    ).exclude(
        pubdate__gt=now
    ).order_by('-pubdate')


class HomePageView(ListView):
    model = Page
    template_name = 'wiki/page_list.html'
    paginate_by = 20
    context_object_name = 'object_list'

    def get_queryset(self):
        return _published_pages()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['preview_image'] = default_preview_image(self.request)
        now = timezone.now()
        context['top_tags'] = Tag.objects.filter(
            pages__pubdate__isnull=False,
            pages__pubdate__lte=now,
        ).annotate(
            page_count=Count('pages', distinct=True),
        ).order_by('-page_count')[:10]
        return context


class TagPageListView(HomePageView):
    model = Page
    template_name = 'wiki/page_list.html'
    paginate_by = 20
    context_object_name = 'object_list'

    def get_queryset(self):
        tag = get_object_or_404(Tag, slug=self.kwargs['slug'])
        return _published_pages().filter(tags=tag)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['tag'] = get_object_or_404(Tag, slug=self.kwargs['slug'])
        top_tags = list(context['top_tags'])
        if not any(tag.pk == context['tag'].pk for tag in top_tags):
            context['tag'].page_count = self.object_list.count()
            top_tags.append(context['tag'])
        context['top_tags'] = top_tags
        return context


class PageDetailView(DetailView):
	queryset = Page.objects.all().prefetch_related('tags')

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context['preview_title'] = ' '.join(strip_tags(self.object.title).split())
		context['preview_description'] = preview_description(self.object.text)
		context['canonical_url'] = self.request.build_absolute_uri(self.object.get_absolute_url())
		context['preview_image'] = (
			preview_image(self.object.text, context['canonical_url'])
			or default_preview_image(self.request)
		)
		tag_ids = [tag.pk for tag in self.object.tags.all()]

		if tag_ids:
			# Prefer the current page's language, then rank by shared
			# topics, with publication date breaking ties.
			posts = list(
				_published_pages()
				.filter(slug__startswith='blog/', tags__in=tag_ids)
				.exclude(pk=self.object.pk)
				.annotate(
					shared_topic_count=Count('tags', distinct=True),
					same_language=Case(
						When(lang_id=self.object.lang_id, then=True),
						default=False,
						output_field=BooleanField(),
					),
				)
				.order_by('-same_language', '-shared_topic_count', '-pubdate', '-pk')
				.prefetch_related(Prefetch(
					'tags',
					queryset=Tag.objects.filter(pk__in=tag_ids).order_by('name', 'pk'),
					to_attr='shared_topics',
				))[:5]
			)
			context['suggested_posts'] = posts
			connected_ids = {tag.pk for post in posts for tag in post.shared_topics}
			context['related_topics'] = sorted(
				(tag for tag in self.object.tags.all() if tag.pk in connected_ids),
				key=lambda tag: (tag.name, tag.pk),
			)

		return context
