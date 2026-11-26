from django.conf import settings
from django.conf.urls.static import static
from django.contrib.sitemaps.views import sitemap
from django.urls import path
from school import views
from school.admin import school_admin
from school.sitemaps import sitemaps

urlpatterns = [
    path("", views.home, name="home"),
    path("hirek/", views.news, name="news"),
    path("hirek/<slug:slug>/", views.post, name="post"),
    path("aktualis/", views.current, name="current"),
    path("oregdiakok/", views.alumni, name="alumni"),
    path("felveteli/", views.admissions, name="admissions"),
    path("felveteli/<slug:slug>/", views.program, name="program"),
    path("albumok/<slug:slug>/", views.album, name="album"),
    path("tajekoztatok/<slug:slug>/", views.page, name="page"),
    path("dokumentumok/<int:pk>/", views.document, name="document"),
    path(
        "dokumentumok/<int:pk>/olvasas/", views.document_reader, name="document_reader"
    ),
    path("robots.txt", views.robots, name="robots"),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps}, name="sitemap"),
    path(settings.ADMIN_PATH, school_admin.urls),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
