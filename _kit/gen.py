import re,sys
sys.path.insert(0,'/home/claude'); from tr import T
src=open('Main.dc.html').read()
files={'fr':'Main.dc.html','en':'Main-en.dc.html','it':'Main-it.dc.html','es':'Main-es.dc.html'}
titles={'fr':'Anglesio Moto — Accueil','en':'Anglesio Moto — Home','it':'Anglesio Moto — Home','es':'Anglesio Moto — Inicio'}
def switcher(s,cur):
    lines=s.split('\n')
    for i,l in enumerate(lines):
        m=re.match(r'<a href="#accueil"(?: aria-current="true")? lang="(fr|en|it|es)" style="[^"]*">(FR|EN|IT|ES)</a>$',l)
        if m:
            lg=m.group(1); code=m.group(2)
            if lg==cur: lines[i]='<a href="%s" aria-current="true" lang="%s" style="background: #FFFFFF; color: #000000; padding: 6px 10px; border-radius: 3px; text-decoration: none">%s</a>'%(files[lg],lg,code)
            else: lines[i]='<a href="%s" lang="%s" style="border: 1px solid #444444; color: #FFFFFF; padding: 5px 9px; border-radius: 3px; text-decoration: none">%s</a>'%(files[lg],lg,code)
    return '\n'.join(lines)
out={}
out['fr']=switcher(src,'fr')
keys=sorted(T,key=len,reverse=True)
idx={'en':0,'it':1,'es':2}
for lg in ['en','it','es']:
    s=out['fr']
    head,sep,script=s.partition('data-dc-script')
    miss=[]
    for k in keys:
        v=T[k][idx[lg]]
        # markup text and attrs
        a=head.count('>'+k+'<')+head.count('="'+k+'"')
        head=head.replace('>'+k+'<','>'+v+'<').replace('="'+k+'"','="'+v.replace('"','&quot;')+'"')
        vj=v.replace("\\u2019","\u2019").replace("\\'","\u2019").replace("'","\u2019")
        b=script.count("'"+k+"'")
        script=script.replace("'"+k+"'","'"+vj+"'")
        if a+b==0:
            if head.count(k)>=1 and len(k)>20 or k.startswith(': '): head=head.replace(k,v)
            else: miss.append(k)
    s=head+sep+script
    s=s.replace('<html lang="fr">','<html lang="%s">'%lg).replace('<title>'+titles['fr']+'</title>','<title>'+titles[lg]+'</title>')
    out[lg]=s
    print(lg,'missing:',miss[:20],len(miss))
for lg,f in files.items(): open(f,'w').write(out[lg])
