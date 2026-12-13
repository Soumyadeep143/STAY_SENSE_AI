import json,urllib.parse,urllib.request,pathlib,io,re,html
import time
from PIL import Image,ImageOps
base=pathlib.Path(__file__).resolve().parents[1] / 'public' / 'planner'
(base / 'photos').mkdir(parents=True, exist_ok=True)
ua='StaySenseCatalog/1.0 (https://github.com/Soumyadeep143/STAY_SENSE_AI)'
def fetch(url):return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':ua}),timeout=12).read()
def query(domain,args):return json.loads(fetch(f'https://{domain}/w/api.php?'+urllib.parse.urlencode(args)))
def val(e,p):return [v.get('mainsnak',{}).get('datavalue',{}).get('value') for v in e['claims'].get(p,[]) if v.get('rank')!='deprecated']
places={
 'paris':{'name':'Paris','country':'France','center':[48.8566,2.3522],'coverage':{'hotel':[418,75,75],'food':[108,81,79],'attraction':[61,50,50]},'plan':{'hotel':['Q111390745','Q3146289','Q111390577'],'food':['Q895021','Q1071456','Q115180413'],'attraction':['Q19675','Q23402','Q19967292'],'transport':['Q800627']}},
 'new-york':{'name':'New York City','country':'United States','center':[40.7484,-73.9857],'coverage':{'hotel':[262,145,144],'food':[246,89,88],'attraction':[29,20,20]},'plan':{'hotel':['Q111394962','Q240711'],'food':['Q2611788','Q5090112'],'attraction':['Q188740','Q1478423','Q7013887','Q49520655'],'transport':['Q11290']}}
}
ids=[i for d in places.values() for c in d['plan'].values() for i in c]; j=query('www.wikidata.org',{'action':'wbgetentities','ids':'|'.join(ids),'props':'claims|labels|descriptions|info','languages':'en|fr','format':'json'})['entities']
clean=lambda s:html.unescape(re.sub('<[^>]+>','',s)).strip()
for code,d in places.items():
 rows=[]
 for kind,keys in d.pop('plan').items():
  for q in keys:
   e=j[q]; coords=[v for v in val(e,'P625') if isinstance(v,dict) and v.get('globe','').endswith('Q2')]; label=(e['labels'].get('en') or e['labels'].get('fr') or {}).get('value')
   if not coords or not label: print('missing',q,label);continue
   point=coords[0]; p={'id':q,'kind':kind,'name':label,'coords':[point['latitude'],point['longitude']],'source':f'https://www.wikidata.org/wiki/{q}','sourceLicence':'CC0-1.0','sourceRevision':e.get('lastrevid'),'sourceModified':e.get('modified'),'photo':None}
   for title in val(e,'P18')[:3]:
    if not isinstance(title,str):continue
    try:
     time.sleep(.4)
     m=next(iter(query('commons.wikimedia.org',{'action':'query','titles':'File:'+title,'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':640,'iiextmetadatafilter':'LicenseShortName|LicenseUrl|Artist|Attribution','format':'json'})['query']['pages'].values()))['imageinfo'][0]
     ext=m['extmetadata']; field=lambda k: clean(ext.get(k,{}).get('value','')); licence=field('LicenseShortName'); author=field('Attribution') or field('Artist'); license_url=field('LicenseUrl'); original=m['descriptionurl']; thumb=m.get('thumburl')
     if not author or not re.fullmatch(r'CC BY(?:-SA)? [\d.]+(?: [A-Z]{2,3})?',licence,re.I) or not license_url.startswith('https://creativecommons.org/') or not thumb or not original.startswith('https://commons.wikimedia.org/'):continue
     data=fetch(thumb); im=ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert('RGB'); im.thumbnail((640,640)); im.save(base/'photos'/f'{q}.webp','WEBP',quality=79,method=5)
     p['photo']={'url':f'/planner/photos/{q}.webp','source':original,'title':title,'author':author,'licence':licence,'licenceUrl':license_url,'change':'Resized and displayed with a crop'}; break
    except Exception as ex:print('photo not used',q,type(ex).__name__,str(ex)[:110],flush=True)
   rows.append(p);print(code,kind,q,label,p['coords'],bool(p['photo']),flush=True)
 d['suggestions']=rows
 d['coverageBasis']='Wikidata within 3 km of the measured center; English labels and direct hotel/restaurant/tourist-attraction or museum types, not verified open businesses. Photos independently checked on Commons; counts are not the size of the selected planner list.'
 d['coverageMeasuredAt']='2026-12-13T19:27:51Z'
(base/'cities.json').write_text(json.dumps(places,indent=2,ensure_ascii=False)+'\n')
