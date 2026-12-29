"""SKUAST-K apple guide 2023: spray schedule as structured records.
Transcribed from the PDF's table cells. verify() checks every product + dose against the PDF text.
Doses are per 100 litres of water. NOT reviewed by a plant pathologist; research use only."""
import json, re, sys
M=lambda *a:[dict(product=p,dose=d) for p,d in a]
DITHIO=M(("Mancozeb 75 WP","300 g"),("Captan 50 WP","300 g"),("Propineb 70 WP","300 g"),("Zineb 75 WP","300 g"),("Metiram 70 WG","300 g"))
MITE3=M(("Hexythiazox 5.45 EC","40 ml"),("Spiromesifen 22.9 SC","40 ml"))
S=[
 dict(spray="I",stage="Delayed dormancy",timing="Do not spray beyond green tip stage",oil=M(("Horticulture Mineral Oil","2 litres"))),
 dict(spray="II",stage="Green tip",fungicide=DITHIO),
 dict(spray="III",stage="Pink bud",timing="10-14 days after spray II",
  fungicide=M(("Metiram 55% + Pyraclostrobin 5% 60 WG","100 g"),("Zineb 68% + Hexaconazole 4% 72 WP","100 g"),("Dodine 65 WP","60 g"),("Dodine 40 SC","90 ml"),("Tebuconazole 6.7% + Captan 26.9% 33.6 SC","250 ml")),
  insecticide=M(("Dimethoate 30 EC","100 ml"),("Thiacloprid 21.7 SC","40 ml")),insect_rule="Dimethoate only if the mineral oil spray was missed; Thiacloprid for blossom thrips when 2 or more thrips per flower are seen"),
 dict(spray="IV",stage="Petal fall",timing="When 60-70 per cent petal fall occurs",
  fungicide=M(("Difenoconazole 25 EC","30 ml"),("Flusilazole 40 EC","20 ml"),("Trifloxystrobin 25% + Tebuconazole 50% 75 WG","40 g"),("Fluopyram 17.7% + Tebuconazole 17.7% 400 SC","50 ml")),
  insecticide=M(("Dimethoate 30 EC","100 ml"),("Quinalphos 25 EC","100 ml"),("Neem oil 1500 ppm","300 ml")),insect_rule="Need based. Neem oil is to be followed by Lecanicillium lecanii 1.0% WP 500 g or Metarhizium anisopliae 1.0% WP 500 g after a gap of 4 days",
  acaricide=MITE3+M(("Fenazaquin 10 EC","40 ml"),("Cyenopyrafen 30 SC","30 ml")),mite_rule="When 4-5 mites per leaf are observed"),
 dict(spray="V",stage="Fruitlet (pea size)",timing="10-14 days after spray IV",
  fungicide=M(("Zineb 68% + Hexaconazole 4% 72 WP","100 g"),("Dodine 65 WP","60 g"),("Dodine 40 SC","90 ml"),("Fluxapyroxad 250 g/l + Pyraclostrobin 250 g/l 500 SC","20 ml"),("Tebuconazole 6.7% + Captan 26.9% 33.6 SC","250 ml")),
  insecticide=M(("Chlorpyriphos 20 EC","100 ml"),("Dimethoate 30 EC","100 ml"),("Thiacloprid 21.7 SC","40 ml")),insect_rule="For insects",
  acaricide=MITE3,mite_rule="When more than 5 mites per leaf are observed"),
 dict(spray="VI",stage="Fruit development I",timing="12-15 days after spray V",
  fungicide=DITHIO+M(("Ziram 80 WP","200 g")),
  insecticide=M(("Chlorpyriphos 20 EC","100 ml"),("Quinalphos 25 EC","100 ml"),("Neem oil 1500 ppm","300 ml")),insect_rule="Need based. Neem oil is to be followed by Lecanicillium lecanii 1.0% WP 500 g",
  acaricide=MITE3,mite_rule="When population is more than 10 mites per leaf"),
 dict(spray="VII",stage="Fruit development II",timing="12-15 days after spray VI",
  fungicide=M(("Difenoconazole 25 EC","30 ml"),("Flusilazole 40 EC","20 ml"),("Trifloxystrobin 25% + Tebuconazole 50% 75 WG","40 g"),("Fluxapyroxad 250 g/l + Pyraclostrobin 250 g/l 500 SC","20 ml")),
  insecticide=M(("Dimethoate 30 EC","100 ml"),("Chlorpyriphos 20 EC","100 ml"),("Quinalphos 25 EC","100 ml"),("Thiacloprid 21.7 SC","40 ml")),insect_rule="For insects",
  acaricide=MITE3+M(("Fenazaquin 10 EC","40 ml"),("Summer spray Oil","750 ml")),mite_rule="For mites"),
 dict(spray="VIII",stage="Fruit development III",timing="12-15 days after spray VII",
  fungicide=M(("Mancozeb 75 WP","300 g"),("Zineb 75 WP","300 g"),("Ziram 80 WP","200 g"),("Ziram 27 SC","600 ml"),("Chlorothalonil 75 WP","150 g")),
  insecticide=M(("Chlorpyriphos 20 EC","100 ml"),("Dimethoate 30 EC","100 ml"),("Quinalphos 25 EC","100 ml"),("Thiacloprid 21.7 SC","40 ml"),("Neem oil 1500 ppm","300 ml")),insect_rule="Need based. Neem oil is to be followed by Lecanicillium lecanii 1.0% WP 500 g or Metarhizium anisopliae 1.0% WP 500 g after a gap of 4 days",
  acaricide=M(("Fenazaquin 10 EC","40 ml"),("Spiromesifen 22.9 SC","40 ml"),("Cyenopyrafen 30 SC","30 ml")),mite_rule="If population is more than 10 mites per leaf"),
 dict(spray="IX(a)",stage="Fruit development IV",timing="12-18 days after spray VIII",target="Alternaria leaf blotch and scab",
  fungicide=M(("Zineb 68% + Hexaconazole 4% 72 WP","100 g"),("Hexaconazole 5 EC","50 ml"),("Myclobutanil 10 WP","70 g"),("Metiram 55% + Pyraclostrobin 5% 60 WG","100 g"))),
 dict(spray="IX(b)",stage="Fruit development IV",timing="12-18 days after spray VIII",target="Marssonina leaf blotch, sooty blotch and flyspeck",
  fungicide=M(("Mancozeb 75 WP","300 g"),("Ziram 27 SC","600 ml"),("Propineb 70 WP","300 g"),("Ziram 80 WP","200 g"),("Metiram 70 WG","300 g"))),
 dict(spray="X",stage="Pre-harvest",timing="20-25 days before harvest; need based, for long term storage",
  fungicide=M(("Mancozeb 75 WP","300 g"),("Captan 50 WP","300 g"),("Ziram 80 WP","200 g"),("Zineb 75 WP","300 g"),("Metiram 70 WG","300 g"))),
 dict(spray="XII",stage="Post-harvest",insecticide=M(("Chlorpyriphos 20 EC","100 ml"),("Quinalphos 25 EC","100 ml")),insect_rule="Chlorpyriphos need based; Quinalphos where apple blotch leaf miner is a problem",
  acaricide=M(("Fenazaquin 10 EC","40 ml")),mite_rule="If population is more than 20 mites per leaf"),
]
SRC="SKUAST-Kashmir, Management Guide for Apple Orchards in Kashmir (2023)"
def md():
    o=[f"# {SRC}: spray schedule","","Structured transcription for research use. Doses are per 100 litres of water. The guide applies to normal weather conditions; it tells growers to contact Horticulture Development Officers, KVK scientists or SKUAST-Kashmir under abnormal weather. Not reviewed by a plant pathologist.",""]
    for s in S:
        h=f"Spray {s['spray']} at {s['stage']} stage"
        o+=[f"## {h}",""]
        if s.get('target'): o.append(f"{h} targets {s['target']}.")
        if s.get('timing'): o.append(f"{h} timing: {s['timing']}.")
        for k,r in (('oil',None),('fungicide',None),('insecticide','insect_rule'),('acaricide','mite_rule')):
            if s.get(k):
                rule=f" Condition: {s[r]}." if r and s.get(r) else ""
                o.append(f"{h}, {k} options (choose one): "+"; ".join(f"{x['product']} at {x['dose']} per 100 litres" for x in s[k])+"."+rule)
            elif k=='fungicide': o.append(f"{h}: the guide lists no fungicide.")
        o.append("")
    return "\n".join(o)
PAGE={"I":4,"II":4,"III":4,"IV":5,"V":5,"VI":6,"VII":6,"VIII":7,"IX(a)":7,"IX(b)":7,"X":8,"XII":8}
def verify(pdf):
    """Each product (last component + strength) must sit directly before its dose, in the right column of the right page."""
    import pdfplumber
    n=lambda t:re.sub(r'[^a-z0-9.]','',t.lower().replace('thiocloprid','thiacloprid').replace('myclobutanill','myclobutanil').replace('fenzaquin','fenazaquin').replace('20 c (','20 ec (').replace('litres','l'))
    bad=[];tot=0
    with pdfplumber.open(pdf) as p:
        for s in S:
            rows=[r for t in p.pages[PAGE[s['spray']]-1].extract_tables() for r in t]
            col={3:n(' '.join(r[3] or '' for r in rows)),4:n(' '.join(r[4] or '' for r in rows))}
            for k in('oil','fungicide','insecticide','acaricide'):
                for x in s.get(k,[]):
                    tot+=1; key=n(x['product'].split(' + ')[-1])+n(x['dose'])
                    if key not in col[4 if k=='fungicide' else 3].replace('neemoil1500ppm300ml','neemoil1500ppm300ml'): bad.append((s['spray'],k,key))
    return tot,bad
RULES="""Rules that apply to every spray in this guide (page 7 of the guide):
- Avoid mixing fungicides, insecticides and spray suspensions. Keep a gap of 3-4 days between insecticide and fungicide sprays.
- The same pesticide should not be repeated in two consecutive sprays.
- No spray should be done during the full bloom period.
- Stop insecticide and fungicide sprays 3-4 weeks before harvest.
- If heavy rain falls within 12 hours of a spray, repeat the spray immediately (when adjuvants or stickers are not used).
- Stickers should not be used with Dodine.
- Inform nearby beekeepers before spraying. Avoid spraying in high temperatures or rainy weather; spray in the early morning or evening.
"""
def split():
    """One file per spray, so a search hit can never mix growth stages."""
    import pathlib
    parts=md().split("\n## "); head=parts[0].split("\n")[2]
    d=pathlib.Path("docs/sprays"); d.mkdir(exist_ok=True)
    for q in parts[1:]:
        name=q.split("\n")[0]; slug=re.sub(r"[^a-z0-9]+","-",name.lower()).strip("-")
        (d/f"{slug}.md").write_text(f"# {SRC}: {name}\n\n{q.split(chr(10),1)[1].strip()}\n\n{head}\n")
    (d/"spray-rules.md").write_text(f"# {SRC}: rules for all sprays\n\n{RULES}")
if __name__=="__main__":
    split()
    json.dump(S,open('docs/skuast-apple-2023.json','w'),indent=1); open('docs/skuast-apple-2023-sprays.md','w').write(md()); print(verify(sys.argv[1]))
