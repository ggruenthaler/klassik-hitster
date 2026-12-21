from tracks import T
import extra, hashlib, urllib.parse, random
def _p(fn):
    n=fn.replace(' ','_'); h=hashlib.md5(n.encode()).hexdigest()
    return h[0]+'/'+h[:2]+'/'+urllib.parse.quote(n,safe="-._~!*'()")
_X=list(extra.X); random.Random(2112).shuffle(_X)
PIECES = list(T) + [(c,w,e,y,ep,_p(fn)) for (c,w,e,y,ep,fn,lv) in _X]
LEVELS = [lv for *_,lv in _X]

# Ersatzaufnahmen (Kartennummer -> Commons-Dateiname); Nummern bleiben gleich
OVERRIDE={11:"20091104 Alisa Weilerstein and Jason Yoder - Saint Saëns' The Swan.ogg",
 44:"Bach - Cello Suite no. 1 in G major, BWV 1007 - I. Prélude.ogg",
 83:"Klaviersonate Nr. 21 C-Dur op. 53 Waldstein - I. Allegro con brio.ogg",
 37:"Ride of the Valkyries.ogg",
 72:"Sergei Rachmaninov - Concerto no. 2 for Piano and Orchestra in C minor - 1. Moderato (Sviatoslav Richter, Stanisław Wisłocki, Warsaw National Philharmonic Orchestra, 1959).flac",
 115:"Wolfgang Amadeus Mozart - sonata no. 16 in c major, k.545 'sonata facile' - i. allegro.ogg",
 24:"Kevin MacLeod - Erik Satie Gymnopedie No 1.ogg",
 96:"Satie - Gnossienne 1.ogg",
 54:"FAE Piano cafe - Mendelssohn's Songs Without Words, Book 6, Op. 67, No. 4, Presto (Spinner's Song), MWV U 182.ogg"}
for _n,_fn in OVERRIDE.items():
    PIECES[_n-1]=PIECES[_n-1][:5]+(_p(_fn),)

# Ersatzstücke (Kartennummer -> neues Stück), weil es keine gut klingende freie Aufnahme des alten gab
_Q=" (Musopen String Quartet).flac"; _S=" (Musopen Symphony).flac"
REPLACE={
 3:("Ludwig van Beethoven","Streichquartett B-Dur","op. 18 Nr. 6, 1. Satz","1800","Klassik","Beethoven - String Quartet No. 6 in B flat major, Op. 18 No. 6 - I. Allegro con brio"+_Q),
 13:("Nikolai Rimski-Korsakow","Russische Ostern","Ouvertüre","1888","Romantik","Rimsky Korsakov - Russian Easter Festival Overture, Op. 36"+_S),
 30:("Antonín Dvořák","Amerikanisches Quartett","op. 96, 1. Satz","1893","Romantik","Dvořák - String Quartet No. 12 in F major, Op. 96 'American' - I. Allegro ma non troppo"+_Q),
 32:("Felix Mendelssohn Bartholdy","Schottische Sinfonie","3. Sinfonie, 2. Satz","1842","Romantik","Mendelssohn - Symphony No. 3 in A minor, Op. 56 'Scottish' - II. Vivace non troppo"+_S),
 70:("Felix Mendelssohn Bartholdy","Streichquartett f-Moll","op. 80, 1. Satz","1847","Romantik","Mendelssohn - String Quartet No. 6 in F minor, Op. 80 - I. Allegro vivace assai"+_Q),
 92:("Peter Tschaikowsky","Sinfonie Nr. 6 „Pathétique“","3. Satz","1893","Romantik","Tchaikovsky - Symphony No. 6 in B minor, Op. 74 'Pathétique' - III. Allegro molto vivace"+_S),
 101:("Wolfgang Amadeus Mozart","Streichquartett d-Moll","KV 421, 1. Satz","1783","Klassik","Mozart - String Quartet No. 15 in D minor, K421 - I. Allegro moderato"+_Q),
 1:("Frédéric Chopin","Grande Valse brillante","Walzer Es-Dur op. 18","1833","Romantik","Chopin - Waltz No. 1 in E-flat major, Op. 18 'Grande Valse Brillante' (Olga Gurevich).flac"),
 20:("Franz Schubert","Klaviersonate c-Moll","D 958, 1. Satz","1828","Romantik","Schubert - Piano Sonata No. 19 in C minor, D958 - I. Allegro (Paul Pitman).flac"),
 23:("Frédéric Chopin","Polonaise fis-Moll","op. 44","1841","Romantik","Chopin - Polonaise No. 5 in F-sharp minor, Op. 44 (Olga Gurevich).flac"),
 31:("Franz Schubert","Klaviersonate a-Moll","D 784, 1. Satz","1823","Romantik","Schubert - Piano Sonata No. 14 in A minor, D784 - I. Allegro giusto (Paul Pitman).flac"),
 62:("Frédéric Chopin","Fantasie f-Moll","op. 49","1841","Romantik","Chopin - Fantasia in F minor, Op. 49 (Olga Gurevich).flac"),
 67:("Antonín Dvořák","Streichquartett Es-Dur","op. 51, 2. Satz (Dumka)","1879","Romantik","Dvořák - String Quartet No. 10 in E flat major, Op. 51 (B92) - II. Dumka. Andante con moto - Vivace"+_Q),
 69:("Josef Suk","Meditation über den Wenzelschoral","op. 35a","1914","Romantik","Suk - Meditation on the Old Czech Chorale Saint Wenceslas, Op. 35a"+_Q),
 73:("Franz Schubert","Klaviersonate D-Dur","D 850, Scherzo","1825","Romantik","Schubert - Piano Sonata No. 17 in D major, D850 - III. Scherzo (Allegro vivace) (Paul Pitman).flac"),
 98:("Frédéric Chopin","Andante spianato und Grande Polonaise","op. 22","1834","Romantik","Chopin - Andante spianato & Grande Polonaise, Op. 22 (Olga Gurevich).flac"),
 112:("Frédéric Chopin","Walzer a-Moll","op. 34 Nr. 2","1838","Romantik","Chopin - Waltz No. 3 in A minor, Op. 34 No. 2 (Olga Gurevich).flac"),
 105:("Joseph Haydn","Lerchenquartett","op. 64 Nr. 5, 1. Satz","1790","Klassik","Haydn - String Quartet, Op. 64 No. 5 in D major 'The Lark' - I. Allegro moderato"+_Q),
}
for _n,_t in REPLACE.items():
    PIECES[_n-1]=_t[:5]+(_p(_t[5]),)
