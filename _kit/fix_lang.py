import re,os
os.chdir('/home/claude/site4/project')
ON='background: #FFFFFF; color: #000000; padding: 6px 10px; border-radius: 3px; text-decoration: none'
OFF='border: 1px solid #444444; color: #FFFFFF; padding: 5px 9px; border-radius: 3px; text-decoration: none'
gt={'Main-en.dc.html':'Suzuki GT750 sold by the workshop','Main-it.dc.html':'Suzuki GT750 venduta dall\\u2019officina','Main-es.dc.html':'Suzuki GT750 vendida por el taller'}
for f,cur in [('Main.dc.html','fr'),('Main-en.dc.html','en'),('Main-it.dc.html','it'),('Main-es.dc.html','es')]:
    s=open(f).read()
    def rep(m):
        href,lg,code=m.groups()
        return f'<a href="{href}" aria-current="true" lang="{lg}" style="{ON}">{code}</a>' if lg==cur else f'<a href="{href}" lang="{lg}" style="{OFF}">{code}</a>'
    s=re.sub(r'<a href="(Main[^"]*\.dc\.html)"(?: aria-current="true")? lang="(fr|en|it|es)" style="[^"]*">(FR|EN|IT|ES)</a>',rep,s)
    if f in gt: s=s.replace("Suzuki GT750 vendue par l\\u2019atelier",gt[f])
    open(f,'w').write(s); print(f, re.findall(r'aria-current="true" lang="(\w+)"',s))
