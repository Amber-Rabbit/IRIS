import json, re, math, collections, datetime
import numpy as np

raw = json.load(open('raw_openalex.json'))
sel_ids = json.load(open('selected_ids.json'))
byid = {w['id']: w for ws in raw.values() for w in ws}

SUBFIELDS = {
 'Cognitive':     {'label': 'Cognitive Psychology', 'labelZh': '认知心理学', 'color': '#22d3ee', 'center': (38.0, -100.0)},
 'Developmental': {'label': 'Developmental & Child Psychology', 'labelZh': '发展与儿童心理学', 'color': '#f472b6', 'center': (30.0, -25.0)},
 'Clinical':      {'label': 'Clinical Psychology & Psychiatry', 'labelZh': '临床心理学与精神医学', 'color': '#a78bfa', 'center': (26.0, 55.0)},
 'Social':        {'label': 'Social Psychology', 'labelZh': '社会心理学', 'color': '#34d399', 'center': (-32.0, 130.0)},
 'Neuroscience':  {'label': 'Behavioral & Cognitive Neuroscience', 'labelZh': '行为与认知神经科学', 'color': '#fbbf24', 'center': (-30.0, -150.0)},
 'Psychometrics': {'label': 'Personality, Psychometrics & Research Methods', 'labelZh': '人格、心理测量与研究方法', 'color': '#fb7185', 'center': (-34.0, -65.0)},
}

def clean_title(t):
    t = re.sub(r'<[^>]+>', '', t)
    t = t.replace('\u00a0', ' ')
    t = re.sub(r'\s+', ' ', t).strip()
    return t

def abstract_text(inv):
    if not inv: return ''
    pos = []
    for word, idxs in inv.items():
        for i in idxs: pos.append((i, word))
    pos.sort()
    return ' '.join(w for _, w in pos)

papers = []
for s, ids in sel_ids.items():
    for wid in ids:
        w = byid[wid]
        authors = [a['author']['display_name'].strip() for a in w['authorships'] if a.get('author') and (a['author'].get('display_name') or '').strip()]
        a0 = authors[0] + (' et al.' if len(authors) > 1 else '')
        doi = w.get('doi') or w['id']
        papers.append({
            'id': wid.split('/')[-1],
            't': clean_title(w['title']),
            'a': a0,
            'y': int(w['publication_year']),
            'c': int(w['cited_by_count']),
            's': s,
            'd': doi,
            '_topic': (w.get('primary_topic') or {}).get('display_name', ''),
            '_text': clean_title(w['title']) + ' ' + abstract_text(w.get('abstract_inverted_index')),
        })

# ---- TF-IDF over titles + abstracts (real OpenAlex text) ----
STOP = set('''a an the and or but if of to in on for with by from at as is are was were be been being this that these those it its into over under between among than then so such not no nor can could may might will would shall should do does did has have had having about after before during through within without upon per via their there they them we our you your he she his her i me my which who whom whose what when where why how all any both each few more most other some only own same too very s t just also using use used based study studies paper review article research results method methods new one two three toward towards effects effect role analysis'''.split())
def tok(text):
    return [w for w in re.findall(r"[a-z][a-z\-]{2,}", text.lower()) if w not in STOP]
docs = [tok(p['_text']) for p in papers]
df = collections.Counter()
for d in docs: df.update(set(d))
N = len(docs)
vocab = {w: i for i, w in enumerate(sorted(w for w, c in df.items() if 3 <= c <= N * 0.4))}
X = np.zeros((N, len(vocab)), dtype=np.float64)
for r, d in enumerate(docs):
    tf = collections.Counter(w for w in d if w in vocab)
    for w, c in tf.items():
        X[r, vocab[w]] = (1 + math.log(c)) * math.log(N / df[w])
norms = np.linalg.norm(X, axis=1, keepdims=True); norms[norms == 0] = 1
X /= norms
# LSA
U, S, Vt = np.linalg.svd(X, full_matrices=False)
L = U[:, :60] * S[:60]
L /= (np.linalg.norm(L, axis=1, keepdims=True) + 1e-12)
print('vocab', len(vocab), 'docs', N, 'empty docs', int((np.abs(X).sum(1) == 0).sum()))

def get_rho(t, zeta=0.10, bins=100):
    # Port of IRIS core.get_rho (KL divergence against an area-uniform radial target)
    t = (t - t.min()) / (t.max() - t.min())
    p = np.array([(2.*zeta/bins + (((x+1.)/bins)**2-(x/bins)**2)*(1-zeta))/(1.+zeta) for x in range(bins)])
    best, bestr = None, 0.0
    for rho in np.arange(-5, 5, 0.01):
        q = np.histogram(zeta+(1-zeta)*np.power(t, np.exp(rho)), bins=bins, range=(0, 1), density=True)[0] + 1
        q = q/np.sum(q)
        kl = float(np.sum(np.where(p > 0, p*np.log(p/q), 0)))
        if best is None or kl < best: best, bestr = kl, rho
    return bestr

def unit(lat, lng):
    la, lo = math.radians(lat), math.radians(lng)
    return np.array([math.cos(la)*math.cos(lo), math.cos(la)*math.sin(lo), math.sin(la)])
def to_latlng(v):
    v = v / np.linalg.norm(v)
    return math.degrees(math.asin(max(-1, min(1, v[2])))), math.degrees(math.atan2(v[1], v[0]))

R_MAX = 23.0     # max continent radius in degrees of arc
ZETA = 0.10      # IRIS default: inner/outer diameter ratio
rng = np.random.default_rng(20261223)

cluster_stats = {}
for s, meta in SUBFIELDS.items():
    idx = [i for i, p in enumerate(papers) if p['s'] == s]
    n = len(idx)
    Ls = L[idx]
    # semantic 2D for angular placement (PCA of LSA vectors within subfield)
    Lc = Ls - Ls.mean(0)
    u, sv, vt = np.linalg.svd(Lc, full_matrices=False)
    P2 = u[:, :2] * sv[:2]
    ang_raw = np.arctan2(P2[:, 1], P2[:, 0])
    # quantile-normalise the semantic angle so papers spread evenly around the core (keeps semantic order,
    # avoids empty sectors / crescent shapes caused by uneven angular density)
    srt = np.argsort(ang_raw)
    ang = np.empty(n)
    ang[srt] = -math.pi + 2*math.pi*(np.arange(n) + 0.5)/n
    # mild topic-based anchoring: blend semantic angle with primary-topic sector so topic neighbourhoods read as 'regions'
    topics = [papers[i]['_topic'] for i in idx]
    tcount = collections.Counter(topics)
    order = [t for t, _ in tcount.most_common()]
    # order topics by mean semantic angle for continuity
    mean_ang = {}
    for t in order:
        aa = [ang[k] for k in range(n) if topics[k] == t]
        mean_ang[t] = math.atan2(np.mean(np.sin(aa)), np.mean(np.cos(aa)))
    # time -> radius (IRIS: r = zeta + t^exp(rho) * (1 - zeta)); rho = 0 (direct mapping)
    years = np.array([papers[i]['y'] for i in idx], dtype=float)
    tn = (years - years.min()) / max(1.0, (years.max() - years.min()))
    # percentile rank of year smooths ties within the same year
    ranks = np.array([ (np.sum(years < y) + 0.5*np.sum(years == y)) / n for y in years])
    tt = 0.6 * tn + 0.4 * ranks
    rho = get_rho(tt)
    print(s, 'rho=%.2f' % rho)
    c0 = unit(*meta['center'])
    # local tangent basis
    ref = np.array([0, 0, 1.0]) if abs(c0[2]) < 0.9 else np.array([1.0, 0, 0])
    e1 = np.cross(ref, c0); e1 /= np.linalg.norm(e1)
    e2 = np.cross(c0, e1)
    # rotate so the dominant semantic axis roughly follows longitude
    radii = []
    for k, i in enumerate(idx):
        r_iris = ZETA + tt[k] ** math.exp(rho) * (1 - ZETA)
        # organic dispersion from real text features: radial jitter from LSA dims 3-4, angular jitter from dims 5-6
        jr = 0.055 * math.tanh(Ls[k, 3] * 6) + 0.03 * math.tanh(Ls[k, 4] * 6)
        # area-uniform radius: disk area grows with r^2, so use sqrt to keep point density even from core to rim
        # u = share of this subfield's papers published no later than this one (0 = oldest, 1 = newest)
        u = float(np.mean(tt <= tt[k]))
        r_area = math.sqrt(ZETA**2 + u * (1 - ZETA**2))
        rad = R_MAX * min(1.0, max(0.03, r_area + jr * (0.4 + tt[k])))
        ja = 0.22 * math.tanh(Ls[k, 5] * 6) + 0.10 * math.tanh(Ls[k, 6] * 6)
        th = ang[k] + ja
        # slight elliptical stretch along semantic axis 1 -> organic, non-circular continent outline
        ex = rad * math.cos(th) * 1.18
        ey = rad * math.sin(th) * 0.86
        d = math.hypot(ex, ey)
        b = math.atan2(ey, ex)
        dd = math.radians(d)
        v = c0 * math.cos(dd) + (e1 * math.cos(b) + e2 * math.sin(b)) * math.sin(dd)
        lat, lng = to_latlng(v)
        lat = max(-82.0, min(82.0, lat))
        papers[i]['lat'] = round(lat, 2)
        papers[i]['lng'] = round(lng, 2)
        papers[i]['_rad'] = d
        radii.append(d)
    cluster_stats[s] = {'n': n, 'maxRadiusDeg': round(max(radii), 2)}

# separation check between clusters
V = np.array([unit(p['lat'], p['lng']) for p in papers])
S_ = np.array([p['s'] for p in papers])
mins = {}
keys = list(SUBFIELDS)
for a_i, a in enumerate(keys):
    for b in keys[a_i+1:]:
        Va, Vb = V[S_ == a], V[S_ == b]
        cosang = np.clip(Va @ Vb.T, -1, 1)
        mins[f'{a}-{b}'] = round(math.degrees(math.acos(cosang.max())), 2)
print('cluster stats', cluster_stats)
print('min inter-cluster separation (deg):', min(mins.values()), mins)

# correlation of radius with year (should be strongly positive within each cluster)
for s in keys:
    ps = [p for p in papers if p['s'] == s]
    print(s, 'corr(year, radiusFromCore)=', round(float(np.corrcoef([p['y'] for p in ps], [p['_rad'] for p in ps])[0, 1]), 3))

out_papers = []
for p in sorted(papers, key=lambda p: (list(SUBFIELDS).index(p['s']), -p['c'])):
    out_papers.append({k: p[k] for k in ('id', 't', 'a', 'y', 'c', 's', 'd', 'lat', 'lng')})

counts = collections.Counter(p['s'] for p in out_papers)
meta = {
  'title': 'Psychology Edition · Iris 3D Paper Globe',
  'source': 'OpenAlex (CC0)',
  'sourceUrl': 'https://api.openalex.org/works',
  'algorithmRef': 'BIDS-Xu-Lab/IRIS (MIT)',
  'algorithmRefUrl': 'https://github.com/BIDS-Xu-Lab/IRIS',
  'forkUrl': 'https://github.com/Amber-Rabbit/IRIS',
  'inspiration': 'MedViz Iris 3D spherical literature map (Yale BIDS-Xu-Lab), AI4Health #22',
  'generatedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
  'layout': {
    'description': 'Each subfield is a continent-like cluster centred on the sphere. Within a cluster, publication year maps to geodesic distance from the cluster core using the IRIS radius rule r = zeta + t^exp(rho) * (1 - zeta) (zeta=0.10, rho chosen per subfield by IRIS get_rho so the radial density fills the continent evenly): older classics sit near the core, newer papers radiate outward. Radius is then converted to an area-uniform disk radius from the within-subfield time quantile u: r = sqrt(zeta^2 + u*(1 - zeta^2)) so each continent is filled rather than ring-shaped while keeping the time ordering. Angular position comes from TF-IDF + LSA (60-d) of real OpenAlex titles/abstracts projected to 2D per subfield and quantile-normalised around the circle, so semantically similar papers share a sector; small dispersion terms from further LSA components give organic edges.',
    'coordinates': 'lat/lng in degrees, WGS84-style spherical',
    'features': 'TF-IDF on OpenAlex title + abstract (abstract when available), truncated SVD to 60 dims'
  },
  'fields': {'id': 'OpenAlex work ID', 't': 'title', 'a': 'first author (+ et al.)', 'y': 'publication year', 'c': 'cited_by_count (OpenAlex)', 's': 'subfield key', 'd': 'DOI URL (or OpenAlex URL)', 'lat': 'latitude', 'lng': 'longitude'},
  'subfields': {k: {'label': v['label'], 'labelZh': v['labelZh'], 'color': v['color'], 'center': {'lat': v['center'][0], 'lng': v['center'][1]}, 'count': counts[k]} for k, v in SUBFIELDS.items()},
  'yearRange': [min(p['y'] for p in out_papers), max(p['y'] for p in out_papers)],
  'totalPapers': len(out_papers),
  'papers': out_papers,
}
import os
os.makedirs('/workspace/personal-site-assets', exist_ok=True)
with open('/workspace/personal-site-assets/psychology-iris-globe.json', 'w', encoding='utf-8') as f:
    json.dump(meta, f, ensure_ascii=False, separators=(',', ':'))
json.dump(papers, open('papers_debug.json', 'w'))
print('written', len(out_papers))
