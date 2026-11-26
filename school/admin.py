from pathlib import Path
from django.contrib import admin
from django import forms
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.contrib.auth.models import User, Group
from django.utils.html import format_html
from django_otp.admin import OTPAdminSite
from .models import (
    SiteSettings,
    InfoPage,
    Post,
    PostImage,
    Album,
    AlbumImage,
    Teacher,
    Program,
    Document,
    Event,
)
from .security import RichTextField
from .forms import RichTextWidget, PostForm, AlbumForm, SchoolLoginForm


class SchoolAdminSite(OTPAdminSite):
    site_header = "Iskolai szerkesztőség"
    site_title = "Szerkesztőség"
    index_title = "Tartalomkezelés"
    login_template = "admin/otp_login.html"
    login_form = SchoolLoginForm

    def get_app_list(self, request, app_label=None):
        apps = super().get_app_list(request, app_label)
        return sorted(apps, key=lambda app: app["app_label"] != "school")


school_admin = SchoolAdminSite(name="admin")
school_admin.register(User, UserAdmin)
school_admin.register(Group, GroupAdmin)


class ContentAdmin(admin.ModelAdmin):
    formfield_overrides = {RichTextField: {"widget": RichTextWidget}}
    save_on_top = True

    class Media:
        css = {"all": ("css/admin.css",)}


@admin.register(SiteSettings, site=school_admin)
class SiteSettingsAdmin(ContentAdmin):
    fieldsets = [
        (
            "Iskola és arculat",
            {"fields": ("name", "short_name", "subtitle", "demo_mode")},
        ),
        (
            "Főoldal",
            {
                "fields": (
                    "hero_title",
                    "hero_intro",
                    "hero_image",
                    "hero_image_alt",
                    "history_title",
                    "history",
                    "building_text",
                )
            },
        ),
        (
            "Információs sáv",
            {"fields": ("announcement", "announcement_label", "announcement_url")},
        ),
        (
            "Aloldalak bevezetői",
            {"fields": ("admission_intro", "current_intro", "alumni_intro")},
        ),
        ("Kapcsolat", {"fields": ("address", "email", "phone", "office_hours")}),
    ]

    def has_add_permission(self, request):
        return super().has_add_permission(request) and not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name in {"hero_title", "history_title"}:
            kwargs["widget"] = forms.Textarea(attrs={"rows": 2, "cols": 50})
        return super().formfield_for_dbfield(db_field, request, **kwargs)


@admin.register(InfoPage, site=school_admin)
class PageAdmin(ContentAdmin):
    list_display = ["title", "published", "in_footer", "order"]
    list_editable = ["published", "in_footer", "order"]
    prepopulated_fields = {"slug": ("title",)}


class PostImageInline(admin.TabularInline):
    model = PostImage
    extra = 0


class AlbumImageInline(admin.TabularInline):
    model = AlbumImage
    extra = 0


class GalleryAdmin(ContentAdmin):
    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        model, field = (
            (PostImage, "post")
            if isinstance(form.instance, Post)
            else (AlbumImage, "album")
        )
        for index, file in enumerate(form.cleaned_data.get("gallery_uploads", [])):
            model.objects.create(
                **{field: form.instance},
                image=file,
                caption=Path(file.name).stem.replace("_", " ").replace("-", " ")[:200],
                order=100 + index
            )


@admin.register(Post, site=school_admin)
class PostAdmin(GalleryAdmin):
    form = PostForm
    list_display = ["title", "category", "status", "published_at", "featured"]
    list_filter = ["status", "category", "featured"]
    search_fields = ["title", "excerpt", "body"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [PostImageInline]
    date_hierarchy = "published_at"
    fieldsets = [
        (None, {"fields": ("title", "slug", "excerpt", "body")}),
        ("Képek", {"fields": ("cover", "cover_alt", "gallery_uploads")}),
        (
            "Megjelenés",
            {
                "fields": (
                    "category",
                    "status",
                    "published_at",
                    "featured",
                    "source_url",
                )
            },
        ),
    ]


@admin.register(Album, site=school_admin)
class AlbumAdmin(GalleryAdmin):
    form = AlbumForm
    list_display = ["title", "kind", "year", "published", "order"]
    list_editable = ["published", "order"]
    list_filter = ["kind", "year", "published"]
    search_fields = ["title", "description"]
    prepopulated_fields = {"slug": ("title",)}
    inlines = [AlbumImageInline]


@admin.register(Teacher, site=school_admin)
class TeacherAdmin(ContentAdmin):
    list_display = ["name", "subjects", "role", "email", "active", "order"]
    list_editable = ["subjects", "role", "email", "active", "order"]
    search_fields = ["name", "subjects"]


@admin.register(Program, site=school_admin)
class ProgramAdmin(ContentAdmin):
    list_display = ["title", "code", "duration", "published", "order"]
    list_editable = ["code", "duration", "published", "order"]
    prepopulated_fields = {"slug": ("title",)}


@admin.register(Document, site=school_admin)
class DocumentAdmin(ContentAdmin):
    list_display = ["title", "kind", "label", "published", "order"]
    list_editable = ["label", "published", "order"]
    list_filter = ["kind", "published"]
    search_fields = ["title", "label"]


@admin.register(Event, site=school_admin)
class EventAdmin(ContentAdmin):
    list_display = ["title", "date", "detail", "published"]
    list_editable = ["date", "detail", "published"]
