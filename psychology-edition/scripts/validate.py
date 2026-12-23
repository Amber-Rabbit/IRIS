import json, math, os, collections, re
path='/workspace/personal-site-assets/psychology-iris-globe.json'
d=json.load(open(path, encoding='utf-8'))
ps=d['papers']
errs=[]
def bad(v): return v is None or (isinstance(v,float) and (math.isnan(v) or math.isinf(v)))
for k,v in d.items():
    if bad(v): errs.append(('top',k))
ids=set(); dois=set(); titles=set()
for p in ps:
    for k in ('id','t','a','y','c','s','d','lat','lng'):
        if k not in p or bad(p[k]): errs.append((p.get('id'),k))
    if not str(p['t']).strip() or not str(p['a']).strip(): errs.append((p['id'],'empty'))
    if not (isinstance(p['y'],int) and 1920<=p['y']<=2026): errs.append((p['id'],'year',p['y']))
    if not (isinstance(p['c'],int) and p['c']>=0): errs.append((p['id'],'cit'))
    if not (-82<=p['lat']<=82 and -180<=p['lng']<=180): errs.append((p['id'],'coord',p['lat'],p['lng']))
    if not (p['d'].startswith('https://doi.org/') or p['d'].startswith('https://openalex.org/')): errs.append((p['id'],'doi',p['d']))
    if p['s'] not in d['subfields']: errs.append((p['id'],'s'))
    nt=re.sub(r'[^a-z0-9]','',p['t'].lower())
    if p['id'] in ids or p['d'] in dois or nt in titles: errs.append((p['id'],'dup'))
    ids.add(p['id']); dois.add(p['d']); titles.add(nt)
print('size bytes', os.path.getsize(path))
print('totalPapers', d['totalPapers'], len(ps))
print('year range', min(p['y'] for p in ps), max(p['y'] for p in ps))
print('citation range', min(p['c'] for p in ps), max(p['c'] for p in ps))
print('lat range', min(p['lat'] for p in ps), max(p['lat'] for p in ps), 'lng range', min(p['lng'] for p in ps), max(p['lng'] for p in ps))
print('subfields', dict(collections.Counter(p['s'] for p in ps)))
print('doi urls', sum(p['d'].startswith('https://doi.org/') for p in ps), 'openalex fallback', sum(p['d'].startswith('https://openalex.org/') for p in ps))
print('errors', len(errs), errs[:10])
print('meta keys', [k for k in d if k!='papers'])
print({k:d[k] for k in ('source','algorithmRef','forkUrl','generatedAt','yearRange')})
import random
random.seed(7)
for s in d['subfields']:
    p=max([q for q in ps if q['s']==s], key=lambda q:q['c'])
    print(json.dumps(p, ensure_ascii=False))
