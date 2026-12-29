"""Merge duplicate names that KOI's resolver left apart. Reviewed list, not automatic. --apply to commit."""
import os,sys,re,asyncio,asyncpg,httpx
APPLY='--apply' in sys.argv
RULES=[(r'^(sher-e-kashmir university of agricultural sciences and technology.*|skuast[ -]k(ashmir)?)$','Organization','Sher-e-Kashmir University of Agricultural Sciences and Technology of Kashmir (SKUAST-K)'),
       (r'^nazir ahmad gan(ai|ie)$','Person','Nazir Ahmad Ganai')]
async def main():
    c=await asyncpg.connect(os.environ['DATABASE_URL']); H={'Authorization':'Bearer '+os.environ['KOI_CLAIMS_SERVICE_TOKEN']}
    for pat,typ,keep in RULES:
        rows=[r for r in await c.fetch("select fuseki_uri u,entity_text t from entity_registry where entity_type=$1",typ) if re.match(pat,r['t'],re.I)]
        s=next((r for r in rows if r['t']==keep),None)
        if not s: print('no survivor',keep); continue
        for r in rows:
            if r['u']==s['u']: continue
            x=httpx.post('http://127.0.0.1:8351/entities/merge',headers=H,json=dict(survivor_uri=s['u'],loser_uri=r['u'],dry_run=not APPLY,merged_by='hash',reason='same referent, spelling variant'),timeout=60)
            print(x.status_code,r['t'],'->',keep,(x.json().get('total_refs_rewired'),x.json().get('applied')) if x.status_code==200 else x.text[:300])
asyncio.run(main())
