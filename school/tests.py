"""A jogosultságok, publikálás és fájlkiszolgálás regressziós tesztjei."""
import tempfile
from pathlib import Path
from io import BytesIO,StringIO
from datetime import timedelta,time,date
from PIL import Image
from django.test import TestCase,Client,override_settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from .models import Post,Tableau,Teacher,GalleryImage,Book,SchoolYear,SchoolClass,Lesson,Achievement,Page
from .validators import validate_image,validate_pdf,clean_html
from .forms import GalleryUploadForm,form_for
from django.core.exceptions import ValidationError

def photo(name='photo.jpg'):
    b=BytesIO();Image.new('RGB',(80,60),'navy').save(b,'JPEG')
    return SimpleUploadedFile(name,b.getvalue(),content_type='image/jpeg')

class SchoolTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin=get_user_model().objects.create_superuser('owner','owner@example.test','Test-password-99281')
        cls.editor=get_user_model().objects.create_user('editor','editor@example.test','Test-password-99281',is_staff=True)
        cls.year=SchoolYear.objects.create(name='2026/2027')
        cls.teacher=Teacher.objects.create(name='Teszt Oktató',subjects='Matematika')
        cls.school_class=SchoolClass.objects.create(name='12.A',year=cls.year,teacher=cls.teacher,published=True)

    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.settings_override=override_settings(MEDIA_ROOT=Path(self.temp.name)/'uploads',DATA_DIR=Path(self.temp.name))
        self.settings_override.enable()

    def tearDown(self):
        self.settings_override.disable();self.temp.cleanup()

    def test_all_public_pages_render_without_admin_url(self):
        call_command('seed_content',stdout=StringIO())
        urls=['/','/hirek/','/oregdiakok/','/jubileumi-konyv/','/diakok/','/orarendek/','/tanarok/',
              '/eredmenyek/','/sporteredmenyek/','/felvetelizok/','/galeria/','/iskolank/tortenet/','/iskolank/adatvedelem/',
              f'/osztaly/{self.school_class.pk}/']
        for url in urls:
            with self.subTest(url=url):
                result=self.client.get(url)
                self.assertEqual(result.status_code,200)
                self.assertNotContains(result,'intezmeny-kezeles')

    def test_private_files_and_drafts_are_hidden(self):
        tableau=Tableau.objects.create(class_name='12.B',year=2025,image=photo(),published=False)
        post=Post.objects.create(title='Titkos cím',body='<p>Piszkozat</p>',cover=photo(),published=False)
        self.assertEqual(self.client.get(reverse('post',args=[post.pk])).status_code,404)
        for kind,pk in [('tablo',tableau.pk),('hir',post.pk)]:
            self.assertEqual(self.client.get(reverse('media',args=[kind,pk])).status_code,404)
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get(reverse('media',args=['tablo',tableau.pk])).status_code,404)
        self.client.force_login(self.admin)
        result=self.client.get(reverse('media',args=['tablo',tableau.pk]));self.assertEqual(result.status_code,200);result.close()

    def test_future_post_not_public(self):
        post=Post.objects.create(title='Jövőbeli',body='Szöveg',published=True,date=timezone.now()+timedelta(days=1))
        self.assertEqual(self.client.get(reverse('post',args=[post.pk])).status_code,404)
        self.assertNotContains(self.client.get('/hirek/'),'Jövőbeli')

    def test_image_serving_and_revocation(self):
        tableau=Tableau.objects.create(class_name='12.B',year=2025,image=photo(),published=True)
        url=reverse('media',args=['tablo',tableau.pk])
        result=self.client.get(url+'?size=thumb')
        self.assertEqual(result['Content-Type'],'image/jpeg');self.assertIn('no-store',result['Cache-Control'])
        data=b''.join(result.streaming_content);result.close();self.assertTrue(data.startswith(b'\xff\xd8'))
        tableau.published=False;tableau.save()
        self.assertEqual(self.client.get(url).status_code,404)
        for url in ['/uploads/','/data/school.sqlite3','/.env','/static/','/admin/','/uploads/../../config/settings.py']:
            self.assertEqual(self.client.get(url).status_code,404)

    def test_upload_validation(self):
        for value in [SimpleUploadedFile('x.jpg',b'<script>alert(1)</script>'),photo('x.svg'),photo('x.png')]:
            with self.assertRaises(ValidationError):validate_image(value)
        validate_image(photo())
        with self.assertRaises(ValidationError):validate_pdf(SimpleUploadedFile('x.pdf',b'not pdf'))
        with self.assertRaises(ValidationError):validate_pdf(SimpleUploadedFile('x.html',b'%PDF-1.4'))

    def test_html_sanitization(self):
        unsafe='<p onclick="x()">Szia <strong>világ</strong></p><script>alert(1)</script><a href="javascript:alert(1)">link</a><img src=x onerror=x()>'
        obj=Post.objects.create(title='XSS',body=unsafe,published=True)
        for text in ['<script','onclick','javascript:','<img']:self.assertNotIn(text,obj.body)
        self.assertIn('<strong>világ</strong>',obj.body)

    def test_authentication_and_throttle(self):
        url=reverse('cms-login')
        for _ in range(5):self.assertEqual(self.client.post(url,{'username':'nobody','password':'wrong'}).status_code,200)
        self.assertEqual(self.client.post(url,{'username':'nobody','password':'wrong'}).status_code,429)
        self.assertEqual(self.client.post(url,{'username':'owner','password':'Test-password-99281'}).status_code,429)
        result=Client(REMOTE_ADDR='192.0.2.2').post(url,{'username':'OWNER@example.test','password':'Test-password-99281'})
        self.assertEqual(result.status_code,302)
        self.assertIn('no-store',result['Cache-Control'])

    def test_staff_permissions_and_csrf(self):
        self.assertEqual(self.client.get(reverse('cms-dashboard')).status_code,302)
        self.client.force_login(self.editor)
        self.assertEqual(self.client.get(reverse('cms-add',args=['hirek'])).status_code,403)
        permission=Permission.objects.get(codename='add_post')
        self.editor.user_permissions.add(permission)
        self.assertEqual(self.client.get(reverse('cms-add',args=['hirek'])).status_code,200)
        strict=Client(enforce_csrf_checks=True);strict.force_login(self.admin)
        self.assertEqual(strict.post(reverse('cms-teacher-add'),{'name':'CSRF','subjects':'X'}).status_code,403)

    def test_cms_create_draft_publish_delete_and_audit(self):
        self.client.force_login(self.admin)
        fields={'title':'Teszt hír','category':'news','body':'<p>Szöveg</p>','date':'2026-01-01T09:00','action':'draft'}
        response=self.client.post(reverse('cms-add',args=['hirek']),fields)
        self.assertEqual(response.status_code,302)
        post=Post.objects.get(title='Teszt hír');self.assertFalse(post.published)
        fields['action']='publish'
        self.assertEqual(self.client.post(reverse('cms-edit',args=['hirek',post.pk]),fields).status_code,302)
        post.refresh_from_db();self.assertTrue(post.published)
        url=reverse('cms-delete',args=['hirek',post.pk]);self.client.get(url)
        self.assertTrue(Post.objects.filter(pk=post.pk).exists())
        self.assertEqual(self.client.post(url).status_code,302)
        self.assertFalse(Post.objects.filter(pk=post.pk).exists())
        from django.contrib.admin.models import LogEntry
        self.assertEqual(LogEntry.objects.filter(user=self.admin).count(),3)

    def test_all_cms_pages_render(self):
        self.client.force_login(self.admin)
        from .registry import CONTENT
        for key in CONTENT:
            for name in ['cms-list','cms-add']:
                with self.subTest(key=key,name=name):self.assertEqual(self.client.get(reverse(name,args=[key])).status_code,200)
        self.assertEqual(self.client.get(reverse('cms-gallery-upload')).status_code,200)
        self.assertEqual(self.client.get(reverse('cms-dashboard')).status_code,200)

    def test_gallery_multiple_upload_and_inline_teacher(self):
        self.client.force_login(self.admin)
        result=self.client.post(reverse('cms-gallery-upload'),{'album':'rooms','description':'Próba','published':'on','images':[photo('one.jpg'),photo('two.jpg')]})
        self.assertEqual(result.status_code,302);self.assertEqual(GalleryImage.objects.count(),2)
        self.assertEqual(self.client.post(reverse('cms-teacher-add'),{'name':'Új Tanár','subjects':'Fizika','published':'on'}).status_code,302)
        teacher=Teacher.objects.get(name='Új Tanár')
        self.client.post(reverse('cms-teacher-save',args=[teacher.pk]),{'name':'Új Tanár','subjects':'Kémia'})
        teacher.refresh_from_db();self.assertEqual(teacher.subjects,'Kémia');self.assertFalse(teacher.published)

    def test_filtering(self):
        Tableau.objects.create(class_name='12.B',year=2025,image=photo(),published=True)
        Tableau.objects.create(class_name='12.A',year=2026,image=photo(),published=True)
        response=self.client.get('/oregdiakok/?year=2025&q=12.B')
        self.assertContains(response,'12.B ballagási tablója');self.assertNotContains(response,'12.A ballagási tablója')
        Lesson.objects.create(school_class=self.school_class,day=1,period=1,starts=time(8),ends=time(8,45),subject='Matematika')
        self.assertContains(self.client.get('/orarendek/?day=1'),'Matematika')
        self.assertNotContains(self.client.get('/orarendek/?day=2'),'Matematika')
        Achievement.objects.create(student='Teszt Tanuló',school_class=self.school_class,kind='sport',sport='Úszás',event='Iskolakupa',result='1.',date=date(2026,1,1),published=True)
        self.assertContains(self.client.get('/sporteredmenyek/?sport=Úszás'),'Teszt Tanuló')
        self.assertNotContains(self.client.get('/sporteredmenyek/?sport=Futás'),'Teszt Tanuló')

    def test_wordpress_import_idempotent_and_safe(self):
        xml='''<?xml version="1.0"?><rss xmlns:wp="http://wordpress.org/export/1.2/" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item><title>Régi hír</title><link>https://bankis.hu/regi/</link><guid>old-123</guid><wp:post_type>post</wp:post_type><wp:status>publish</wp:status><wp:post_date_gmt>2020-01-01 09:00:00</wp:post_date_gmt><content:encoded><![CDATA[<p>Régi szöveg</p><script>x()</script>]]></content:encoded></item></channel></rss>'''
        file=Path(self.temp.name)/'export.xml';file.write_text(xml,encoding='utf-8')
        call_command('import_wordpress',str(file),stdout=StringIO());call_command('import_wordpress',str(file),stdout=StringIO())
        self.assertEqual(Post.objects.count(),1);post=Post.objects.first()
        self.assertFalse(post.published);self.assertNotIn('<script',post.body);self.assertEqual(post.date.year,2020)

    def test_backup(self):
        import sqlite3
        from contextlib import closing
        database=Path(self.temp.name)/'source.sqlite3'
        with closing(sqlite3.connect(database)) as db:
            db.execute('CREATE TABLE proof (value TEXT)')
            db.execute("INSERT INTO proof VALUES ('saved')")
            db.commit()
        with override_settings(DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':database}}):
            call_command('backup_school',output=self.temp.name,stdout=StringIO())
        import zipfile
        target=next(Path(self.temp.name).glob('banki-mentes-*.zip'))
        with zipfile.ZipFile(target) as archive:
            self.assertIn('school.sqlite3',archive.namelist())
            restored=Path(self.temp.name)/'restored.sqlite3'
            restored.write_bytes(archive.read('school.sqlite3'))
        with closing(sqlite3.connect(restored)) as db:
            self.assertEqual(db.execute('SELECT value FROM proof').fetchone()[0],'saved')
        self.assertFalse(list(Path(self.temp.name).glob('.database-*')))

    def test_pdf_attachment_and_book_page(self):
        from .management.commands.seed_demo import sample_pdf
        book=Book.objects.create(name='Próba',pdf=SimpleUploadedFile('book.pdf',sample_pdf()),published=True)
        response=self.client.get(reverse('media',args=['konyv',book.pk]))
        self.assertIn('attachment',response['Content-Disposition']);response.close()
        self.assertContains(self.client.get('/jubileumi-konyv/'),'book-canvas')

    def test_readonly_get_logout_and_delete(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse('cms-logout')).status_code,405)
        self.assertEqual(self.client.get(reverse('cms-teacher-add')).status_code,405)

    def test_post_gallery_visibility_follows_publication(self):
        image=GalleryImage.objects.create(name='Private photo',image=photo(),published=False)
        post=Post.objects.create(title='Gallery article',body='Report',gallery_cover=image,published=False)
        post.gallery.add(image)
        url=reverse('media',args=['galeria',image.pk])
        self.assertEqual(self.client.get(url).status_code,404)
        post.published=True;post.save()
        response=self.client.get(url);self.assertEqual(response.status_code,200);response.close()
        self.assertContains(self.client.get(reverse('post',args=[post.pk])),'Private photo')
        self.assertNotContains(self.client.get('/galeria/'),'Private photo')
        post.published=False;post.save()
        self.assertEqual(self.client.get(url).status_code,404)

    def test_pdf_parser_rejects_header_only_and_encrypted(self):
        from pypdf import PdfWriter
        with self.assertRaises(ValidationError):validate_pdf(SimpleUploadedFile('bad.pdf',b'%PDF-1.7 fake'))
        writer=PdfWriter();writer.add_blank_page(width=100,height=100);writer.encrypt('private')
        data=BytesIO();writer.write(data)
        with self.assertRaises(ValidationError):validate_pdf(SimpleUploadedFile('locked.pdf',data.getvalue()))

    def test_served_pdf_excludes_active_document_actions(self):
        from pypdf import PdfWriter,PdfReader
        writer=PdfWriter();writer.add_blank_page(width=100,height=100);writer.add_js('app.alert(1)')
        data=BytesIO();writer.write(data)
        book=Book.objects.create(name='Test',pdf=SimpleUploadedFile('book.pdf',data.getvalue()),published=True)
        response=self.client.get(reverse('media',args=['konyv',book.pk]))
        payload=b''.join(response.streaming_content);response.close()
        reader=PdfReader(BytesIO(payload))
        self.assertNotIn('/OpenAction',reader.trailer['/Root'])
        self.assertNotIn('/Names',reader.trailer['/Root'])

    def test_documents_require_publication(self):
        from .models import Document
        from .management.commands.seed_demo import sample_pdf
        item=Document.objects.create(name='Policy',pdf=SimpleUploadedFile('policy.pdf',sample_pdf()),published=False)
        url=reverse('media',args=['dokumentum',item.pk])
        self.assertEqual(self.client.get(url).status_code,404)
        item.published=True;item.save()
        self.assertContains(self.client.get('/dokumentumok/'),'Policy')
        response=self.client.get(url);self.assertEqual(response.status_code,200);response.close()
