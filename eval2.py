"""Does KOI retrieve the right evidence? Expected source fixed before running."""
import httpx
Q=[("What is the alpha parameter of the PAT ascospore model?","pat"),("When does apple scab ascospore risk begin in Kashmir?","pat"),
("How many degree days until the maximum scab risk phase?","pat"),("Was the scab model validated against disease symptoms?","pat"),
("What rainfall is needed to trigger ascospore discharge?","pat"),("Which spore trap was used at Shalimar?","pat"),
("How many hours of leaf wetness cause infection at 10 degrees?","mills"),("How is the wet period average temperature calculated?","mills"),
("How many days until scab lesions appear at 16 degrees?","mills"),
("How much did fungicides reduce leaf scab in the SKUAST trial?","fungicide-trial"),("How many sprays do Kashmir farmers routinely apply?","fungicide-trial"),
("What do growers spend on pesticides per hectare?","costs-kashmir"),("What does a Cabriotop spray cost at fruit development IV?","costs-kashmir"),
("What is the labour cost of spraying per hectare?","costs-kashmir"),("Does the number of sprays raise gross returns?","costs-kashmir"),
("What yield do spray schedule adopters get?","costs-kashmir"),
("How much could growers save by following only essential sprays?","cost-savings"),("What is the net return per hectare of a bearing apple orchard?","cost-savings"),
("What is apple scab worth in lost yield in Kashmir?","loss-evidence-gap"),("Is the 72.68 per cent loss figure about apple scab?","loss-evidence-gap"),
("What scab severity do untreated trees reach?","loss-evidence-gap"),("What share of the crop did scab make unfit for market in Uttarakhand?","loss-evidence-gap")]
def s(q,inc='memories,facts'):
    r=httpx.get('http://127.0.0.1:8351/knowledge/unified-search',params=dict(query=q,include=inc,limit=25),timeout=60).json()['results']
    out=[]
    for x in r:
        m=x.get('metadata') or {}; slug=m.get('slug','')
        if x['source']=='memory': out.append(('doc:'+slug,round(m.get('vector_score') or 0,3),x['text'][:150]))
        else: out.append(('fact:'+(x.get('episode') or '')[:40],round(m.get('vector_score') or 0,3),x['text'][:150]))
    return out
h1=h3=0
for q,e in Q:
    a=s(q); ok=[e in x[0].lower() or e in x[2].lower() for x in a]
    h1+=ok[0] if ok else 0; h3+=any(ok[:3])
    mark='OK  ' if (ok and ok[0]) else ('top3' if any(ok[:3]) else 'MISS')
    print(f"{mark} {q}\n     -> {a[0][0]} {a[0][1]} | {a[0][2][:110]}")
print(f"\nhit@1 {h1}/{len(Q)}  hit@3 {h3}/{len(Q)}")
