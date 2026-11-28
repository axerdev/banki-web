"""Kizárólag helyi bemutatóadatok; nincs valódi diák vagy fénykép."""
from datetime import date,time,timedelta
from io import BytesIO
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.files.base import ContentFile
from django.utils import timezone
from PIL import Image, ImageDraw, ImageFont
from school.models import Teacher,SchoolClass,SchoolYear,Tableau,Post,Lesson,Achievement,Program,Book,GalleryImage,Timetable,TimetableEntry

def sample_image(label="DEMO - 12.A - 2026"):
    image=Image.new('RGB',(2400,1500),'#f6f4ee'); draw=ImageDraw.Draw(image)
    draw.rectangle((40,40,2360,1460),outline='#19374a',width=8)
    draw.text((140,120),label,fill='#19374a',font_size=95)
    draw.text((140,255),'Tesztabra. Nem valodi diakok vagy tablok.',fill='#963e46',font_size=45)
    for row in range(3):
        for col in range(6):
            x=150+col*360;y=400+row*320
            draw.rectangle((x,y,x+280,y+210),fill='#e1e6e3',outline='#19374a',width=3)
            draw.text((x+25,y+230),f'Minta {row*6+col+1:02}',fill='#19374a',font_size=32)
    data=BytesIO();image.save(data,format='JPEG',quality=93);return data.getvalue()

def sample_pdf():
    objects=[]
    def obj(text): objects.append(text.encode('ascii'));return len(objects)
    obj('<< /Type /Catalog /Pages 2 0 R >>')
    obj('<< /Type /Pages /Kids [4 0 R 6 0 R 8 0 R] /Count 3 >>')
    obj('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    for n in range(1,4):
        stream=f'BT /F1 30 Tf 60 700 Td (DEMO - Jubileumi konyv) Tj 0 -60 Td /F1 20 Tf ({n}. oldal / 3) Tj 0 -50 Td (Ez egy technikai mintadokumentum.) Tj ET'
        obj(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents {len(objects)+2} 0 R >>')
        obj(f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream')
    data=b'%PDF-1.4\n';offsets=[0]
    for n,o in enumerate(objects,1): offsets.append(len(data));data+=f'{n} 0 obj\n'.encode()+o+b'\nendobj\n'
    xref=len(data);data+=f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode()
    for offset in offsets[1:]: data+=f'{offset:010d} 00000 n \n'.encode()
    data+=f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF'.encode()
    return data

def timetable_image(class_name, rows):
    """A demó tanórákból rajzolt pontos teszttábla, saját mintaszöveggel."""
    image = Image.new('RGB',(2200,1440),'white'); draw = ImageDraw.Draw(image)
    draw.text((60,30),f'{class_name} - MINTA ORAREND',fill='#19374a',font_size=64)
    draw.text((60,115),'Bemutatoadat. Nem az iskola ervenyes orarendje.',fill='#963e46',font_size=32)
    left,top,cell_w,cell_h=160,220,220,220
    for period in range(1,10):
        x=left+(period-1)*cell_w
        draw.text((x+80,165),str(period),fill='black',font_size=40)
        draw.line((x,top,x,top+5*cell_h),fill='#a4aeb1',width=2)
    for day,label in enumerate(['Hetfo','Kedd','Szerda','Csut.','Pentek'],1):
        y=top+(day-1)*cell_h
        draw.text((18,y+85),label,fill='black',font_size=30)
        draw.line((0,y,2140,y),fill='black',width=3)
        day_rows=[row for row in rows if row['day']==day]
        for row in day_rows:
            x=left+(row['period']-1)*cell_w
            split=bool(row['group'])
            offset=110 if row['group'].startswith('2.') else 0
            height=110 if split else cell_h
            width=cell_w*row['period_count']
            draw.rectangle((x,y+offset,x+width,y+offset+height),fill='white',outline='#8f999c',width=2)
            short={'Matematika':'Mat','Magyar nyelv':'Magy','Tortenelem':'Tori','Angol nyelv':'Angol','Digitalis kultura':'Dig.kult.','Testneveles':'Tesi','Szakmai alapok':'Szakalap'}[row['subject']]
            draw.text((x+16,y+offset+25),short,fill='#19374a',font_size=36)
            draw.text((x+16,y+offset+75 if split else y+150),row['group'] or row['room'],fill='#52636b',font_size=23)
    draw.rectangle((0,top,2140,top+5*cell_h),outline='black',width=4)
    data=BytesIO();image.save(data,'PNG');return data.getvalue()

class Command(BaseCommand):
    help='Jelolt bemutatoadatok: 8 osztaly, 8 tanar, 4 hir, 8 eredmeny es orarendek.'
    def handle(self,*args,**options):
        if not settings.DEBUG:
            raise CommandError('Demóadat csak DEBUG=1 módban hozható létre.')
        year,_=SchoolYear.objects.get_or_create(name='2026/2027')
        teacher_data=[('Kovács Anna','Matematika'),('Nagy Péter','Informatika'),('Szabó Éva','Magyar nyelv és irodalom'),('Tóth Gábor','Történelem'),('Varga Júlia','Angol nyelv'),('Kiss Tamás','Testnevelés'),('Horváth Eszter','Szakmai alapok'),('Farkas András','Szakmai gyakorlat')]
        teachers=[Teacher.objects.get_or_create(name='DEMO – '+name,defaults={'subjects':subject,'role':'Bemutató oktató','published':True})[0] for name,subject in teacher_data]
        program,_=Program.objects.get_or_create(name='DEMO – Informatikai képzés',defaults={'kind':'Technikum','duration':'5 év','description':'Bemutatóadat. Nem aktuális felvételi ajánlat.','published':True})
        program_b,_=Program.objects.get_or_create(name='DEMO – Műszaki képzés',defaults={'kind':'Technikum','duration':'5 év','description':'Bemutatóadat: műszaki alapismeretek, tervezés és gyakorlati műhelymunka.','published':True})
        classes=[]
        subjects=['Matematika','Magyar nyelv','Tortenelem','Angol nyelv','Digitalis kultura','Testneveles']
        teacher_index=[0,2,3,4,1,5]
        times=[('07:40','08:25'),('08:30','09:15'),('09:25','10:10'),('10:30','11:15'),('11:25','12:10'),('12:20','13:05'),('13:15','14:00'),('14:10','14:55'),('15:00','15:45')]
        for index,name in enumerate(['9.A','9.B','10.A','10.B','11.A','11.B','12.A','12.B']):
            classroom,new=SchoolClass.objects.get_or_create(name='DEMO '+name,year=year,defaults={'teacher':teachers[index],'program':program if index%2==0 else program_b,'student_count':24+index,'published':True})
            classes.append(classroom)
            if new: classroom.photo.save('demo.jpg',ContentFile(sample_image('DEMO - '+name+' - 2026/2027')))
            rows=[]
            for day in range(1,6):
                for period in range(1,7):
                    subject_idx=(period+day+index-2)%6
                    rows.append(dict(day=day,period=period,period_count=1,starts=time.fromisoformat(times[period-1][0]),ends=time.fromisoformat(times[period-1][1]),subject=subjects[subject_idx],teacher=teachers[teacher_index[subject_idx]].name,room=str(101+index),group='',weeks='1'))
            for group,teacher in [('1. csoport',teachers[6]),('2. csoport',teachers[7])]:
                rows.append(dict(day=2,period=8,period_count=2,starts=time(14,10),ends=time(15,45),subject='Szakmai alapok',teacher=teacher.name,room='Műhely',group=group,weeks='1'))
            edition,new=Timetable.objects.get_or_create(school_class=classroom,title='DEMO – heti órarend',valid_from=date(2026,9,1),defaults={'published':True})
            if new:
                edition.original.save(f'demo-{name}.png',ContentFile(timetable_image(name,rows)))
                TimetableEntry.objects.bulk_create([TimetableEntry(timetable=edition,**row) for row in rows])
        for year_number in range(2023,2027):
            tableau,new=Tableau.objects.get_or_create(class_name='DEMO 12.A',year=year_number,defaults={'published':True})
            if new: tableau.image.save('demo.jpg',ContentFile(sample_image(f'DEMO - 12.A - {year_number}')))
        covers=list(GalleryImage.objects.filter(published=True))
        articles=[('Nyílt nap az iskolában','news','Ismerd meg képzéseinket, tantermeinket és az iskolai életet a nyílt nap alkalmával!'),
          ('Diákjaink legújabb eredményei','news','Büszkék vagyunk tanulóink tanulmányi, szakmai és sportversenyeken elért sikereire.'),
          ('Iskolai programok és események','events','Tekintsd meg a közelmúlt eseményeit, programjait és a diákélet fontos pillanatait!'),
          ('Modern oktatás, új lehetőségek','news','Fedezd fel, milyen környezetben és milyen lehetőségek mellett tanulhatnak diákjaink.')]
        for i,(title,category,summary) in enumerate(articles):
            Post.objects.get_or_create(import_key=f'demo:home:{i}',defaults={'title':'DEMO – '+title,'category':category,'summary':summary,
                'body':'<p><strong>Ez egy példa-bejegyzés, nem valódi eseményhirdetés.</strong></p><p>'+summary+'</p><h2>Próbáld ki a szerkesztőt!</h2><p>A szöveg, a borítókép és a megjelenés időpontja az adminfelületen módosítható.</p>',
                'author_name':'Bemutató szerkesztőség','date':timezone.now()-timedelta(days=i),'gallery_cover':covers[i%len(covers)] if covers else None,'published':True})
        results=[('sport','Atlétika','Városi futóverseny','1. helyezés'),('it','','Programozó csapatverseny','2. helyezés'),('academic','','Matematikaverseny','3. helyezés'),('professional','','Műszaki tervezőverseny','Különdíj'),('sport','Labdarúgás','Iskolák kupája','2. helyezés'),('academic','','Angol nyelvi verseny','1. helyezés'),('it','','Robotika kihívás','Döntős'),('sport','Kosárlabda','Városi bajnokság','3. helyezés')]
        for i,(kind,sport,event,result) in enumerate(results):
            Achievement.objects.get_or_create(student=f'DEMO {i+1}. csapat',school_class=classes[i],event='DEMO – '+event,defaults={'kind':kind,'sport':sport,'result':result,'date':date(2026,10,5)+timedelta(days=i*3),'description':'Bemutatóadat a keresők és szűrők kipróbálásához.','published':True})
        book,new=Book.objects.get_or_create(name='DEMO – Jubileumi könyv',defaults={'published':not Book.objects.filter(published=True).exists()})
        if new: book.pdf.save('demo.pdf',ContentFile(sample_pdf()))
        self.stdout.write(self.style.SUCCESS('A bemutatóadatok elkészültek. A meglévő tartalmakat nem írtuk felül.'))
