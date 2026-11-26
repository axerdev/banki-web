from .models import SiteSettings, InfoPage


def site_content(request):
    return {
        "site": SiteSettings.objects.first() or SiteSettings(),
        "footer_pages": InfoPage.objects.filter(published=True, in_footer=True),
    }
