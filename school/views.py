from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, HttpResponse, Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_safe
from .models import (
    SiteSettings,
    InfoPage,
    Post,
    Album,
    Teacher,
    Program,
    Document,
    Event,
)


@require_safe
def home(request):
    posts = Post.objects.live()
    featured = posts.filter(featured=True).first() or posts.first()
    return render(
        request,
        "school/home.html",
        {
            "nav": "home",
            "featured": featured,
            "posts": posts.exclude(pk=featured.pk)[:3] if featured else posts[:0],
            "events": Event.objects.filter(
                published=True, date__gte=timezone.localdate()
            )[:4],
        },
    )


@require_safe
def news(request):
    posts = Post.objects.live()
    query = request.GET.get("q", "").strip()[:100]
    category = request.GET.get("kategoria", "")
    if query:
        posts = posts.filter(
            Q(title__icontains=query)
            | Q(excerpt__icontains=query)
            | Q(body__icontains=query)
        )
    if category in dict(Post.CATEGORIES):
        posts = posts.filter(category=category)
    else:
        category = ""
    return render(
        request,
        "school/news.html",
        {
            "nav": "news",
            "page_obj": Paginator(posts, 9).get_page(request.GET.get("oldal")),
            "query": query,
            "category": category,
            "categories": Post.CATEGORIES,
        },
    )


@require_safe
def post(request, slug):
    obj = get_object_or_404(Post.objects.live().prefetch_related("images"), slug=slug)
    return render(
        request,
        "school/post.html",
        {
            "nav": "news",
            "post": obj,
            "related": Post.objects.live()
            .exclude(pk=obj.pk)
            .filter(category=obj.category)[:3],
        },
    )


@require_safe
def current(request):
    query = request.GET.get("tanar", "").strip()[:100]
    teachers = Teacher.objects.filter(active=True)
    if query:
        teachers = teachers.filter(
            Q(name__icontains=query) | Q(subjects__icontains=query)
        )
    return render(
        request,
        "school/current.html",
        {
            "nav": "current",
            "teachers": teachers,
            "teacher_query": query,
            "timetables": Document.objects.filter(published=True, kind="timetable"),
            "documents": Document.objects.filter(published=True, kind="school"),
            "albums": Album.objects.filter(
                published=True, kind="class"
            ).prefetch_related("images"),
        },
    )


@require_safe
def alumni(request):
    albums = Album.objects.filter(published=True, kind="tablo").prefetch_related(
        "images"
    )
    years = list(albums.order_by("-year").values_list("year", flat=True).distinct())
    year = request.GET.get("ev", "")
    if year.isdigit() and int(year) in years:
        albums = albums.filter(year=int(year))
    else:
        year = ""
    return render(
        request,
        "school/alumni.html",
        {
            "nav": "alumni",
            "albums": albums,
            "years": years,
            "selected_year": year,
            "books": Document.objects.filter(published=True, kind="jubilee"),
        },
    )


@require_safe
def admissions(request):
    return render(
        request,
        "school/admissions.html",
        {
            "nav": "admissions",
            "programs": Program.objects.filter(published=True),
            "albums": Album.objects.filter(
                published=True, kind="building"
            ).prefetch_related("images"),
            "documents": Document.objects.filter(published=True, kind="admission"),
            "events": Event.objects.filter(
                published=True, date__gte=timezone.localdate()
            ),
        },
    )


@require_safe
def program(request, slug):
    return render(
        request,
        "school/program.html",
        {
            "nav": "admissions",
            "program": get_object_or_404(Program, slug=slug, published=True),
        },
    )


@require_safe
def album(request, slug):
    obj = get_object_or_404(
        Album.objects.prefetch_related("images"), slug=slug, published=True
    )
    return render(
        request,
        "school/album.html",
        {
            "album": obj,
            "nav": {"tablo": "alumni", "class": "current", "building": "admissions"}[
                obj.kind
            ],
        },
    )


@require_safe
def page(request, slug):
    return render(
        request,
        "school/page.html",
        {"page": get_object_or_404(InfoPage, slug=slug, published=True)},
    )


@require_safe
def document(request, pk):
    doc = get_object_or_404(Document, pk=pk, published=True)
    if not doc.file:
        raise Http404
    try:
        inline = request.GET.get("nezet") == "olvasas"
        response = FileResponse(
            doc.file.open("rb"),
            content_type="application/pdf",
            as_attachment=not inline,
            filename=f"{doc.title}.pdf",
        )
    except FileNotFoundError:
        raise Http404
    response["X-Robots-Tag"] = "noindex"
    response["X-Frame-Options"] = "SAMEORIGIN"
    return response


@require_safe
def document_reader(request, pk):
    doc = get_object_or_404(Document, pk=pk, published=True)
    return render(
        request,
        "school/document_reader.html",
        {"document": doc, "nav": "alumni" if doc.kind == "jubilee" else "current"},
    )


@require_safe
def robots(request):
    # Nem tesszük közzé a rejtett admincímet robots.txt-ben sem.
    return HttpResponse(
        "User-agent: *\nAllow: /\nDisallow: /media/\n", content_type="text/plain"
    )
