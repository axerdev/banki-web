from pathlib import Path
from django import forms
from .security import validate_image, clean_html
from .models import Post, Album
from django.contrib.auth.signals import user_login_failed
from django_otp.admin import OTPAdminAuthenticationForm


class SchoolLoginForm(OTPAdminAuthenticationForm):
    def clean_otp(self, user):
        try:
            return super().clean_otp(user)
        except forms.ValidationError as error:
            if user is not None and error.code == "invalid_token":
                user_login_failed.send(
                    sender=type(self),
                    credentials={"username": user.get_username()},
                    request=self.request,
                )
            raise

    def _update_form(self, user):
        super()._update_form(user)
        self.fields["password"].widget.render_value = False


class RichTextWidget(forms.Textarea):
    template_name = "widgets/richtext.html"

    def get_context(self, name, value, attrs):
        # Sikertelen űrlap-validáció után se kerüljön aktív HTML a szerkesztő DOM-jába.
        return super().get_context(name, clean_html(value), attrs)

    class Media:
        css = {"all": ("css/editor.css",)}
        js = ("js/editor.js",)


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    widget = MultipleImageInput

    def clean(self, data, initial=None):
        if not data:
            return []
        files = data if isinstance(data, (list, tuple)) else [data]
        if len(files) > 15:
            raise forms.ValidationError("Egyszerre legfeljebb 15 képet válassz.")
        if sum(f.size for f in files) > 35 * 1024 * 1024:
            raise forms.ValidationError(
                "Egy feltöltés összesen legfeljebb 35 MB lehet."
            )
        result = []
        for file in files:
            value = super().clean(file, initial)
            validate_image(value)
            result.append(value)
        return result


class GalleryForm(forms.ModelForm):
    gallery_uploads = MultipleImageField(
        label="Több kép feltöltése",
        required=False,
        help_text="JPG / PNG / WebP, legfeljebb 15 kép és összesen 35 MB. A képaláírásokat mentés után módosíthatod.",
    )


class PostForm(GalleryForm):
    class Meta:
        model = Post
        fields = "__all__"
        widgets = {"body": RichTextWidget()}


class AlbumForm(GalleryForm):
    class Meta:
        model = Album
        fields = "__all__"
