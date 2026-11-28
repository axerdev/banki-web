from django.contrib import admin
from django.shortcuts import redirect
from django.conf import settings
from .registry import CONTENT

admin.site.site_header = 'Bánki Donát – rendszerkezelés'
admin.site.site_title = 'Bánki admin'
# A Django admin ugyanazt a korlátozott belépési pontot használja.
def protected_login(request, extra_context=None):
    return redirect(settings.LOGIN_URL)
admin.site.login = protected_login
for model,_,_ in CONTENT.values():
    admin.site.register(model)
