"""Two separate measures: (1) right source document in top 1/3, (2) the actual answer string present in top 5/10."""
import httpx,re
EP={'pat':'Ascospore maturation model','mills':'Revised Mills','trial':'SKUAST-Kashmir fungicide','costs':'What Kashmir apple growers spend','sav':'Potential savings','gap':'What a scab loss'}
Q=[("What is the alpha parameter of the PAT ascospore model?",'pat',r'7\.50'),
 ("When does apple scab ascospore risk begin in Kashmir?",'pat',r'24 February|147'),
 ("How many cumulative degree days start the maximum scab risk phase?",'pat',r'40[01]|431'),
 ("Was the scab model validated against disease symptoms or only spore counts?",'pat',r'not.*(infection|severity)|spore counts'),
 ("What hourly rainfall triggers ascospore discharge?",'pat',r'0\.2 ?mm'),
 ("Which spore trap was used at Shalimar?",'pat',r'Burkard'),
 ("How many hours of leaf wetness cause infection at 10 degrees?",'mills',r'\b11 hours'),
 ("How is the average temperature of a wet period calculated?",'mills',r'divided'),
 ("How many days until scab lesions appear at 16 degrees?",'mills',r'9 to 10|9-10'),
 ("By how much did fungicides reduce leaf scab in the SKUAST-K trial?",'trial',r'77\.9|93\.8'),
 ("How many sprays do Kashmir farmers routinely apply for scab?",'trial',r'14|16'),
 ("What do non-adopters spend on pesticides per hectare?",'costs',r'69,?543'),
 ("What does the Cabriotop spray cost at fruit development IV?",'costs',r'7,?827'),
 ("What is the labour and energy cost of spraying per hectare?",'costs',r'27,?314'),
 ("Is the number of sprays a significant determinant of gross returns?",'costs',r'-0\.055|not significant|0\.548'),
 ("What yield per hectare do spray schedule adopters get?",'costs|sav',r'39,?570'),
 ("How much could growers save by following only the essential sprays?",'sav',r'38,?355|30,?809'),
 ("What is the net return per hectare of a bearing apple orchard?",'sav',r'619,?695|588,?853'),
 ("Is there a published apple scab yield loss figure for Kashmir?",'gap',r'No peer-reviewed|no peer-reviewed|not found'),
 ("Is the 72.68 per cent loss figure about apple scab?",'gap',r'scar skin|viroid'),
 ("What scab severity do untreated trees reach?",'gap',r'75\.93|65\.2'),
 ("What share of the crop did scab make unfit for market in Uttarakhand?",'gap',r'23 per cent')]
def hits(q,k=25):
    r=httpx.get('http://127.0.0.1:8351/knowledge/unified-search',params=dict(query=q,include='memories,facts',limit=k),timeout=60).json()['results']
    out=[]
    for x in r:
        m=x.get('metadata') or {}
        out.append(((x.get('episode') or m.get('title') or m.get('slug') or ''), x['text']))
    return out
d1=d3=a5=a10=0
for q,src,pat in Q:
    h=hits(q); names=[EP[s] for s in src.split('|')]
    ok=[any(n.lower() in e.lower() for n in names) for e,_ in h]
    d1+=bool(ok and ok[0]); d3+=any(ok[:3])
    pos=next((i for i,(_,t) in enumerate(h) if re.search(pat,t,re.I)),None)
    a5+=pos is not None and pos<5; a10+=pos is not None and pos<10
    print(f"{'D1' if (ok and ok[0]) else 'D3' if any(ok[:3]) else '--'} answer@{pos if pos is not None else '>25'}  {q}")
n=len(Q); print(f"\nright document: top1 {d1}/{n}, top3 {d3}/{n}\nanswer text present: top5 {a5}/{n}, top10 {a10}/{n}")
