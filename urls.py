from django.conf import settings
from django.urls import path, re_path, include
from django.conf.urls.static import static
from django.contrib import admin
from django.templatetags.static import static as static_url
from django.views.generic import RedirectView

urlpatterns = [
    # Older clients may have cached Django's redirect to the trailing slash.
    re_path(r"^favicon\.ico/?$", RedirectView.as_view(url=static_url("images/favicon.ico"))),
    path("admin/", admin.site.urls),
    re_path(r'', include('wiki.urls')),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

print(urlpatterns)
