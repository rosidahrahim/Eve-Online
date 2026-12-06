import sys,json,re,base64,os
from pathlib import Path
BUILD=Path(os.environ['PT_BUILD'])
(BUILD/'json').mkdir(parents=True,exist_ok=True);(BUILD/'img').mkdir(parents=True,exist_ok=True)
from bs4 import BeautifulSoup, NavigableString, Tag, Comment
slug=sys.argv[1]
s=BeautifulSoup(open(BUILD/'rendered'/f'{slug}.html',encoding='utf-8'),'html.parser')
for x in s.select('th button, td button'): x.unwrap()
for x in s.select('.pic,.car'): x.decompose()
for t in s(['script','style','svg','button','input','select','noscript']): t.decompose()
for a in s.select('a.back,[data-nodoc]'): a.decompose()
for a in s.find_all('a'):
    if a.get('href')=='../' : a.decompose()
for c in s.find_all(string=lambda x:isinstance(x,Comment)): c.extract()
title=(s.title.get_text() if s.title else slug).strip()
BL={'dl','div','p','h1','h2','h3','h4','h5','h6','ul','ol','table','img','section','li','tr','footer','header','main','details','summary','article'}
def inline_only(el): return not any(isinstance(d,Tag) and d.name in BL for d in el.descendants)
def runs(el,b=False,i=False,c=False,out=None):
    out=[] if out is None else out
    prev=None
    for ch in el.children:
        if isinstance(ch,Tag) and isinstance(prev,Tag) and ch.name not in('br',) and prev.name not in('br',) and out and not out[-1]['t'].endswith(' '):
            out.append({'t':' ','b':False,'i':False,'c':False})
        prev=ch
        if isinstance(ch,NavigableString):
            t=re.sub(r'\s+',' ',str(ch))
            if t: out.append({'t':t,'b':b,'i':i,'c':c})
        elif isinstance(ch,Tag):
            if ch.name=='br': out.append({'t':' ','b':b,'i':i,'c':c})
            elif ch.name=='img': pass
            else: runs(ch,b or ch.name in('strong','b'),i or ch.name in('em','i'),c or ch.name=='code',out)
    return out
def clean(rs):
    if not rs: return rs
    for k,r in enumerate(rs):
        r['t']=re.sub(r' {2,}',' ',r['t'])
        if k and rs[k-1]['t'].endswith(' '): r['t']=r['t'].lstrip(' ')
    rs[0]['t']=rs[0]['t'].lstrip(); rs[-1]['t']=rs[-1]['t'].rstrip()
    return [r for r in rs if r['t']]
blocks=[]; nimg=0
if slug=='wormholes':
    ul=s.find('ul',id='list'); rows=[]
    hdr=['Code','Route','Total mass','Per jump','Lifetime','Biggest ship','Regeneration','Jumps at full mass']
    for li in ul.find_all('li',recursive=False):
        g=lambda c:(li.select_one(c).get_text(' ',strip=True) if li.select_one(c) else '')
        r=li.select_one('.route')
        for x in r.select('.sr'): x.decompose()
        tags=[x.get_text(' ',strip=True) for x in r.select('.tag')]
        for x in r.select('.tag'): x.decompose()
        for x in r.select('.arrow'): x.replace_with(' → ')
        route=re.sub(r'\s+',' ',r.get_text(' ',strip=True)).replace(' → ',' → ')
        route=re.sub(r'\s*→\s*',' → ',route)
        if tags: route+=' ('+', '.join(tags)+')'
        vals=[c.select_one('.val,.pill,.code') for c in li.select('summary .cell')]
        cells=[c.get_text(' ',strip=True) for c in [li.select_one('summary .cell .code')]+[v for v in li.select('summary .cell .val')]+[li.select_one('summary .pill')]]
        kv={dt.get_text(strip=True):dd.get_text(' ',strip=True) for dt,dd in zip(li.select('dl.kv dt'),li.select('dl.kv dd'))}
        note=li.select_one('.body .note')
        rows.append([cells[0],route,cells[1],cells[2],cells[3],cells[4],kv.get('Regeneration',''),kv.get('Max jumps at full mass','')])
    t=s.new_tag('table'); 
    tr=s.new_tag('tr')
    for h in hdr:
        th=s.new_tag('th'); th.string=h; tr.append(th)
    t.append(tr)
    for r in rows:
        tr=s.new_tag('tr')
        for c in r:
            td=s.new_tag('td'); td.string=c; tr.append(td)
        t.append(tr)
    ul.replace_with(t)

def img(tag):
    global nimg
    src=tag.get('src','')
    if src.startswith('data:image'):
        nimg+=1; ext=src.split('/')[1].split(';')[0]
        p=str(BUILD/'img'/f'{slug}_{nimg}.{ext}')
        open(p,'wb').write(base64.b64decode(src.split(',',1)[1]))
        blocks.append({'k':'img','path':p,'ext':ext})
def lst(el,level=0):
    items=[]
    for li in el.find_all('li',recursive=False):
        # text of li excluding nested lists
        tmp=BeautifulSoup(str(li),'html.parser').li
        for n in tmp.find_all(['ul','ol']): n.decompose()
        nspan=tmp.find('span',class_='n')
        if nspan is not None and nspan.parent is tmp:
            num=nspan.get_text(strip=True); nspan.decompose()
            rs=clean(runs(tmp))
            items.append({'r':[{'t':num+'\t','b':True,'i':False,'c':False}]+rs,'lvl':level,'ord':False,'cl':True})
            continue
        rs=clean(runs(tmp))
        items.append({'r':rs,'lvl':level,'ord':el.name=='ol'})
        for n in li.find_all(['ul','ol'],recursive=False): items+=lst(n,level+1)
    return items
def walk(el):
    buf=[]
    def flush():
        nonlocal buf
        rs=clean(buf)
        if rs: blocks.append({'k':'p','r':rs})
        buf=[]
    for ch in el.children:
        if isinstance(ch,NavigableString):
            t=re.sub(r'\s+',' ',str(ch)); 
            if t.strip(): buf.append({'t':t,'b':False,'i':False,'c':False})
        elif isinstance(ch,Tag):
            n=ch.name
            if n in('h1','h2','h3','h4','h5','h6'):
                flush(); rs=clean(runs(ch))
                if rs: blocks.append({'k':'h','lvl':int(n[1]),'r':rs})
            elif n=='p':
                flush(); rs=clean(runs(ch))
                if rs: blocks.append({'k':'p','r':rs})
                for im in ch.find_all('img'): img(im)
            elif n in('ul','ol') and any(x.find(['div','table','h3','details']) for x in ch.find_all('li',recursive=False)):
                flush()
                for li in ch.find_all('li',recursive=False): walk(li)
            elif n in('ul','ol'):
                flush(); 
                for it in lst(ch): blocks.append({'k':'p','cl':True,'r':it['r']} if it.get('cl') else {'k':'li',**it})
            elif n=='table':
                flush(); rows=[]
                for tr in ch.find_all('tr'):
                    cells=[clean(runs(td)) for td in tr.find_all(['th','td'])]
                    hd=bool(tr.find('th')) and not tr.find('td')
                    rows.append({'h':hd,'c':cells})
                blocks.append({'k':'t','rows':rows})
            elif n=='dl':
                flush(); rows=[]; cur=None
                for c in ch.find_all(['dt','dd'],recursive=False):
                    if c.name=='dt': cur=clean(runs(c))
                    else: rows.append({'h':False,'c':[cur or [],clean(runs(c))]}); cur=None
                if rows: blocks.append({'k':'t','rows':rows})
            elif n=='img': flush(); img(ch)
            elif n in('div','section','main','footer','header','article','details','summary','label','form'):
                if inline_only(ch) and not ch.find('img'):
                    flush(); rs=clean(runs(ch))
                    if rs: blocks.append({'k':'p','r':rs})
                else:
                    flush(); walk(ch)
            else:
                buf+=runs(BeautifulSoup(str(ch),'html.parser'))
    flush()
walk(s.body)
json.dump({'slug':slug,'title':title,'blocks':blocks},open(BUILD/'json'/f'{slug}.json','w'))
print(slug,len(blocks),'blocks',nimg,'imgs')
