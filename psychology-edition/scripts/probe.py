import json, urllib.request, urllib.parse, time
UA={'User-Agent':'personal-site-research/1.0 (psychology iris globe; mailto:amber@example.com)'}
def get(url):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print('retry', e); time.sleep(3*(i+1))
    raise SystemExit('fail')
for sf in ['3205','3204','3203','2738','3207','2805','3206','2802','3202']:
    q=urllib.parse.urlencode({'filter':f'primary_topic.subfield.id:{sf},publication_year:1920-2026,has_doi:true,type:article|review','sort':'cited_by_count:desc','per-page':'40','select':'id,doi,title,publication_year,cited_by_count,primary_topic'})
    d=get('https://api.openalex.org/works?'+q)
    print('\n#### subfield', sf, 'count', d['meta']['count'])
    for w in d['results']:
        print(w['publication_year'], w['cited_by_count'], '|', (w['title'] or '')[:90], '|', w['primary_topic']['display_name'] if w['primary_topic'] else None)
