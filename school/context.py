from django.conf import settings
from .registry import CONTENT

def site_context(request):
    context = {'school_name':'Bánki Donát Intézményegység'}
    if request.path.startswith('/' + settings.ADMIN_PATH + '/'):
        context['admin_path'] = settings.ADMIN_PATH
        context['admin_sections'] = [(key, label) for key, (model,label,_) in CONTENT.items()
            if request.user.is_authenticated and request.user.has_perm('school.view_' + model._meta.model_name)]
    return context
