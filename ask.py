"""Ask the SKUAST-K demo node.  python ask.py "question"
Spray-stage questions are answered from the checked table by exact stage match, never by similarity.
Everything else is KOI search, with sources. Research use only: not advice for growers."""
import sys,re,json,pathlib,httpx
S=json.loads((pathlib.Path(__file__).parent/'docs/skuast-apple-2023.json').read_text())
MILLS={1:(40.5,None),2:(34.7,None),3:(29.6,None),4:(27.8,None),5:(21.2,None),6:(18,17),7:(15.4,17),8:(13.4,17),9:(12.2,17),10:(11,16),11:(9,15),12:(8.3,14),13:(8,14),14:(7,"12-13"),15:(7,"12-13"),16:(6.1,"9-10"),17:(6,"9-10"),18:(6,"9-10"),19:(6,"9-10"),20:(6,"9-10"),21:(6,"9-10"),22:(6,"9-10"),23:(6,"9-10"),24:(6.1,None),25:(8,None),26:(11.3,None)}
def mills(q):
    """Exact row lookup in the Revised Mills table, for a question naming a temperature."""
    if not re.search(r'wet|mills|infect|lesion',q,re.I): return None
    m=re.search(r'(-?\d+(?:\.\d+)?)\s*(?:deg|°|c\b|celsius)',q,re.I) or re.search(r'\bat (\d+)\b',q,re.I)
    if not m: return None
    t=round(float(m.group(1)))
    if t not in MILLS: return f"The Revised Mills table covers 1 to 26 degrees Celsius; it has no row for {t}."
    w,d=MILLS[t]
    s=f"Revised Mills table at {t} degrees Celsius: {w} hours of leaf wetness are needed for apple scab infection"
    s+=f"; lesions appear in {d} days." if d else "; the table gives no lesion-appearance time for this temperature."
    return s+"\nSource: MacHardy & Gadoury 1989 revision of Mills, via docs/evidence/scab-revised-mills-table.md. Count wet hours from when leaves first get wet until humidity falls below 90 per cent."
STAGE=[(r'delayed dorman',['I']),(r'green tip',['II']),(r'pink bud',['III']),(r'petal fall',['IV']),(r'fruit ?let|pea size',['V']),
 (r'development[- ](iv|4)\b',['IX(a)','IX(b)']),(r'development[- ](iii|3)\b',['VIII']),(r'development[- ](ii|2)\b',['VII']),(r'development[- ](i|1)\b',['VI']),
 (r'marssonina|sooty|flyspeck',['IX(b)']),(r'pre-?harvest|before harvest|long.term storage',['X']),(r'post-?harvest|after harvest',['XII'])]
def stages(q):
    q=q.lower(); hit=[x for p,v in STAGE if re.search(p,q) for x in v]
    # "how many days after spray V should spray VI ..." -> the last-named spray is the one being timed
    n=re.findall(r'spray (viii|vii|vi|iv|v|xii|x|iii|ii|i)\b',q)
    if n and not hit: hit=[n[-1].upper()]
    return hit
def koi(q,k=5,include='memories,facts'):
    r=httpx.get('http://127.0.0.1:8351/knowledge/unified-search',params=dict(query=q,include=include,limit=25),timeout=60); r.raise_for_status()
    out=[]
    for x in r.json()['results']:
        slug=(x.get('metadata') or {}).get('slug','')
        if 'raw' in slug or slug.startswith('spray-') and slug!='spray-rules': continue
        out.append(x)
    return out[:k]
if __name__=='__main__':
    q=' '.join(sys.argv[1:]); st=stages(q)
    mi=mills(q)
    if mi and not st: print(mi); sys.exit()
    if st:
        for s in S:
            if s['spray'] in st: print(json.dumps(s,indent=1,ensure_ascii=False))
        print('Source: SKUAST-K apple guide 2023, by exact stage. Also read docs/sprays/spray-rules.md. Not pathologist-reviewed.')
    else:
        for x in koi(q): print(f"- [{x['source']}] {x['text'][:260].strip()}\n    {x.get('source_url')}")
