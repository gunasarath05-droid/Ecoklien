from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "ECOKlien Website Admin"
admin.site.site_title = "ECOKlien Admin"
admin.site.index_title = "Forms and website content"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/forms/", include("submissions.urls")),
    path("api/content/", include("content.urls")),
]

# Uploaded images (see SERVE_MEDIA in settings).
if settings.SERVE_MEDIA:
    if settings.DEBUG:
        urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    else:
        from django.urls import re_path
        from django.views.static import serve

        urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})]
