import io
import json
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command, CommandError
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from django.utils import timezone
from django_otp.oath import totp
from django_otp.plugins.otp_totp.models import TOTPDevice
from .models import Post, Album, AlbumImage, Teacher, Program, Document, SiteSettings
from .security import clean_html, validate_image, validate_pdf
from .forms import MultipleImageField, RichTextWidget


def image_file(name="photo.png"):
    stream = io.BytesIO()
    Image.new("RGB", (32, 24), "#f0cf4d").save(stream, "PNG")
    return SimpleUploadedFile(name, stream.getvalue(), content_type="image/png")


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class PublicTests(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.media_override = override_settings(MEDIA_ROOT=self.tmp.name)
        self.media_override.enable()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.media_override.disable)
        self.live = Post.objects.create(
            title="Nyílt nap",
            slug="nyilt-nap",
            excerpt="Minden kérdés számít",
            body="<p>Nyitott iskola</p>",
            status="published",
            category="felveteli",
        )
        self.draft = Post.objects.create(
            title="Titkos piszkozat",
            slug="piszkozat",
            excerpt="Nem nyilvános",
            body="<p>Vázlat</p>",
        )
        Post.objects.create(
            title="Jövőbeli hír",
            slug="kesobb",
            excerpt="Később",
            body="<p>Később</p>",
            status="published",
            published_at=timezone.now() + timedelta(days=2),
        )

    def test_all_public_pages_render(self):
        for name in [
            "home",
            "news",
            "current",
            "alumni",
            "admissions",
            "robots",
            "sitemap",
        ]:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_only_published_past_posts_are_public(self):
        response = self.client.get(reverse("news"))
        self.assertContains(response, "Nyílt nap")
        self.assertNotContains(response, "Titkos piszkozat")
        self.assertNotContains(response, "Jövőbeli hír")
        self.assertEqual(self.client.get("/hirek/piszkozat/").status_code, 404)
        self.assertEqual(self.client.get("/hirek/kesobb/").status_code, 404)
        self.assertNotContains(self.client.get("/sitemap.xml"), "piszkozat")

    def test_search_category_and_invalid_page(self):
        self.assertContains(
            self.client.get(
                "/hirek/", {"q": "kérdés", "kategoria": "felveteli", "oldal": "999"}
            ),
            "Nyílt nap",
        )
        self.assertNotContains(
            self.client.get("/hirek/", {"kategoria": "eredmenyek"}), "Nyílt nap"
        )
        self.assertContains(
            self.client.get("/hirek/", {"q": "nemletezik"}), "Nincs ilyen találat"
        )

    def test_teacher_search(self):
        Teacher.objects.create(name="Tesztnév", subjects="matematika")
        self.assertContains(
            self.client.get("/aktualis/", {"tanar": "matematika"}), "Tesztnév"
        )
        self.assertNotContains(
            self.client.get("/aktualis/", {"tanar": "fizika"}), "Tesztnév"
        )

    def test_hidden_admin_not_in_public_markup(self):
        for name in [
            "home",
            "news",
            "current",
            "alumni",
            "admissions",
            "robots",
            "sitemap",
        ]:
            self.assertNotContains(self.client.get(reverse(name)), settings.ADMIN_PATH)
        self.assertEqual(self.client.get("/admin/").status_code, 404)

    def test_unpublished_albums_programs_documents_are_private(self):
        album = Album.objects.create(
            title="Album", slug="album", kind="tablo", year=2025
        )
        program = Program.objects.create(
            title="Program", slug="program", code="0001", intro="x", body="x"
        )
        doc = Document.objects.create(
            title="Dokumentum",
            kind="school",
            file=SimpleUploadedFile("doc.pdf", b"%PDF-1.4\n%%EOF"),
        )
        for url in [
            album.get_absolute_url(),
            program.get_absolute_url(),
            reverse("document", args=[doc.pk]),
        ]:
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_document_download(self):
        doc = Document.objects.create(
            title="Órarend",
            kind="timetable",
            published=True,
            file=SimpleUploadedFile("test.pdf", b"%PDF-1.4\n%%EOF"),
        )
        response = self.client.get(reverse("document", args=[doc.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn("attachment;", response["Content-Disposition"])
        response.close()
        reader = self.client.get(reverse("document_reader", args=[doc.pk]))
        self.assertContains(reader, "PDF-olvasó")
        inline = self.client.get(reverse("document", args=[doc.pk]) + "?nezet=olvasas")
        self.assertIn("inline;", inline["Content-Disposition"])
        self.assertEqual(inline["X-Frame-Options"], "SAMEORIGIN")
        self.assertIn("frame-ancestors 'self'", inline["Content-Security-Policy"])
        inline.close()
        doc.published = False
        doc.save()
        self.assertEqual(
            self.client.get(reverse("document_reader", args=[doc.pk])).status_code, 404
        )

    def test_year_filter(self):
        Album.objects.create(
            title="Régebbi tabló", slug="regi", year=2020, kind="tablo", published=True
        )
        Album.objects.create(
            title="Újabb tabló", slug="uj", year=2025, kind="tablo", published=True
        )
        response = self.client.get("/oregdiakok/", {"ev": "2025"})
        self.assertContains(response, "Újabb tabló")
        self.assertNotContains(response, "Régebbi tabló")

    def test_security_headers(self):
        response = self.client.get("/")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertIn("script-src 'self'", response["Content-Security-Policy"])

    def test_public_post_rejects_writes(self):
        self.assertEqual(self.client.post("/hirek/").status_code, 405)

    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=io.StringIO())
        count = Post.objects.count()
        SiteSettings.objects.filter(pk=1).update(hero_title="Saját főcím")
        call_command("seed_demo", stdout=io.StringIO())
        self.assertEqual(Post.objects.count(), count)
        self.assertEqual(SiteSettings.objects.get(pk=1).hero_title, "Saját főcím")


class SanitizationTests(TestCase):
    def test_html_removes_active_content(self):
        result = clean_html(
            '<script>alert(1)</script><p onclick="x">Szöveg</p><a href="javascript:alert(1)">link</a><iframe src="https://example.com"></iframe>'
        )
        for unsafe in ["<script", "onclick", "javascript:", "<iframe"]:
            self.assertNotIn(unsafe, result)
        self.assertIn("Szöveg", result)

    def test_model_save_sanitizes_html(self):
        post = Post.objects.create(
            title="Teszt",
            slug="teszt",
            excerpt="Teszt",
            body='<p onmouseover="x">Jó</p><img src=x onerror=alert(1)>',
        )
        post.refresh_from_db()
        self.assertEqual(post.body, "<p>Jó</p>")

    def test_editor_widget_sanitizes_failed_form_value(self):
        context = RichTextWidget().get_context(
            "body", "<img src=x onerror=alert(1)><p>hello</p>", {}
        )
        self.assertNotIn("onerror", context["widget"]["value"])

    def test_fake_image_and_svg_rejected(self):
        for content in [b"not an image", b'<svg onload="alert(1)"></svg>']:
            with self.assertRaises(ValidationError):
                validate_image(SimpleUploadedFile("bad.png", content))

    def test_oversized_upload_rejected(self):
        with self.assertRaises(ValidationError):
            validate_image(SimpleUploadedFile("big.jpg", b"x" * (12 * 1024 * 1024 + 1)))

    def test_real_image_reencoded(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            album = Album.objects.create(title="A", slug="a", year=2026, kind="class")
            photo = AlbumImage.objects.create(
                album=album, image=image_file("unsafe.php.png"), caption="Kép"
            )
            self.assertTrue(photo.image.name.endswith(".webp"))
            self.assertNotIn("unsafe", photo.image.name)
            with Image.open(photo.image.path) as image:
                self.assertEqual(image.format, "WEBP")

    def test_multiple_uploads_validate_each_file(self):
        with self.assertRaises(ValidationError):
            MultipleImageField(required=False).clean(
                [image_file(), SimpleUploadedFile("bad.png", b"bad")]
            )
        self.assertEqual(
            len(MultipleImageField().clean([image_file(), image_file()])), 2
        )

    def test_pdf_validation(self):
        with self.assertRaises(ValidationError):
            validate_pdf(SimpleUploadedFile("bad.pdf", b"html"))
        with self.assertRaises(ValidationError):
            validate_pdf(SimpleUploadedFile("bad.html", b"%PDF-1.4"))


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {
            "BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"
        },
    },
)
class AuthenticationTests(TestCase):
    def setUp(self):
        self.password = "Unique-test-password-8!"
        self.user = get_user_model().objects.create_superuser(
            "editor", "editor@example.com", self.password
        )
        self.device = TOTPDevice.objects.create(
            user=self.user, name="Test", confirmed=True
        )
        self.login_url = "/" + settings.ADMIN_PATH + "login/"

    def credentials(self, token=""):
        return {
            "username": "editor",
            "password": self.password,
            "otp_token": token,
            "otp_device": self.device.persistent_id,
        }

    def test_password_alone_cannot_enter(self):
        response = self.client.post(self.login_url, self.credentials())
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/" + settings.ADMIN_PATH).status_code, 302)

    def test_correct_otp_login_and_replay_rejection(self):
        code = str(totp(self.device.bin_key)).zfill(6)
        response = self.client.post(self.login_url, self.credentials(code))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/" + settings.ADMIN_PATH).status_code, 200)
        self.assertIn("otp_device_id", self.client.session)
        response = Client().post(self.login_url, self.credentials(code))
        self.assertEqual(response.status_code, 200)

    def test_csrf_required(self):
        response = Client(enforce_csrf_checks=True).post(
            self.login_url, self.credentials()
        )
        self.assertEqual(response.status_code, 403)

    def test_wrong_password_locks_out(self):
        for _ in range(5):
            response = self.client.post(
                self.login_url, {"username": "editor", "password": "incorrect"}
            )
        self.assertEqual(response.status_code, 429)
        self.assertEqual(
            self.client.post(
                self.login_url, self.credentials(str(totp(self.device.bin_key)))
            ).status_code,
            429,
        )

    def test_no_index_or_cache_on_admin(self):
        response = self.client.get(self.login_url)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow, noarchive")
        self.assertIn("no-store", response["Cache-Control"])

    def test_enrollment_confirms_code(self):
        user = get_user_model().objects.create_user("new-editor", is_staff=True)
        with patch(
            "school.management.commands.enroll_totp.getpass", return_value="bad"
        ):
            with self.assertRaises(CommandError):
                call_command("enroll_totp", user.username, stdout=io.StringIO())
        self.assertFalse(TOTPDevice.objects.filter(user=user).exists())

    def verified_client(self):
        self.client.force_login(self.user)
        session = self.client.session
        session["otp_device_id"] = self.device.persistent_id
        session.save()
        return self.client

    def test_all_content_admin_forms_render(self):
        client = self.verified_client()
        for model in [
            "sitesettings",
            "post",
            "album",
            "teacher",
            "program",
            "document",
            "event",
            "infopage",
        ]:
            with self.subTest(model=model):
                response = client.get(reverse(f"admin:school_{model}_add"))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "csrfmiddlewaretoken")

    def test_admin_multi_image_upload_saves_sanitized_post(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(MEDIA_ROOT=tmp):
            response = self.verified_client().post(
                reverse("admin:school_post_add"),
                {
                    "title": "Admin feltöltés",
                    "slug": "admin-feltoltes",
                    "excerpt": "Galéria teszt",
                    "body": "<p>Szöveg</p><script>bad()</script>",
                    "category": "iskolai-elet",
                    "status": "draft",
                    "published_at_0": "2026-11-04",
                    "published_at_1": "12:00:00",
                    "gallery_uploads": [
                        image_file("elso.png"),
                        image_file("masodik.png"),
                    ],
                    "images-TOTAL_FORMS": "0",
                    "images-INITIAL_FORMS": "0",
                    "images-MIN_NUM_FORMS": "0",
                    "images-MAX_NUM_FORMS": "1000",
                    "_save": "Mentés",
                },
            )
            self.assertEqual(
                response.status_code,
                302,
                response.context and str(response.context.get("adminform")),
            )
            post = Post.objects.get(slug="admin-feltoltes")
            self.assertEqual(post.images.count(), 2)
            self.assertEqual(post.body, "<p>Szöveg</p>")
            self.assertTrue(
                all(img.image.name.endswith(".webp") for img in post.images.all())
            )

    def test_editor_permission_cannot_change_users(self):
        from django.contrib.auth.models import Permission

        self.user.is_superuser = False
        self.user.save()
        self.user.user_permissions.add(Permission.objects.get(codename="add_post"))
        client = self.verified_client()
        self.assertEqual(client.get(reverse("admin:school_post_add")).status_code, 200)
        self.assertEqual(
            client.get(reverse("admin:auth_user_changelist")).status_code, 403
        )

    def test_enrollment_success_and_reset_invalidates_old_device(self):
        def next_code(prompt):
            # Fixált ismert tesztkulcs; valódi fióknál a telefonból kerül be a kód.
            return str(totp(bytes.fromhex("12" * 20))).zfill(6)

        with patch(
            "school.management.commands.enroll_totp.TOTPDevice", wraps=TOTPDevice
        ) as factory:
            factory.side_effect = lambda **kwargs: TOTPDevice(key="12" * 20, **kwargs)
            factory.objects = TOTPDevice.objects
            with patch(
                "school.management.commands.enroll_totp.getpass", side_effect=next_code
            ):
                call_command(
                    "enroll_totp", self.user.username, reset=True, stdout=io.StringIO()
                )
        self.assertFalse(TOTPDevice.objects.filter(pk=self.device.pk).exists())
        self.assertEqual(TOTPDevice.objects.filter(user=self.user).count(), 1)


class ProxyTests(TestCase):
    def test_only_trusted_proxy_uses_last_forwarded_ip(self):
        from django.test import RequestFactory
        from .security import client_ip

        request = RequestFactory().get(
            "/", HTTP_X_FORWARDED_FOR="1.2.3.4, 5.6.7.8", REMOTE_ADDR="127.0.0.1"
        )
        with override_settings(SECURE_PROXY_SSL_HEADER=None):
            self.assertEqual(client_ip(request), "127.0.0.1")
        with override_settings(
            SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https")
        ):
            self.assertEqual(client_ip(request), "5.6.7.8")


class BackupTests(TestCase):
    def test_backup_rejects_public_destination(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(
            MEDIA_ROOT=Path(tmp)
        ):
            with self.assertRaises(CommandError):
                call_command(
                    "backup_site",
                    str(Path(tmp) / "secrets.tar.gz"),
                    stdout=io.StringIO(),
                )


class ImportTests(TestCase):
    def run_import(self, rows, **kwargs):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "posts.json"
            path.write_text(json.dumps(rows), encoding="utf-8")
            call_command("import_posts", str(path), stdout=io.StringIO(), **kwargs)

    def test_import_default_draft_sanitization_deduplication(self):
        rows = [
            {
                "title": "Régi hír",
                "body": "<p>Hír</p><script>bad()</script>",
                "published_at": "2025-01-01T12:00:00Z",
            }
        ]
        self.run_import(rows)
        self.run_import(rows)
        self.assertEqual(Post.objects.count(), 1)
        self.assertEqual(Post.objects.first().status, "draft")
        self.assertNotIn("script", Post.objects.first().body)

    def test_dry_run_writes_nothing(self):
        self.run_import([{"title": "Hír", "body": "<p>Hír</p>"}], dry_run=True)
        self.assertFalse(Post.objects.exists())

    def test_error_rolls_back_whole_import(self):
        with self.assertRaises(CommandError):
            self.run_import([{"title": "Jó hír", "body": "<p>Hír</p>"}, {"title": ""}])
        self.assertFalse(Post.objects.exists())

    def test_wordpress_import_preserves_date(self):
        xml = """<rss xmlns:wp="http://wordpress.org/export/1.2/" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item><title>Régi bejegyzés</title><wp:post_type>post</wp:post_type><wp:status>publish</wp:status><wp:post_name>regi-bejegyzes</wp:post_name><wp:post_date_gmt>2024-02-03 10:00:00</wp:post_date_gmt><content:encoded><![CDATA[<p>Eredeti szöveg</p>]]></content:encoded></item></channel></rss>"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "export.xml"
            path.write_text(xml, encoding="utf-8")
            call_command("import_posts", str(path), stdout=io.StringIO())
        self.assertEqual(Post.objects.get().published_at.year, 2024)
        self.assertEqual(Post.objects.get().body, "<p>Eredeti szöveg</p>")
