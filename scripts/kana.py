"""手順4.5: 駅名のふりがなを Wikidata（CC0）から付ける → site/data.json の G[].k
駅データ.jp の無料版にはカナがないため。data/raw/wikidata_kana.csv（鉄道駅の名前・読み P1814・位置）を使う。
同じ駅名（「駅」「停留場」などと〈〉内の副名を除いて比べる）で、1.5km 以内にあるものの読みを採る。
複数あるときは最も多い読み、同数なら近いもの。見つからない駅は k を付けない（アプリはふりがなを出さない）。
"""
import csv,json,math,re,collections
def norm(n): return re.sub(r'(駅|停留場|停留所|電停|信号場)$','',re.sub(r'[〈（(].*?[〉）)]','',n)).replace('ヶ','ケ').replace('ヵ','カ').strip()
def strip_kana(k): return re.sub(r'(えき|ていりゅうじょう|ていりゅうしょ|でんてい)$','',re.sub(r'[（(].*?[）)]','',k)).strip()
def km(a,b,c,d):
  K=math.cos(math.radians((a+c)/2));return math.hypot((d-b)*K*111.32,(c-a)*110.57)
if __name__=='__main__':
  import os
  # 読みの出どころ: Wikidata（P1814）を先に使い、その駅の候補がなければ Wikipedia の記事の読み（scripts/kana_wp.py が作る data/raw/wikipedia_kana.csv）
  srcs=[]
  for src in ('data/raw/wikidata_kana.csv','data/raw/wikipedia_kana.csv'):
    by=collections.defaultdict(list)
    if os.path.exists(src):
      for r in csv.DictReader(open(src,encoding='utf-8-sig')):
        k=strip_kana(r['kana'])
        if k and re.fullmatch(r'[ぁ-ゖー・ 　ゔ]+',k): by[norm(r['label'])].append((float(r['lat']),float(r['lon']),k))
    srcs.append(by)
  d=json.load(open('site/data.json',encoding='utf-8'))
  hit=[0]*len(srcs)
  for g in d['G']:
    g.pop('k',None)
    for j,by in enumerate(srcs):
      c=[(km(g['la'],g['lo'],a,b),k) for a,b,k in by.get(norm(g['n']),[]) if km(g['la'],g['lo'],a,b)<1.5]
      if not c: continue
      n=collections.Counter(k for _,k in c)
      g['k']=min(n,key=lambda k:(-n[k],min(x for x,kk in c if kk==k)))
      hit[j]+=1;break
  # 手で決めた読み（data/kana_manual.csv）
  man={}
  if os.path.exists('data/kana_manual.csv'):
    for r in csv.reader(open('data/kana_manual.csv',encoding='utf-8-sig')):
      if r and not r[0].startswith('#') and r[0]!='駅名': man[r[0]]=r[1]
  names={g['n'] for g in d['G']}
  for n in man: assert n in names,('kana_manual.csv: 駅がない',n)
  for g in d['G']:
    if g['n'] in man: g['k']=man[g['n']]
  print('手で決めた読み',len(man))
  print('kana',sum(1 for g in d['G'] if g.get('k')),'/',len(d['G']),'(Wikidata',hit[0],'Wikipedia',hit[1],')')
  json.dump(d,open('site/data.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
