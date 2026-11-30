from django.conf import settings
from django.contrib import admin
from django.urls import path
from school import views, cms, timetables
from school import server_status

prefix = settings.ADMIN_PATH + '/'
urlpatterns = [
    path('',views.home,name='home'),
    path('iskolank/',views.about,name='about'), path('kapcsolat/',views.contact,name='contact'),
    path('hirek/',views.news,name='news'), path('hirek/<int:pk>/',views.post,name='post'),
    path('oregdiakok/',views.alumni,name='alumni'), path('jubileumi-konyv/',views.book,name='book'),
    path('diakok/',views.students,name='students'), path('osztaly/<int:pk>/',views.class_detail,name='class'),
    path('orarendek/',views.timetable,name='timetable'), path('tanarok/',views.teachers,name='teachers'),
    path('eredmenyek/',views.achievements,name='achievements'), path('sporteredmenyek/',views.achievements,{'sport_only':True},name='sports'),
    path('felvetelizok/',views.admissions,name='admissions'), path('kepzes/<int:pk>/',views.program,name='program'),
    path('galeria/',views.gallery,name='gallery'), path('iskolank/<slug:slug>/',views.page,name='page'),
    path('dokumentumok/',views.documents,name='documents'),
    path('fajl/<slug:kind>/<int:pk>/',views.media,name='media'), path('robots.txt',views.robots),
    path('orarend-fajl/<int:pk>/',timetables.download,name='timetable-download'),
    path(prefix+'orarend-adatfajl/<int:pk>/',timetables.download,{'data':True},name='timetable-data-download'),
    path(prefix+'orarend-statisztika/',timetables.statistics,name='cms-timetable-stats'),
    path(prefix+'orarend-csv-minta/',timetables.csv_template,name='cms-timetable-csv'),
    path(prefix,cms.dashboard,name='cms-dashboard'),
    path(prefix+'status/',server_status.status,name='cms-status'),
    path(prefix+'status/action/',server_status.action,name='cms-status-action'),
    path(prefix+'belepes/',cms.StaffLogin.as_view(),name='cms-login'),
    path(prefix+'kilepes/',cms.logout_view,name='cms-logout'),
    path(prefix+'kepek-feltoltese/',cms.gallery_upload,name='cms-gallery-upload'),
    path(prefix+'oktato-mentes/',cms.teacher_save,name='cms-teacher-add'),
    path(prefix+'oktato-mentes/<int:pk>/',cms.teacher_save,name='cms-teacher-save'),
    path(prefix+'rendszer/',admin.site.urls),
    path(prefix+'<slug:key>/',cms.listing,name='cms-list'),
    path(prefix+'<slug:key>/uj/',cms.edit,name='cms-add'),
    path(prefix+'<slug:key>/<int:pk>/',cms.edit,name='cms-edit'),
    path(prefix+'<slug:key>/<int:pk>/torles/',cms.delete,name='cms-delete'),
]
