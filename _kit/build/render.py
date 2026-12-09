import json, re, subprocess, sys, os, copy, html
from bs4 import BeautifulSoup, NavigableString, Tag, Comment

SRC = '/home/claude/site4/project'
OUT = '/home/claude/export'
# Les formulaires sont reçus par Netlify Forms (gratuit) sur l'ancien projet Netlify ; le site lui-même est servi par Cloudflare Pages.
FORMS_HOST = 'https://funny-puffpuff-28f423.netlify.app'
DOMAIN = 'https://anglesiomoto.com'
LANGS = [('fr', 'Main.dc.html', ''), ('en', 'Main-en.dc.html', 'en/'), ('it', 'Main-it.dc.html', 'it/'), ('es', 'Main-es.dc.html', 'es/')]
FILE2URL = {f: '/' + p for _, f, p in LANGS}
IMGEXT = {fn.split('.')[0]: fn for fn in os.listdir(OUT + '/img')}
MERCI = {'fr': 'Merci, votre demande a bien été envoyée. Nous revenons vers vous rapidement.',
         'en': 'Thank you, your request has been sent. We will get back to you shortly.',
         'it': 'Grazie, la tua richiesta è stata inviata. Ti ricontatteremo al più presto.',
         'es': 'Gracias, tu solicitud se ha enviado. Te responderemos en breve.'}
BACK = {'fr': 'Retour au site', 'en': 'Back to the site', 'it': 'Torna al sito', 'es': 'Volver al sitio'}
SUBJ = {'vendre': 'Site : moto proposée à la vente', 'recherche': 'Site : recherche à la carte', 'rdv': 'Site : demande de rendez-vous'}

HOLE = re.compile(r'\{\{\s*([^}]+?)\s*\}\}')


def img_url(u):
    m = re.match(r'/_blob/([0-9a-f]{32})', u or '')
    return '/img/' + IMGEXT[m.group(1)] if m else u


def lookup(ctx, path):
    path = path.strip()
    if path in ('true', 'false'):
        return path == 'true'
    cur = ctx
    for part in path.split('.'):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def sub(text, ctx):
    def r(m):
        v = lookup(ctx, m.group(1))
        return '' if v is None or isinstance(v, (dict, list)) else str(v)
    return HOLE.sub(r, text)


def render(node, ctx, soup):
    out = []
    for ch in list(node.children):
        if isinstance(ch, Comment):
            continue
        if isinstance(ch, NavigableString):
            out.append(NavigableString(sub(str(ch), ctx)))
            continue
        if ch.name == 'sc-for':
            lst = lookup(ctx, HOLE.search(ch['list']).group(1)) or []
            name = ch['as']
            for item in lst:
                c2 = dict(ctx); c2[name] = item
                out.extend(render(ch, c2, soup))
            continue
        if ch.name == 'sc-if':
            if lookup(ctx, HOLE.search(ch['value']).group(1)):
                out.extend(render(ch, ctx, soup))
            continue
        new = soup.new_tag(ch.name)
        for k, v in ch.attrs.items():
            if k.startswith('hint-'):
                continue
            if isinstance(v, list):
                v = ' '.join(v)
            if k.lower() == 'onclick':
                continue
            v = sub(v, ctx)
            if k == 'src':
                v = img_url(v)
            if k == 'href' and v in FILE2URL:
                v = FILE2URL[v]
            new[k] = v
        for c in render(ch, ctx, soup):
            new.append(c)
        out.append(new)
    return out


def build(lang, fname, prefix):
    raw = open(os.path.join(SRC, fname), encoding='utf-8').read()
    vals = json.loads(subprocess.check_output(['node', '/home/claude/build/vals.js', os.path.join(SRC, fname)], text=True))
    soup = BeautifulSoup(raw, 'html.parser')
    xdc = soup.find('x-dc')
    helmet = xdc.find('helmet')
    head_bits = ''.join(str(c) for c in helmet.children)
    helmet.extract()
    body = BeautifulSoup('', 'html.parser')
    nodes = render(xdc, vals, body)
    for n in nodes:
        body.append(n)
    # hero slideshow hooks
    hero = body.find('section', id='accueil')
    imgs = hero.find_all('img', recursive=False)
    for k, im in enumerate(imgs):
        im['data-slide'] = str(k)
        if k:
            im['loading'] = 'lazy'
    bars = hero.select('div[role=group] button')
    for k, b in enumerate(bars):
        b['data-go'] = str(k)
    hero.find('button', attrs={'aria-label': re.compile('.')}, string=None)
    btns = [b for b in hero.find_all('button') if not b.has_attr('data-go')]
    if len(btns) == 2:
        btns[0]['data-prev'] = ''
        btns[1]['data-next'] = ''
    # caption hooks
    titre_p = hero.find('p', string=vals['slides'][0]['titre'])
    texte_p = hero.find('p', string=vals['slides'][0]['texte'])
    if titre_p: titre_p['data-cap'] = 'titre'
    if texte_p: texte_p['data-cap'] = 'texte'
    for a in hero.find_all('a'):
        if a.get('href') == vals['slides'][0]['lien'] and vals['slides'][0]['cta'] in a.get_text():
            a['data-cap'] = 'cta'
    # forms
    ids = {'vendre': 'vendre', 'recherche': 'recherche', 'rdv': 'rdv'}
    for sid in ids:
        sec = body.find('section', id=sid)
        form = sec.find('form') if sec else None
        if not form:
            continue
        form['name'] = sid
        form['method'] = 'POST'
        form['action'] = f'{FORMS_HOST}/{prefix}merci.html'
        form['data-merci'] = f'/{prefix}merci.html'
        form['data-netlify'] = 'true'
        form['netlify-honeypot'] = 'bot-field'
        if form.find('input', attrs={'type': 'file'}):
            form['enctype'] = 'multipart/form-data'
        form.insert(0, body.new_tag('input', attrs={'type': 'hidden', 'name': 'form-name', 'value': sid}))
        form.insert(0, body.new_tag('input', attrs={'type': 'hidden', 'name': 'langue', 'value': lang.upper()}))
        hp = body.new_tag('p', attrs={'style': 'display:none'})
        hp.append(body.new_tag('input', attrs={'name': 'bot-field', 'tabindex': '-1', 'autocomplete': 'off'}))
        form.insert(0, hp)
    title = {'fr': 'Anglesio Moto · Garage moto ancienne et moderne à Paris 14e · Entretien, restauration, vente',
             'en': 'Anglesio Moto · Classic & modern motorcycle workshop in Paris · Servicing, restoration, sales',
             'it': 'Anglesio Moto · Officina moto d’epoca e moderne a Parigi · Manutenzione, restauro, vendita',
             'es': 'Anglesio Moto · Taller de motos clásicas y modernas en París · Mantenimiento, restauración, venta'}[lang]
    slides_js = json.dumps([{k: s[k] for k in ('titre', 'texte', 'cta', 'lien')} for s in vals['slides']], ensure_ascii=False)
    alt = '\n'.join(f'<link rel="alternate" hreflang="{l}" href="{DOMAIN}/{p}">' for l, _, p in LANGS)
    desc = {'fr': "Anglesio Moto, atelier de mécanique moto à Paris 14e : entretien, réfection moteur, suspensions, restauration et vente de motos anciennes et modernes.",
            'en': "Anglesio Moto, motorcycle workshop in Paris 14th: servicing, engine rebuilds, suspension, restoration and sales of classic and modern bikes.",
            'it': "Anglesio Moto, officina moto a Parigi 14°: manutenzione, revisione motori, sospensioni, restauro e vendita di moto d'epoca e moderne.",
            'es': "Anglesio Moto, taller de motos en París 14: mantenimiento, reconstrucción de motores, suspensiones, restauración y venta de motos clásicas y modernas."}[lang]
    ld_obj = {"@context": "https://schema.org", "@type": "MotorcycleRepair", "name": "Anglesio Moto",
              "url": DOMAIN + "/" + prefix, "telephone": "+33676726008",
              "image": DOMAIN + "/img/" + IMGEXT['31e258c156c989633af9f934051e66a7'],
              "logo": DOMAIN + "/img/" + IMGEXT['09da8030a7e3d8689a8b20a08185de0d'],
              "description": desc, "priceRange": "€€", "foundingDate": "2019",
              "address": {"@type": "PostalAddress", "streetAddress": "70 avenue Jean Moulin", "postalCode": "75014",
                          "addressLocality": "Paris", "addressCountry": "FR"},
              "geo": {"@type": "GeoCoordinates", "latitude": 48.8250461, "longitude": 2.3200245},
              "openingHoursSpecification": [{"@type": "OpeningHoursSpecification",
                  "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "09:00", "closes": "18:00"}],
              "aggregateRating": {"@type": "AggregateRating", "ratingValue": "5.0", "reviewCount": "79"},
              "hasMap": "https://www.google.com/maps/place/?q=place_id:ChIJmbdglrtz5kcR0LaBuG2qgCI",
              "sameAs": ["https://www.instagram.com/anglesio_moto/", "https://www.instagram.com/anglesio_studio/",
                         "https://anglesiomoto.bigcartel.com"],
              "areaServed": "Paris", "inLanguage": lang}
    ld = '<script type="application/ld+json">' + json.dumps(ld_obj, ensure_ascii=False) + '</script>'
    script = """<script>
(function(){var S=%s;var sec=document.getElementById('accueil');if(!sec)return;
var imgs=sec.querySelectorAll('img[data-slide]'),bars=sec.querySelectorAll('[data-go] span'),i=0,t;
var cap=function(k){return sec.querySelector('[data-cap="'+k+'"]')};
function show(k){i=(k+S.length)%%S.length;imgs.forEach(function(im,n){im.style.opacity=n===i?1:0;im.style.transform='scale('+(n===i?1.06:1)+')';});
bars.forEach(function(b,n){b.style.background=n===i?'#FFFFFF':'rgba(255,255,255,0.4)'});
var s=S[i];if(cap('titre'))cap('titre').textContent=s.titre;if(cap('texte'))cap('texte').textContent=s.texte;
var c=cap('cta');if(c){c.textContent=s.cta+' \\u2192';c.setAttribute('href',s.lien);}}
function go(k){clearInterval(t);show(k);t=setInterval(function(){show(i+1)},6000);}
sec.querySelectorAll('[data-go]').forEach(function(b){b.addEventListener('click',function(){go(+b.getAttribute('data-go'))})});
var p=sec.querySelector('[data-prev]'),n=sec.querySelector('[data-next]');
if(p)p.addEventListener('click',function(){go(i-1)});if(n)n.addEventListener('click',function(){go(i+1)});
t=setInterval(function(){show(i+1)},6000);})();
</script>""" % slides_js

    LB = {'fr': ('Fermer', 'Photo précédente', 'Photo suivante', 'Agrandir la photo'),
          'en': ('Close', 'Previous photo', 'Next photo', 'Enlarge photo'),
          'it': ('Chiudi', 'Foto precedente', 'Foto successiva', 'Ingrandisci la foto'),
          'es': ('Cerrar', 'Foto anterior', 'Foto siguiente', 'Ampliar la foto')}[lang]
    lightbox = """<style>
.lbz{cursor:zoom-in}
#lb{position:fixed;inset:0;z-index:9999;background:rgba(0,0,0,.97);display:none;align-items:center;justify-content:center;flex-direction:column;padding:56px 64px 24px;box-sizing:border-box}
#lb.on{display:flex}
#lb img{max-width:100%;max-height:calc(100vh - 120px);object-fit:contain;border-radius:3px;cursor:zoom-out}
#lb p{color:#fff;font:600 16px Signika,system-ui,sans-serif;margin:14px 0 0;text-align:center;min-height:20px}
#lb button{position:absolute;background:rgba(255,255,255,.12);color:#fff;border:0;border-radius:50%;width:52px;height:52px;font-size:28px;line-height:52px;cursor:pointer;padding:0}
#lb button:hover{background:rgba(255,255,255,.28)}
#lb .x{top:14px;right:14px}#lb .pv{left:12px;top:50%;margin-top:-26px}#lb .nx{right:12px;top:50%;margin-top:-26px}
@media (max-width:760px){#lb{padding:56px 8px 16px}#lb .pv,#lb .nx{top:auto;bottom:14px;margin:0}#lb img{max-height:calc(100vh - 160px)}}
</style>
<div id="lb" role="dialog" aria-modal="true"><button class="x" aria-label="__L0__">&times;</button><button class="pv" aria-label="__L1__">&#8249;</button><img alt=""><p></p><button class="nx" aria-label="__L2__">&#8250;</button></div>
<script>
(function(){var lb=document.getElementById('lb'),big=lb.querySelector('img'),cap=lb.querySelector('p'),list=[],i=0,last=null;
function ok(im){if(im.closest('header,footer,#accueil,#lb,a'))return false;var r=im.getBoundingClientRect();return im.naturalWidth>=200&&r.width>=100;}
function show(k){i=(k+list.length)%list.length;var im=list[i];big.src=im.currentSrc||im.src;big.alt=im.alt;cap.textContent=im.alt||'';
lb.querySelector('.pv').style.display=lb.querySelector('.nx').style.display=list.length>1?'':'none';}
function open(im){var sec=im.closest('section')||document.body;list=[].filter.call(sec.querySelectorAll('img.lbz'),function(x){return true});i=list.indexOf(im);last=im;show(i);lb.classList.add('on');document.body.style.overflow='hidden';lb.querySelector('.x').focus();}
function close(){lb.classList.remove('on');document.body.style.overflow='';if(last)last.focus();}
function prep(){[].forEach.call(document.querySelectorAll('img'),function(im){if(im.classList.contains('lbz')||!ok(im))return;im.classList.add('lbz');im.tabIndex=0;im.setAttribute('role','button');im.setAttribute('aria-label','__L3__'+(im.alt?' : '+im.alt:''));
im.addEventListener('click',function(){open(im)});im.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();open(im)}});});}
lb.addEventListener('click',function(e){if(e.target===lb||e.target===big)close();});
lb.querySelector('.x').onclick=close;lb.querySelector('.pv').onclick=function(e){e.stopPropagation();show(i-1)};lb.querySelector('.nx').onclick=function(e){e.stopPropagation();show(i+1)};
document.addEventListener('keydown',function(e){if(!lb.classList.contains('on'))return;if(e.key==='Escape')close();if(e.key==='ArrowLeft')show(i-1);if(e.key==='ArrowRight')show(i+1);});
var sx=null;lb.addEventListener('touchstart',function(e){sx=e.touches[0].clientX},{passive:true});lb.addEventListener('touchend',function(e){if(sx===null)return;var d=e.changedTouches[0].clientX-sx;if(Math.abs(d)>50)show(i+(d<0?1:-1));sx=null;});
if(document.readyState==='complete')prep();else window.addEventListener('load',prep);})();
</script>""" .replace('__L0__',LB[0]).replace('__L1__',LB[1]).replace('__L2__',LB[2]).replace('__L3__',LB[3])

    sendjs = """<script>
(function(){var SENDING=__S__;[].forEach.call(document.querySelectorAll('form[data-merci]'),function(f){
f.addEventListener('submit',function(e){if(!window.fetch||!window.FormData)return;e.preventDefault();
var b=f.querySelector('button[type=submit]');if(b){b.disabled=true;b.dataset.t=b.textContent;b.textContent=SENDING;}
fetch(f.action,{method:'POST',body:new FormData(f),mode:'no-cors'}).then(function(){location.href=f.getAttribute('data-merci');})
.catch(function(){HTMLFormElement.prototype.submit.call(f);});});});})();
</script>""".replace('__S__', json.dumps({'fr': 'Envoi…', 'en': 'Sending…', 'it': 'Invio…', 'es': 'Enviando…'}[lang], ensure_ascii=False))
    resp = """<style>
html{scroll-behavior:smooth}
.f{min-width:0}.f input,.f select,.f textarea{width:100%;min-width:0}
form>*{min-width:0}
@media (max-width: 760px){
 h1{font-size:40px !important}
 h2{font-size:30px !important}
 #accueil{height:640px !important}
 #accueil p[data-cap="titre"]{font-size:26px !important}
 section{padding-left:18px !important;padding-right:18px !important}
 header > div{padding-left:18px !important;padding-right:18px !important}
 nav{font-size:16px !important;gap:10px 18px !important}
 form{padding:20px !important;grid-template-columns:1fr !important;flex:1 1 100% !important;min-width:0 !important;box-sizing:border-box}
 [style*="flex: 1 1 480px"],[style*="flex: 1 1 420px"],[style*="flex: 1 1 360px"]{flex-basis:100% !important;min-width:0}
}
</style>"""
    doc = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{DOMAIN}/{prefix}">
{alt}
<link rel="alternate" hreflang="x-default" href="{DOMAIN}/">
{ld}
<link rel="icon" href="/img/{IMGEXT['09da8030a7e3d8689a8b20a08185de0d']}">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:image" content="{DOMAIN}/img/{IMGEXT['31e258c156c989633af9f934051e66a7']}">
{head_bits}
{resp}
</head>
<body>
{body.decode()}
{script}
{lightbox}
{sendjs}
</body>
</html>
"""
    d = os.path.join(OUT, prefix)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(doc)
    merci = f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anglesio Moto</title><meta name="robots" content="noindex">
<link href="https://fonts.googleapis.com/css2?family=Archivo:ital,wdth,wght@1,125,900&amp;family=Signika:wght@400;600&amp;display=swap" rel="stylesheet">
<style>body{{margin:0;background:#000;color:#fff;font-family:Signika,system-ui,sans-serif;min-height:100vh;display:flex;align-items:center;justify-content:center;text-align:center;padding:24px;box-sizing:border-box}}
h1{{font-family:Archivo,sans-serif;font-style:italic;font-weight:900;font-stretch:125%;font-size:40px;margin:0 0 16px}}a{{display:inline-block;margin-top:24px;background:#fff;color:#000;font-weight:600;padding:14px 24px;border-radius:4px;text-decoration:none}}</style></head>
<body><div><img src="/img/{IMGEXT['09da8030a7e3d8689a8b20a08185de0d']}" alt="" style="height:64px"><h1>ANGLESIO MOTO</h1><p>{MERCI[lang]}</p><a href="/{prefix}">{BACK[lang]}</a></div></body></html>"""
    open(os.path.join(d, 'merci.html'), 'w', encoding='utf-8').write(merci)
    return doc


for lang, f, p in LANGS:
    d = build(lang, f, p)
    left = re.findall(r'\{\{[^}]*\}\}|<sc-|/_blob/', d)
    print(lang, len(d), 'leftovers:', left[:5])

import datetime
today = datetime.date.today().isoformat()
links = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{DOMAIN}/{p}"/>' for l, _, p in LANGS)
urls = ''.join(f'<url><loc>{DOMAIN}/{p}</loc><lastmod>{today}</lastmod>{links}</url>' for _, _, p in LANGS)
open(os.path.join(OUT, 'sitemap.xml'), 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + urls + '</urlset>\n')
open(os.path.join(OUT, 'robots.txt'), 'w').write(f'User-agent: *\nAllow: /\nDisallow: /merci.html\nDisallow: /en/merci.html\nDisallow: /it/merci.html\nDisallow: /es/merci.html\nSitemap: {DOMAIN}/sitemap.xml\n')
print('sitemap ok')
