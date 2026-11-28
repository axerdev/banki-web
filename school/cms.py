from functools import wraps
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView
from django.contrib.admin.models import LogEntry, ADDITION, CHANGE, DELETION
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from .forms import LoginForm, GalleryUploadForm, TimetableForm, form_for
from .registry import CONTENT
from .models import Teacher, GalleryImage, Timetable, TimetableEntry
from .security import is_locked, failed_login

class StaffLogin(LoginView):
    template_name = 'cms/login.html'
    authentication_form = LoginForm
    redirect_authenticated_user = False
    def post(self, request, *args, **kwargs):
        if is_locked(request):
            form = self.get_form()
            form.add_error(None,'Túl sok sikertelen próbálkozás. Kérjük, várj 15 percet!')
            return self.render_to_response(self.get_context_data(form=form),status=429)
        return super().post(request,*args,**kwargs)
    def form_invalid(self,form):
        failed_login(self.request)
        return super().form_invalid(form)

def staff(view):
    @wraps(view)
    @never_cache
    def wrapped(request,*args,**kwargs):
        if not request.user.is_authenticated:
            return redirect(settings.LOGIN_URL)
        if not request.user.is_active or not request.user.is_staff:
            raise PermissionDenied
        return view(request,*args,**kwargs)
    return wrapped

def section(key):
    if key not in CONTENT: raise Http404
    return CONTENT[key]

def allowed(request,model,action):
    if not request.user.has_perm('school.'+action+'_'+model._meta.model_name):
        raise PermissionDenied

def log(request,obj,action):
    LogEntry.objects.log_actions(user_id=request.user.pk,queryset=[obj],action_flag=action,
        change_message='Tartalom módosítása az egyszerűsített adminfelületen.',single_object=True)

@staff
def dashboard(request):
    sections = [(key,label,model.objects.count()) for key,(model,label,_) in CONTENT.items()
        if request.user.has_perm('school.view_'+model._meta.model_name)]
    return render(request,'cms/dashboard.html',{'sections':sections})

@staff
def listing(request,key):
    model,title,add_label = section(key)
    allowed(request,model,'view')
    from .views import paged
    items = model.objects.all()
    if model is Timetable:
        from django.db.models import Q
        q = request.GET.get('q','').strip()[:100]
        if q: items = items.filter(Q(title__icontains=q)|Q(school_class__name__icontains=q)|Q(school_class__year__name__icontains=q))
        items = items.select_related('school_class__year')
    if key=='tanarok':
        return render(request,'cms/teachers.html',{'items':items,'key':key,'title':title,
            'can_add':request.user.has_perm('school.add_teacher'),'can_change':request.user.has_perm('school.change_teacher'),
            'can_delete':request.user.has_perm('school.delete_teacher')})
    return render(request,'cms/list.html',{'items':paged(request,items,30),'key':key,'title':title,'add_label':add_label,
        'can_add':request.user.has_perm('school.add_'+model._meta.model_name),
        'can_change':request.user.has_perm('school.change_'+model._meta.model_name),
        'can_delete':request.user.has_perm('school.delete_'+model._meta.model_name)})

@staff
def edit(request,key,pk=None):
    model,title,add_label = section(key)
    allowed(request,model,'change' if pk else 'add')
    obj = get_object_or_404(model,pk=pk) if pk else None
    Form = TimetableForm if model is Timetable else form_for(model)
    form = Form(request.POST or None,request.FILES or None,instance=obj)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            obj = form.save(commit=False)
            if key=='hirek':
                obj.published = request.POST.get('action') == 'publish'
                if not obj.author_name: obj.author_name = request.user.get_full_name() or request.user.username
            if model is Timetable and form.cleaned_data.get('import_file'):
                allowed(request,TimetableEntry,'add')
                if pk: allowed(request,TimetableEntry,'delete')
                obj.data_file = form.cleaned_data['import_file']
            obj.save()
            if model is Timetable and form.import_rows is not None:
                obj.entries.all().delete()
                TimetableEntry.objects.bulk_create([TimetableEntry(timetable=obj,**row) for row in form.import_rows])
            form.save_m2m()
            log(request,obj,CHANGE if pk else ADDITION)
        messages.success(request,'A változtatásokat elmentettük.' if key!='hirek' or obj.published else 'A piszkozatot elmentettük.')
        return redirect('cms-list',key=key)
    return render(request,'cms/edit.html',{'form':form,'key':key,'title':str(obj) if obj else add_label,'obj':obj})

@staff
def delete(request,key,pk):
    model,title,_ = section(key)
    allowed(request,model,'delete')
    obj = get_object_or_404(model,pk=pk)
    if request.method == 'POST':
        try:
            with transaction.atomic():
                log(request,obj,DELETION)
                obj.delete()
            messages.success(request,'A tartalmat töröltük.')
            return redirect('cms-list',key=key)
        except ProtectedError:
            messages.error(request,'Ez az adat más tartalmakhoz kapcsolódik. Előbb módosítsd a kapcsolódó osztályokat vagy eredményeket!')
    return render(request,'cms/delete.html',{'obj':obj,'title':'Törlés megerősítése','key':key})

@staff
def gallery_upload(request):
    allowed(request,GalleryImage,'add')
    form = GalleryUploadForm(request.POST or None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        with transaction.atomic():
            for index,f in enumerate(form.cleaned_data['images'],1):
                name = form.cleaned_data['description'] or 'Iskolai fénykép'
                obj = GalleryImage.objects.create(name=f'{name} – {index}',album=form.cleaned_data['album'],image=f,published=form.cleaned_data['published'])
                log(request,obj,ADDITION)
        messages.success(request,'A képek feltöltése sikerült.')
        return redirect('cms-list',key='galeria')
    return render(request,'cms/edit.html',{'form':form,'title':'Képek feltöltése','key':'galeria'})

@staff
@require_POST
def teacher_save(request,pk=None):
    allowed(request,Teacher,'change' if pk else 'add')
    obj = get_object_or_404(Teacher,pk=pk) if pk else None
    form = form_for(Teacher)(request.POST,instance=obj)
    if form.is_valid():
        obj = form.save()
        log(request,obj,CHANGE if pk else ADDITION)
        messages.success(request,'Az oktató adatait elmentettük.')
    else:
        messages.error(request,'Nem sikerült menteni: '+form.errors.as_text())
    return redirect('cms-list',key='tanarok')

@staff
@require_POST
def logout_view(request):
    logout(request)
    return redirect('home')
