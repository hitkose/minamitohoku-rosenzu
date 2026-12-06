"""ふりがなの補い（取得用。手順の外で必要なときだけ実行する）: Wikidata に読み（P1814）がない駅の読みを、日本語版 Wikipedia の記事の冒頭から取る
入力: site/data.json（wikipedia_kana.csv なしで kana.py を実行した後。Wikidata に読みがない駅が対象）、data/raw/wikidata_articles.csv（駅・停留場の Wikidata 項目と日本語版 Wikipedia の記事。クエリは CLAUDE.md）
出力: data/raw/wikipedia_kana.csv（wikidata_kana.csv と同じ列: item,label,kana,lat,lon）。kana.py が Wikidata の次に使う
読みは記事の冒頭の「○○駅（まるまるえき）」の括弧内のひらがな。取れないものは出さない
"""
import csv,json,math,re,time,urllib.request,urllib.parse,urllib.error
from kana import norm,km   # 駅名の比べ方は kana.py と同じ
d=json.load(open('site/data.json',encoding='utf-8'))
arts=list(csv.DictReader(open('data/raw/wikidata_articles.csv',encoding='utf-8-sig')))
need={}
for g in d['G']:
  if g.get('k'): continue
  c=[(km(g['la'],g['lo'],float(a['lat']),float(a['lon'])),a) for a in arts if norm(a['label'])==norm(g['n'])]
  c=[x for x in c if x[0]<1.5]
  if c: a=min(c,key=lambda x:x[0])[1];need[urllib.parse.unquote(a['article'].rsplit('/',1)[1]).replace('_',' ')]=a
titles=sorted(need);out={}
UA={'User-Agent':'rosenzu-build/1.0 (static site build script)'}
for i in range(0,len(titles),20):
  q=urllib.parse.urlencode({'action':'query','format':'json','prop':'extracts','exintro':1,'explaintext':1,'exchars':300,'redirects':1,'titles':'|'.join(titles[i:i+20])})
  for t_ in range(6):   # 混んでいるとき（429）は待って取り直す
    try: r=json.load(urllib.request.urlopen(urllib.request.Request('https://ja.wikipedia.org/w/api.php?'+q,headers=UA),timeout=60))['query'];break
    except urllib.error.HTTPError as e:
      if e.code!=429: raise
      time.sleep(int(e.headers.get('Retry-After') or 30)+5)
  else: raise SystemExit('Wikipedia API が混んでいて取れない')
  back={x['to']:x['from'] for x in r.get('redirects',[])}
  for p in r['pages'].values():
    t=back.get(p['title'],p['title']);ex=p.get('extract','')
    m=re.search(r'（([ぁ-ゖァ-ヺー・ 　ゔ]+)[、,）]',ex[:120])
    # カタカナ（「ハウステンボスえき」など）はひらがなにする
    if m and t in need: out[t]=''.join(chr(ord(ch)-0x60) if 'ァ'<=ch<='ヶ' else ch for ch in m.group(1)).replace(' ','').replace('　','')
  time.sleep(3)
with open('data/raw/wikipedia_kana.csv','w',encoding='utf-8',newline='') as f:
  w=csv.writer(f);w.writerow(['item','label','kana','lat','lon'])
  for t in titles:
    if t in out: a=need[t];w.writerow([a['item'],a['label'],out[t],a['lat'],a['lon']])
print('対象',len(titles),'読みが取れた',len(out))
