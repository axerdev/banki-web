"""A WordPress Eszközök > Exportálás XML-fájljának helyi, ismételhető importja."""
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from defusedxml import ElementTree as ET
from django.core.management.base import BaseCommand,CommandError
from django.core.files.base import ContentFile
from django.utils import timezone
from django.utils.html import strip_tags
from school.models import Post,GalleryImage
from school.validators import validate_image,clean_html

NS={'wp':'http://wordpress.org/export/1.2/','content':'http://purl.org/rss/1.0/modules/content/','dc':'http://purl.org/dc/elements/1.1/'}

class Command(BaseCommand):
    help='WordPress WXR XML importja piszkozatként; képimporthoz másold mellé a wp-content/uploads mappát.'
    def add_arguments(self,parser):
        parser.add_argument('xml')
        parser.add_argument('--uploads',help='A korábbi wp-content/uploads mappa helyi útvonala')
        parser.add_argument('--publish',action='store_true',help='A WordPressben is publikált bejegyzések közzététele')
    def handle(self,*args,**options):
        file=Path(options['xml'])
        if not file.is_file() or file.stat().st_size>100*1024*1024: raise CommandError('Hiányzó vagy 100 MB-nál nagyobb XML.')
        try: root=ET.parse(file).getroot()
        except Exception as exc: raise CommandError(f'Az XML nem olvasható: {exc}') from exc
        entries=root.findall('channel/item')
        uploads=Path(options['uploads']).resolve() if options['uploads'] else None
        attachments={};missing=0
        from urllib.parse import urlparse,unquote
        if uploads:
            for entry in entries:
                if entry.findtext('wp:post_type','',NS)!='attachment': continue
                url=entry.findtext('wp:attachment_url','',NS)
                path=unquote(urlparse(url).path)
                if '/uploads/' not in path: continue
                relative=path.split('/uploads/',1)[1]
                source=(uploads/relative).resolve()
                if not source.is_relative_to(uploads) or not source.is_file() or source.suffix.lower() not in {'.jpg','.jpeg','.png'}:
                    missing+=1;continue
                if source.stat().st_size>20*1024*1024: missing+=1;continue
                value=ContentFile(source.read_bytes(),name=source.name)
                try: validate_image(value)
                except Exception: missing+=1;continue
                attachments[entry.findtext('wp:post_id','',NS)]=(value,entry.findtext('title','Iskolai fénykép'),url)
        added=0;skipped=0
        for entry in entries:
            if entry.findtext('wp:post_type','',NS)!='post':continue
            link=entry.findtext('link','')
            key='wordpress:'+ (entry.findtext('guid','') or link or entry.findtext('wp:post_id','',NS))
            if len(key)>250: raise CommandError('Túl hosszú WordPress azonosító.')
            if Post.objects.filter(import_key=key).exists():skipped+=1;continue
            body=entry.findtext('content:encoded','',NS)
            stamp=entry.findtext('wp:post_date_gmt','',NS)
            try: when=datetime.strptime(stamp,'%Y-%m-%d %H:%M:%S').replace(tzinfo=ZoneInfo('UTC'))
            except ValueError: when=timezone.now()
            post=Post(title=(entry.findtext('title','Cím nélküli bejegyzés') or 'Cím nélküli bejegyzés')[:240],
                body=clean_html(body),summary=strip_tags(clean_html(body))[:300],author_name=entry.findtext('dc:creator','',NS)[:120],
                date=when,published=options['publish'] and entry.findtext('wp:status','',NS)=='publish',
                source_url=link if link.startswith(('https://','http://')) and len(link)<=200 else '',import_key=key)
            thumbnail=''
            for meta in entry.findall('wp:postmeta',NS):
                if meta.findtext('wp:meta_key','',NS)=='_thumbnail_id':thumbnail=meta.findtext('wp:meta_value','',NS)
            if thumbnail in attachments:
                value,_,_=attachments[thumbnail];value.seek(0);post.cover.save(value.name,value,save=False)
            post.full_clean();post.save()
            for aid,(value,label,url) in attachments.items():
                if url and url in body:
                    value.seek(0)
                    image=GalleryImage(name=(label or 'Iskolai fénykép')[:180],album='life',published=post.published)
                    image.image.save(value.name,value,save=False);image.full_clean();image.save();post.gallery.add(image)
            added+=1
        self.stdout.write(self.style.SUCCESS(f'Importálva: {added}; már meglévő: {skipped}; hiányzó/hibás kép: {missing}.'))
        self.stdout.write('Ellenőrizd a formázást és a képgalériákat. A beágyazások, szkriptek és WordPress rövidkódok kézi javítást igényelhetnek.')
