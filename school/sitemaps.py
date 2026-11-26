from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from .models import Post, Program, InfoPage


class StaticSitemap(Sitemap):
    def items(self):
        return ["home", "news", "current", "alumni", "admissions"]

    def location(self, item):
        return reverse(item)


class PostSitemap(Sitemap):
    def items(self):
        return Post.objects.live()

    def lastmod(self, obj):
        return obj.updated_at


class ProgramSitemap(Sitemap):
    def items(self):
        return Program.objects.filter(published=True)


class PageSitemap(Sitemap):
    def items(self):
        return InfoPage.objects.filter(published=True)


sitemaps = {
    "pages": StaticSitemap,
    "news": PostSitemap,
    "programs": ProgramSitemap,
    "info": PageSitemap,
}
