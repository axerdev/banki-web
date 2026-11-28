"""Órarend: eredeti fájl, engedélyezés, import, csoportórák és verziók."""
from datetime import date,time,timedelta
from io import StringIO
from pathlib import Path
import tempfile
from django.conf import settings
from django.test import TestCase,override_settings
from django.core.management import call_command
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.forms import AdminPasswordChangeForm, SetPasswordForm
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from .models import Timetable,TimetableEntry,SchoolYear,SchoolClass,Post,Teacher,Achievement,Tableau
from .forms import TimetableForm
from .timetable_import import parse_data,parse_xml
from .timetables import current_timetables
from .tests import photo

class TimetableTests(TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.override=override_settings(MEDIA_ROOT=Path(self.temp.name)/'uploads',DATA_DIR=Path(self.temp.name))
        self.override.enable()
        self.year=SchoolYear.objects.create(name='2026/2027')
        self.cls=SchoolClass.objects.create(name='9.A',year=self.year,published=True)
        self.admin=get_user_model().objects.create_superuser('reviewer','test@example.test','Z8!rTp')
        self.xml=(settings.BASE_DIR/'assets/orarend-minta.xml').read_bytes()
    def tearDown(self):
        self.override.disable();self.temp.cleanup()
    def upload_xml(self,raw=None):
        return SimpleUploadedFile('orarend.xml',self.xml if raw is None else raw)
    def edition(self,**overrides):
        fields=dict(school_class=self.cls,title='Őszi órarend',valid_from=timezone.localdate(),original=photo(),published=True)
        fields.update(overrides)
        return Timetable.objects.create(**fields)
    def test_password_boundary_in_admin_and_user_forms(self):
        for staff in (False,True):
            user=get_user_model()(username='unique-account',is_staff=staff)
            with self.assertRaises(ValidationError): validate_password('Z8!rT',user)
            validate_password('Z8!rTp',user)
            for Form in (SetPasswordForm,AdminPasswordChangeForm):
                names=('password1','password2') if Form is AdminPasswordChangeForm else ('new_password1','new_password2')
                form=Form(user,{names[0]:'Z8!rTp',names[1]:'Z8!rTp'})
                self.assertTrue(form.is_valid(),form.errors)
    def test_xml_double_period_and_parallel_groups(self):
        rows=parse_data(self.upload_xml(),'9.A')
        self.assertEqual(len(rows),3)
        self.assertEqual(sum(r['period_count'] for r in rows),5)
        self.assertEqual([r['group'] for r in rows],['','1. csoport','2. csoport'])
        self.assertEqual(rows[1]['ends'],time(15,45))
        self.assertNotIn(3,[r['day'] for r in rows])  # other class excluded
        numeric=self.xml.replace(b'days="10000"',b'day="1"').replace(b'days="01000"',b'day="2"').replace(b'days="00100"',b'day="3"')
        self.assertEqual(parse_xml(numeric,'9.A'),rows)
    def test_invalid_xml_dtd_unknown_ids_and_duplicates_fail(self):
        for data in [b'<!DOCTYPE timetable [<!ENTITY leak SYSTEM "file:///etc/passwd">]><timetable>&leak;</timetable>',
            self.xml.replace(b'subjectid="S1"',b'subjectid="MISSING"'),
            self.xml.replace(b'days="10000"',b'days="00000"'),
            self.xml.replace(b'weeks="1"',b'weeks="1" terms="10"'),
            self.xml.replace(b'</cards>',b'<card lessonid="L1" days="10000" period="1" weeks="1"/></cards>')]:
            with self.subTest(data=data[:40]),self.assertRaises(ValidationError): parse_data(self.upload_xml(data),'9.A')
        with self.assertRaises(ValidationError): parse_data(self.upload_xml(),'Unknown class')
    def test_csv_validation(self):
        raw=(settings.BASE_DIR/'assets/orarend-minta.csv').read_bytes()
        self.assertEqual(len(parse_data(SimpleUploadedFile('input.csv',raw),'9.A')),3)
        for bad in [raw.replace(b'07:40',b'30:40'),raw.replace(b'nap;ora',b'x;ora'),raw.replace(b'1;1;1;',b'8;1;1;'),raw.replace(b'2;8;2;',b'2;8;0;')]:
            with self.assertRaises(ValidationError): parse_data(SimpleUploadedFile('input.csv',bad),'9.A')
    def test_upload_search_stats_and_original_download(self):
        self.client.force_login(self.admin)
        original=photo();expected=original.read();original.seek(0)
        response=self.client.post(reverse('cms-add',args=['orarend-fajlok']),{'school_class':self.cls.pk,'title':'Importált órarend','valid_from':str(timezone.localdate()),'published':'on','original':original,'import_file':self.upload_xml()})
        self.assertEqual(response.status_code,302)
        edition=Timetable.objects.get()
        self.assertEqual(edition.entries.count(),3)
        self.assertEqual(Path(edition.original.path).read_bytes(),expected)
        response=self.client.get(reverse('cms-timetable-stats'))
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context['periods'],5)
        self.assertEqual(response.context['slots'],3)
        self.assertEqual(response.context['total'],3)
        response=self.client.get(reverse('cms-timetable-stats'),{'q':'Szakmai','format':'csv'})
        self.assertEqual(response.status_code,200);self.assertContains(response,'Szakmai')
        self.client.logout()
        response=self.client.get('/orarendek/',{'class':self.cls.pk,'q':'Matematika'})
        self.assertEqual(len(response.context['entries']),1)
        self.assertContains(response,'data-image')
        response=self.client.get(reverse('timetable-download',args=[edition.pk]))
        self.assertEqual(b''.join(response.streaming_content),expected);self.assertIn('sandbox',response['Content-Security-Policy']);response.close()
        self.assertEqual(self.client.get(reverse('timetable-data-download',args=[edition.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('cms-timetable-stats')).status_code,302)
    def test_import_invalid_does_not_replace_edition(self):
        edition=self.edition()
        TimetableEntry.objects.create(timetable=edition,day=1,period=1,starts=time(8),ends=time(8,45),subject='Megőrzendő')
        self.client.force_login(self.admin)
        response=self.client.post(reverse('cms-edit',args=['orarend-fajlok',edition.pk]),{'school_class':self.cls.pk,'title':'Átírva','valid_from':str(timezone.localdate()),'published':'on','import_file':self.upload_xml(b'<bad>')})
        self.assertEqual(response.status_code,200)
        edition.refresh_from_db();self.assertEqual(edition.title,'Őszi órarend');self.assertEqual(edition.entries.count(),1)
    def test_permission_csrf_revocation_and_future(self):
        edition=self.edition(published=False)
        for url in [reverse('timetable-download',args=[edition.pk]),reverse('media',args=['orarend',edition.pk])]:
            self.assertEqual(self.client.get(url).status_code,404)
        user=get_user_model().objects.create_user('writer',is_staff=True)
        user.user_permissions.add(Permission.objects.get(codename='add_timetable'))
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('cms-timetable-stats')).status_code,403)
        response=self.client.post(reverse('cms-add',args=['orarend-fajlok']),{'school_class':self.cls.pk,'title':'No entry rights','valid_from':str(timezone.localdate()),'original':photo(),'import_file':self.upload_xml()})
        self.assertEqual(response.status_code,403);self.assertEqual(Timetable.objects.count(),1)
        from django.test import Client
        secure=Client(enforce_csrf_checks=True);secure.force_login(self.admin)
        self.assertEqual(secure.post(reverse('cms-add',args=['orarend-fajlok']),{}).status_code,403)
        future=self.edition(valid_from=timezone.localdate()+timedelta(days=1))
        self.client.logout();self.assertEqual(self.client.get(reverse('timetable-download',args=[future.pk])).status_code,404)
    def test_current_edition_no_drafts_future_or_old_double_count(self):
        old=self.edition(valid_from=timezone.localdate()-timedelta(days=10))
        current=self.edition()
        self.edition(published=False)
        self.edition(valid_from=timezone.localdate()+timedelta(days=3))
        self.assertEqual(list(current_timetables().values_list('pk',flat=True)),[current.pk])
        self.cls.published=False;self.cls.save()
        self.assertFalse(current_timetables().exists())
    def test_week_cycle_stats_and_csv_formula_escaping(self):
        edition=self.edition()
        for weeks,subject in [('10','=1+1'),('01','B heti óra')]:
            TimetableEntry.objects.create(timetable=edition,day=1,period=1,starts=time(8),ends=time(8,45),subject=subject,weeks=weeks)
        self.client.force_login(self.admin)
        response=self.client.get(reverse('cms-timetable-stats'),{'week':'2'})
        self.assertEqual(response.context['total'],1);self.assertContains(response,'B heti óra')
        response=self.client.get(reverse('cms-timetable-stats'),{'week':'1','format':'csv'})
        self.assertContains(response,"'=1+1")
    @override_settings(DEBUG=True)
    def test_demo_idempotent_and_homepage_plan(self):
        call_command('seed_content',stdout=StringIO())
        call_command('seed_demo',stdout=StringIO())
        models=[SchoolClass,Teacher,Post,Tableau,Achievement,Timetable,TimetableEntry]
        counts=[m.objects.count() for m in models]
        call_command('seed_demo',stdout=StringIO())
        self.assertEqual(counts,[m.objects.count() for m in models])
        self.assertEqual(TimetableEntry.objects.count(),256)
        self.assertEqual(Timetable.objects.count(),8)
        result=self.client.get('/')
        text=result.content.decode('utf-8')
        order=['id="school-title"','id="news-title"','id="access-title"','id="intro-title"','id="gallery-title"']
        positions=[text.index(marker) for marker in order]
        self.assertEqual(positions,sorted(positions))
        self.assertEqual(len(result.context['posts']),4)
        for route in ('/iskolank/','/kapcsolat/'): self.assertEqual(self.client.get(route).status_code,200)

    def test_pdf_original_is_unchanged_and_preview_is_valid(self):
        from .management.commands.seed_demo import sample_pdf
        from pypdf import PdfReader
        from io import BytesIO
        original=sample_pdf()
        edition=self.edition(original=SimpleUploadedFile('eredeti.pdf',original))
        result=self.client.get('/orarendek/',{'class':self.cls.pk})
        self.assertContains(result,'id="book-viewer"')
        self.assertContains(result,reverse('media',args=['orarend',edition.pk]))
        result=self.client.get(reverse('timetable-download',args=[edition.pk]))
        self.assertEqual(b''.join(result.streaming_content),original);result.close()
        result=self.client.get(reverse('media',args=['orarend',edition.pk]))
        self.assertEqual(len(PdfReader(BytesIO(b''.join(result.streaming_content))).pages),3);result.close()
