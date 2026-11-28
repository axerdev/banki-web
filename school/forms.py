from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import GalleryImage
from .validators import validate_image

class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Felhasználónév / E-mail cím', widget=forms.TextInput(attrs={'autocomplete':'username','autofocus':True}))
    password = forms.CharField(label='Jelszó', strip=False, widget=forms.PasswordInput(attrs={'autocomplete':'current-password'}))
    error_messages = {'invalid_login': 'Hibás felhasználónév vagy jelszó. Kérjük, próbáld újra!',
                      'inactive': 'Hibás felhasználónév vagy jelszó. Kérjük, próbáld újra!'}
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise forms.ValidationError(self.error_messages['invalid_login'], code='invalid_login')

def form_for(model):
    widgets = {}
    names = {f.name for f in model._meta.fields}
    if 'body' in names:
        widgets['body'] = forms.Textarea(attrs={'class':'rich-source','rows':15})
    if 'date' in names:
        from django.db import models
        if isinstance(model._meta.get_field('date'), models.DateTimeField):
            widgets['date'] = forms.DateTimeInput(attrs={'type':'datetime-local'}, format='%Y-%m-%dT%H:%M')
        else:
            widgets['date'] = forms.DateInput(attrs={'type':'date'}, format='%Y-%m-%d')
    for name in ('starts','ends'):
        if name in names:
            widgets[name] = forms.TimeInput(attrs={'type':'time'}, format='%H:%M')
    fields = [f.name for f in model._meta.fields if f.editable and f.name != 'id']
    fields += [f.name for f in model._meta.many_to_many]
    return forms.modelform_factory(model, fields=fields, widgets=widgets)

class MultipleInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultipleImages(forms.FileField):
    def __init__(self, **kwargs):
        super().__init__(widget=MultipleInput(attrs={'accept':'.jpg,.jpeg,.png'}), **kwargs)
    def clean(self, data, initial=None):
        values = data if isinstance(data, (tuple,list)) else [data]
        if len(values) > 20:
            raise forms.ValidationError('Egyszerre legfeljebb 20 kép tölthető fel.')
        result = []
        for value in values:
            value = super().clean(value, initial)
            validate_image(value)
            result.append(value)
        if sum(v.size for v in result) > 80*1024*1024:
            raise forms.ValidationError('A képek összmérete legfeljebb 80 MB lehet.')
        return result

class GalleryUploadForm(forms.Form):
    album = forms.ChoiceField(label='Album kiválasztása', choices=GalleryImage.ALBUMS)
    description = forms.CharField(label='Kép leírása', max_length=160, required=False)
    images = MultipleImages(label='Fájlok kiválasztása')
    published = forms.BooleanField(label='Képek közzététele', required=False)

class TimetableForm(forms.ModelForm):
    xml_class_name = forms.CharField(label='Osztály neve az aSc XML-ben', max_length=100, required=False,
        help_text='Ha eltér a honlapon szereplő osztálynévtől, pl. 9.A. CSV-nél nem szükséges.')
    import_file = forms.FileField(label='Kereshető adatok – aSc XML vagy CSV (opcionális)', required=False,
        widget=forms.ClearableFileInput(attrs={'accept':'.xml,.csv'}),
        help_text='Kép/PDF mellett is feltölthető. A korábbi óraadatokat csak új adatfájl megadásakor cseréli. A teljes XML kizárólag az adminnak tölthető le.')
    class Meta:
        from .models import Timetable
        model = Timetable
        fields = ['school_class','title','valid_from','original','published']
        widgets = {'valid_from':forms.DateInput(attrs={'type':'date'},format='%Y-%m-%d'),
                   'original':forms.ClearableFileInput(attrs={'accept':'.jpg,.jpeg,.png,.pdf'})}
    def clean(self):
        cleaned = super().clean()
        self.import_rows = None
        file = cleaned.get('import_file')
        if file and cleaned.get('school_class'):
            from .timetable_import import parse_data
            try:
                self.import_rows = parse_data(file, cleaned.get('xml_class_name') or cleaned['school_class'].name)
            except forms.ValidationError as exc:
                self.add_error('import_file',exc)
        if self.instance.pk and cleaned.get('school_class') != self.instance.school_class:
            self.add_error('school_class','Meglévő kiadás osztályát nem lehet átállítani. Tölts fel új kiadást!')
        return cleaned
