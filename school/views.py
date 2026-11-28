from pathlib import Path
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from PIL import Image, ImageOps
from .models import Post, Tableau, SchoolClass, Teacher, GalleryImage, Book, Program, Lesson, Achievement, Page, SchoolYear, Document, Timetable

def public_posts():
    return Post.objects.filter(published=True, date__lte=timezone.now()).select_related('gallery_cover')

def paged(request, items, per_page=12):
    if not items.ordered:
        items = items.order_by('pk')
    return Paginator(items, per_page).get_page(request.GET.get('page'))

def home(request):
    return render(request, 'public/home.html', {'posts':public_posts()[:4],
        'hero':GalleryImage.objects.filter(published=True,album='building').first(),
        'photos':GalleryImage.objects.filter(published=True)[:4],
        'intro_photo':GalleryImage.objects.filter(published=True).exclude(album='building').first() or GalleryImage.objects.filter(published=True).last()})

def news(request):
    posts = public_posts()
    q = request.GET.get('q','').strip()[:100]
    category = request.GET.get('category','')
    if q: posts = posts.filter(Q(title__icontains=q)|Q(body__icontains=q))
    if category: posts = posts.filter(category=category)
    return render(request, 'public/news.html', {'items':paged(request,posts), 'q':q,'category':category,'categories':Post.CATEGORIES})

def post(request, pk):
    item = get_object_or_404(public_posts(),pk=pk)
    return render(request,'public/post.html',{'post':item,'photos':item.gallery.all()})

def alumni(request):
    items = Tableau.objects.filter(published=True)
    years = items.values_list('year',flat=True).distinct().order_by('-year')
    year = request.GET.get('year','')
    q = request.GET.get('q','').strip()[:100]
    if year.isdigit(): items = items.filter(year=int(year))
    if q:
        condition = Q(class_name__icontains=q)
        if q.isdigit(): condition |= Q(year=int(q))
        items = items.filter(condition)
    return render(request,'public/alumni.html',{'items':paged(request,items),'years':years,'selected_year':year,'q':q})

def book(request):
    return render(request,'public/book.html',{'book':Book.objects.filter(published=True).first()})

def students(request):
    years = SchoolYear.objects.all()
    selected = request.GET.get('year','')
    year = years.filter(pk=selected).first() if selected.isdigit() else years.first()
    classes = SchoolClass.objects.filter(published=True,year=year).select_related('teacher','program','year')
    return render(request,'public/students.html',{'years':years,'year':year,'classes':classes})

def class_detail(request, pk):
    obj = get_object_or_404(SchoolClass.objects.select_related('teacher','program','year'),pk=pk,published=True)
    return render(request,'public/class.html',{'school_class':obj})

def teachers(request):
    q = request.GET.get('q','').strip()[:100]
    rows = Teacher.objects.filter(published=True)
    if q: rows = rows.filter(Q(name__icontains=q)|Q(subjects__icontains=q))
    return render(request,'public/teachers.html',{'teachers':rows,'q':q})

def timetable(request):
    from .timetables import current_timetables, selected_rows
    classes = SchoolClass.objects.filter(published=True).select_related('year').order_by('-year__name','name')
    chosen = request.GET.get('class','')
    selected = classes.filter(pk=chosen).first() if chosen.isdigit() else classes.first()
    edition = current_timetables().filter(school_class=selected).first() if selected else None
    day = request.GET.get('day','')
    rows = selected_rows(request,edition.entries.all()) if edition else []
    legacy = Lesson.objects.filter(school_class=selected).select_related('teacher') if selected and not edition else Lesson.objects.none()
    if day in ['1','2','3','4','5']: legacy = legacy.filter(day=int(day))
    return render(request,'public/timetable.html',{'classes':classes,'selected':selected,'edition':edition,
        'entries':rows,'lessons':legacy,'q':request.GET.get('q','').strip()[:100],'day':day,'days':Lesson.DAYS})

def achievements(request, sport_only=False):
    rows = Achievement.objects.filter(published=True,school_class__published=True).select_related('school_class','school_class__year')
    if sport_only: rows = rows.filter(kind='sport')
    q = request.GET.get('q','').strip()[:100]
    if q: rows = rows.filter(Q(student__icontains=q)|Q(event__icontains=q))
    for param, field in [('class','school_class_id'),('year','school_class__year_id')]:
        value = request.GET.get(param,'')
        if value.isdigit(): rows = rows.filter(**{field:value})
    if request.GET.get('kind'): rows = rows.filter(kind=request.GET['kind'])
    if request.GET.get('sport'): rows = rows.filter(sport=request.GET['sport'])
    return render(request,'public/achievements.html',{'items':paged(request,rows,20),'q':q,'sport_only':sport_only,
        'classes':SchoolClass.objects.filter(published=True).select_related('year'),'years':SchoolYear.objects.all(),
        'types':Achievement.TYPES, 'sports':Achievement.objects.filter(published=True,kind='sport',school_class__published=True).exclude(sport='').values_list('sport',flat=True).distinct().order_by('sport')})

def admissions(request):
    return render(request,'public/admissions.html',{'programs':Program.objects.filter(published=True),
        'info':Page.objects.filter(slug='felveteli',published=True).first(),
        'photos':GalleryImage.objects.filter(published=True,album__in=['building','rooms'])[:6]})

def program(request,pk):
    return render(request,'public/program.html',{'program':get_object_or_404(Program,pk=pk,published=True)})

def documents(request):
    return render(request,'public/documents.html',{'items':Document.objects.filter(published=True)})

def gallery(request):
    rows = GalleryImage.objects.filter(published=True)
    album = request.GET.get('album','')
    if album: rows = rows.filter(album=album)
    return render(request,'public/gallery.html',{'items':paged(request,rows),'albums':GalleryImage.ALBUMS,'album':album})

def page(request, slug):
    obj = Page.objects.filter(slug=slug,published=True).first()
    if not obj:
        raise Http404
    return render(request,'public/page.html',{'page':obj})

# Nincs könyvtárlistázás, tetszőleges elérési út vagy közvetlen uploads-kiszolgálás.
FILES = {'orarend':(Timetable,'original'), 'tablo':(Tableau,'image'), 'osztaly':(SchoolClass,'photo'), 'galeria':(GalleryImage,'image'),
         'hir':(Post,'cover'), 'konyv':(Book,'pdf'), 'dokumentum':(Document,'pdf'), 'eredmeny':(Achievement,'photo')}

def media(request, kind, pk):
    if kind not in FILES: raise Http404
    model, field = FILES[kind]
    obj = get_object_or_404(model,pk=pk)
    visible = obj.published and (not isinstance(obj,Post) or obj.date <= timezone.now())
    if isinstance(obj,GalleryImage):
        visible = visible or obj.posts.filter(published=True,date__lte=timezone.now()).exists() or obj.post_set.filter(published=True,date__lte=timezone.now()).exists()
    if isinstance(obj,Timetable): visible = visible and obj.school_class.published and obj.valid_from <= timezone.localdate()
    if isinstance(obj,Achievement): visible = visible and obj.school_class.published
    if not visible and not (request.user.is_active and request.user.is_staff and request.user.has_perm('school.view_'+model._meta.model_name)):
        raise Http404
    file = getattr(obj,field)
    if not file or not Path(file.path).is_file(): raise Http404
    if kind in ('konyv','dokumentum') or (isinstance(obj,Timetable) and obj.is_pdf):
        # Serve only the sanitized PDF, including imports and old files.
        import os, tempfile
        from .validators import normalized_pdf
        from django.core.files import File
        directory = settings.DATA_DIR / 'pdf-cache'
        directory.mkdir(exist_ok=True)
        target = directory / (Path(file.name).stem+'.pdf')
        if not target.exists():
            with open(file.path,'rb') as source:
                cleaned = normalized_pdf(File(source,name='document.pdf'))
            fd, temporary = tempfile.mkstemp(suffix='.pdf',dir=directory)
            try:
                with os.fdopen(fd,'wb') as output: output.write(cleaned.read())
                os.replace(temporary,target)
            finally:
                if os.path.exists(temporary): os.unlink(temporary)
        response = FileResponse(open(target,'rb'),as_attachment=True,filename='jubileumi-konyv.pdf' if kind=='konyv' else 'iskolai-dokumentum.pdf',content_type='application/pdf')
    else:
        # Újrakódolás: a képfájlhoz csatolt tartalom és az EXIF-adatok nem kerülnek ki.
        thumb = request.GET.get('size') == 'thumb'
        directory = settings.DATA_DIR / 'image-cache'
        directory.mkdir(exist_ok=True)
        target = directory / (Path(file.name).stem + ('-thumb' if thumb else '-full') + '.jpg')
        if not target.exists():
            import os, tempfile
            with Image.open(file.path) as source:
                im = ImageOps.exif_transpose(source).convert('RGB')
                if thumb: im.thumbnail((1000,700))
                fd, temporary = tempfile.mkstemp(suffix='.jpg', dir=directory)
                try:
                    with os.fdopen(fd,'wb') as output: im.save(output,format='JPEG',quality=94 if not thumb else 85)
                    os.replace(temporary,target)
                finally:
                    if os.path.exists(temporary): os.unlink(temporary)
        response = FileResponse(open(target,'rb'),content_type='image/jpeg')
    # Azonnali visszavonás után a korábbi nyilvános URL sem használható.
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response

def robots(request):
    # Nem árulja el a rejtett admin URL-t.
    return HttpResponse('User-agent: *\nAllow: /\n',content_type='text/plain')


def about(request):
    return render(request, 'public/about.html')

def contact(request):
    return render(request, 'public/contact.html')
