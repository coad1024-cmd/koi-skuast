"""Retrieval test. Expected source is fixed per question before running. hit@k = right document in the top k."""
import httpx,json
Q=[("Which fungicides are recommended at petal fall and at what dose?","spray-iv"),("What can I spray at green tip stage?","spray-ii-"),("Pink bud stage fungicide options","spray-iii"),
("Dodine dose at pea size fruitlet stage","spray-v-"),("How many days after spray V should spray VI be given?","spray-vi-"),("Mite threshold for spraying at petal fall","spray-iv"),
("Which spray targets Marssonina leaf blotch and sooty blotch?","spray-ix-b"),("Fungicide for Alternaria leaf blotch and scab late in the season","spray-ix-a"),("Horticulture mineral oil timing","spray-i-"),
("Fungicide before harvest for long term storage","spray-x-"),("Post-harvest insecticide where leaf miner is a problem","spray-xii"),("Can I spray during full bloom?","spray-rules"),
("What if it rains within 12 hours of spraying?","spray-rules"),("What premium did insurers quote for traditional apple?","insurance-"),("Why were the apple insurance bids rejected?","insurance-"),
("Who leads the MeitY Agri-Excellence programme at SKUAST-K?","meity"),("Which sensor networks are being deployed in orchards?","caiml"),("Have Kashmiri farmers earned money from carbon credits?","carbon"),
("How much is IFAD contributing to JKCIP?","jkcip"),("How far could pesticide use be cut per hectare?","pesticide")]
OUT=["What is the recommended dose of glyphosate for wheat?","How do I treat foot and mouth disease in sheep?","What is the capital of Mongolia?","Best saffron corm planting depth","Rice blast fungicide schedule"]
def s(q,raw):
    r=httpx.get('http://127.0.0.1:8351/knowledge/unified-search',params=dict(query=q,include='memories',limit=20),timeout=60).json()['results']
    r=[x for x in r if x.get('source')=='memory']
    return [(x['metadata']['slug'],round(x['metadata'].get('vector_score') or 0,3)) for x in r if raw or 'raw' not in x['metadata']['slug']]
h1=h3=0;rawtop=0;lo=[]
for q,e in Q:
    a=s(q,False); ok=[x[0].startswith(e) for x in a]; h1+=ok[0]; h3+=any(ok[:3]); b=s(q,True); rawtop+='raw' in b[0][0]; lo.append(max(v for _,v in a))
    print('OK ' if ok[0] else 'top3' if any(ok[:3]) else 'MISS',q,'->',a[0], '' if ok[0] else 'want '+e)
print(f'hit@1 {h1}/{len(Q)}  hit@3 {h3}/{len(Q)}  raw PDF ranked first: {rawtop}/{len(Q)}')
print('best score, answerable: min',min(lo),'max',max(lo))
for q in OUT: a=s(q,False); print('OUT',q,'->',max(a,key=lambda x:x[1]))
