from .models import Post, Tableau, SchoolClass, Teacher, GalleryImage, Book, Program, Lesson, Achievement, Page, SchoolYear, Document, Timetable, TimetableEntry

# Egy bejegyzés = egy admin menüpont és a hozzá tartozó Django-modell.
CONTENT = {
    'hirek': (Post, 'Blogbejegyzések', 'Új blogbejegyzés'),
    'tablok': (Tableau, 'Tablók', 'Tabló feltöltése'),
    'osztalyok': (SchoolClass, 'Osztályok és osztályképek', 'Új osztály'),
    'tanarok': (Teacher, 'Oktatók és tantárgyak', 'Új oktató'),
    'galeria': (GalleryImage, 'Képgaléria', 'Új galériakép'),
    'dokumentumok': (Document, 'Dokumentumok', 'Dokumentum feltöltése'),
    'konyvek': (Book, 'Jubileumi könyv', 'Könyv feltöltése'),
    'orarend-fajlok': (Timetable, 'Órarendek feltöltése', 'Órarend feltöltése'),
    'orarendi-adatok': (TimetableEntry, 'Kereshető tanórák', 'Tanóra kézi rögzítése'),
    'orarend': (Lesson, 'Korábbi kézi órarendek', 'Új tanóra'),
    'eredmenyek': (Achievement, 'Sport- és versenyeredmények', 'Új eredmény'),
    'kepzesek': (Program, 'Képzések', 'Új képzés'),
    'oldalak': (Page, 'Tájékoztató oldalak', 'Új oldal'),
    'tanevek': (SchoolYear, 'Tanévek', 'Új tanév'),
}
