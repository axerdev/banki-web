from collections import Counter
import csv
from pathlib import Path
from django.conf import settings
from django.db.models import OuterRef, Subquery, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from .models import Timetable, TimetableEntry, SchoolClass, SchoolYear
from .cms import staff, allowed
from .timetable_import import CSV_FIELDS


def current_timetables():
    visible = Timetable.objects.filter(published=True, school_class__published=True, valid_from__lte=timezone.localdate())
    latest = visible.filter(school_class_id=OuterRef('school_class_id')).order_by('-valid_from','-pk').values('pk')[:1]
    return visible.filter(pk=Subquery(latest))


def download(request, pk, data=False):
    obj = get_object_or_404(Timetable.objects.select_related('school_class'),pk=pk)
    staff_access = request.user.is_active and request.user.is_staff and request.user.has_perm('school.view_timetable')
    public_access = obj.published and obj.school_class.published and obj.valid_from <= timezone.localdate()
    if (data and not staff_access) or (not data and not (public_access or staff_access)):
        raise Http404
    file = obj.data_file if data else obj.original
    if not file or not Path(file.path).is_file():
        raise Http404
    name = 'orarendi-adatok'+Path(file.name).suffix if data else obj.original_name
    response = FileResponse(file.open('rb'),as_attachment=True,filename=name,content_type='application/octet-stream')
    response['Cache-Control'] = 'private, no-store'
    response['Content-Security-Policy'] = "sandbox; default-src 'none'"
    return response


def selected_rows(request, rows):
    q = request.GET.get('q','').strip()[:100]
    if q:
        rows = rows.filter(Q(subject__icontains=q)|Q(teacher__icontains=q)|Q(room__icontains=q)|Q(group__icontains=q)|Q(timetable__school_class__name__icontains=q))
    day = request.GET.get('day','')
    if day in ('1','2','3','4','5'): rows = rows.filter(day=int(day))
    return rows


def csv_safe(value):
    text = str(value)
    return "'"+text if text.lstrip().startswith(('=','+','-','@','\t','\r','\n')) else text


@staff
def statistics(request):
    allowed(request,TimetableEntry,'view')
    rows = TimetableEntry.objects.filter(timetable__in=current_timetables()).select_related('timetable__school_class__year')
    year = request.GET.get('year','')
    chosen = request.GET.get('class','')
    if year.isdigit(): rows = rows.filter(timetable__school_class__year_id=year)
    else:
        latest_year = SchoolYear.objects.filter(schoolclass__timetable__in=current_timetables()).order_by('-name').first()
        if latest_year:
            year = str(latest_year.pk)
            rows = rows.filter(timetable__school_class__year=latest_year)
    if chosen.isdigit(): rows = rows.filter(timetable__school_class_id=chosen)
    rows = list(selected_rows(request,rows))
    week = request.GET.get('week','1')
    week = int(week) if week.isdigit() and 1 <= int(week) <= 16 else 1
    rows = [r for r in rows if r.weeks[(week-1) % len(r.weeks)] == '1']
    if request.GET.get('format') == 'csv':
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = 'attachment; filename="orarend-statisztika.csv"'
        response.write('\ufeff')
        writer = csv.writer(response,delimiter=';')
        writer.writerow(['tanev','osztaly','verzio']+CSV_FIELDS)
        for r in rows:
            writer.writerow([csv_safe(v) for v in [r.timetable.school_class.year.name,r.timetable.school_class.name,r.timetable.title,
                r.day,r.period,r.period_count,r.starts.strftime('%H:%M'),r.ends.strftime('%H:%M'),r.subject,r.teacher,r.room,r.group,r.weeks]])
        return response
    subjects = Counter()
    teachers = Counter()
    slots = set()
    for row in rows:
        subjects[row.subject] += row.period_count
        for name in {n.strip() for n in row.teacher.split(';') if n.strip()}:
            teachers[name] += row.period_count
        for period in range(row.period,row.period+row.period_count):
            slots.add((row.timetable.school_class_id,row.day,period))
    query = request.GET.copy(); query['format']='csv'
    return render(request,'cms/timetable_stats.html',{'title':'Órarendek keresése és statisztikái','key':'orarend-fajlok',
        'rows':rows[:300],'truncated':len(rows)>300,'total':len(rows),'periods':sum(r.period_count for r in rows),
        'slots':len(slots),'subjects':subjects.most_common(),'teacher_totals':teachers.most_common(),
        'years':SchoolYear.objects.all(),'classes':SchoolClass.objects.select_related('year'),'year':year,'chosen':chosen,
        'week':week,'weeks':range(1,17),'q':request.GET.get('q','')[:100],'download_query':query.urlencode()})


@staff
def csv_template(request):
    allowed(request,Timetable,'add')
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="orarend-minta.csv"'
    response.write('\ufeff')
    writer = csv.writer(response,delimiter=';');writer.writerow(CSV_FIELDS)
    writer.writerow([1,1,1,'07:40','08:25','Matematika','Minta Tanár','101','','1'])
    writer.writerow([2,8,2,'14:10','15:45','Szakmai alapok','Minta Oktató','Műhely','1. csoport','1'])
    writer.writerow([2,8,2,'14:10','15:45','Szakmai alapok','Másik Minta Oktató','102','2. csoport','1'])
    return response
