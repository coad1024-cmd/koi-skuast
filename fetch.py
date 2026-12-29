import trafilatura, pathlib, requests, sys
U={
"pesticide-minimising":"https://kashmirreader.com/2024/03/05/striving-for-minimising-pesticide-use-is-not-a-myth/",
"insurance-tender":"https://www.greaterkashmir.com/business/kashmir-apple-growers-await-crop-insurance-as-jk-readies-fresh-tender-12566177",
"insurance-fresh-bids":"https://www.etvbharat.com/amp/en/state/jammu-kashmir-govt-to-launch-fresh-bids-amid-crop-insurance-demand-by-apple-farmers-enn26060104098",
"caiml-apple":"https://kashmirlife.net/ai-push-for-apple-economy-jammu-kashmir-sets-up-dedicated-centre-at-skuast-k-426443/",
"meity-programme":"https://www.greaterkashmir.com/front-page-2/meitys-rs-42-cr-agri-tech-initiative-finds-home-in-skuast-k/",
"carbon-uncertain":"https://www.greaterkashmir.com/kashmir/kashmirs-farmers-eye-carbon-credits-but-local-gains-remain-uncertain-12676886",
"leaf-miner-advisory":"https://kashmirlife.net/apple-blotch-leaf-miner-in-kashmir-skuast-k-advisory-355486/",
"plant-health-clinic":"https://kashmirreader.com/2026/05/19/skuast-k-launches-ai-driven-plant-health-clinic/",
"jkcip-ifad-review":"https://kashmirreader.com/2026/12/23/ifad-mission-reviews-rs-1800-cr-jkcip-calls-for-faster-action/"}
for k,u in U.items():
    try:
        r=requests.get(u,timeout=40,headers={'User-Agent':'Mozilla/5.0'}); t=trafilatura.extract(r.text,output_format='markdown',with_metadata=False,include_comments=False) or ''
        m=trafilatura.extract_metadata(r.text); title=(m.title if m else k); date=(m.date if m else '')
        if len(t)>400: pathlib.Path(f'docs/{k}.md').write_text(f"# {title}\n\nSource: {u}\nDate: {date}\n\n{t}\n")
        print(k,r.status_code,len(t),title,date)
    except Exception as e: print(k,'FAIL',e)
