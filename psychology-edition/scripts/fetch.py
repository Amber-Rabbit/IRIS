import json, urllib.request, urllib.parse, time
UA={'User-Agent':'personal-site-research/1.0 (psychology iris globe; mailto:amber@example.com)'}
def get(url):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
                return json.load(r)
        except Exception as e:
            print('retry', e); time.sleep(4*(i+1))
    raise SystemExit('fail '+url)
SUB = {
 'Cognitive': 'T12694|T13471|T11904|T12032|T11516|T11577|T10403',
 'Developmental': 'T10182|T10730|T10656|T12241|T11998|T12993|T11345|T14104|T13143|T13521',
 'Clinical': 'T10376|T10263|T10242|T10426|T10214|T11123|T11388|T13944|T10565|T11132|T11761|T10708|T10023|T10854|T10537|T10272|T11093|T13272|T13118',
 'Social': 'T10677|T10485|T10475|T11454|T12313|T13821|T11431|T12551|T10970|T11433|T11400',
 'Neuroscience': 'T10448|T10918|T10042|T10241|T11094|T10427|T10465|T13219|T12621|T10788|T11883|T12520',
 'Psychometrics': 'T10853|T12848|T11040|T13447|T14434',
}
SEL='id,doi,title,display_name,publication_year,cited_by_count,authorships,primary_topic,topics,type,language,abstract_inverted_index'
raw={}
for s,topics in SUB.items():
    out=[]
    for page in (1,2,3):
        q=urllib.parse.urlencode({'filter':f'primary_topic.id:{topics},publication_year:1920-2026,has_doi:true,type:article|review','sort':'cited_by_count:desc','per-page':'200','page':str(page),'select':SEL})
        d=get('https://api.openalex.org/works?'+q)
        out+=d['results']
        if len(d['results'])<200: break
    raw[s]=out
    print(s, len(out), 'pool', d['meta']['count'])
json.dump(raw, open('raw_openalex.json','w'))
