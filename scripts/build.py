"""手順2: 駅データ.jp の CSV から南東北＋新潟の4県の駅・路線・接続を抽出し、geo.json の線形を付けて build/data.json に出力する"""
import re,json,collections
from common import act,ln,co,edges,area,gkey
lines=sorted(edges)
# ラインカラー。駅データ.jp に色があるのは東京メトロだけなので、他は公式の色に近い値を手で入れている（要確認）
# 2026-12-03: 一部の色を日本語版 Wikipedia「日本の鉄道ラインカラー一覧」の記載値に直した（路線自身の色と判断できたものだけ）
# 南東北＋新潟版（2026-12-07）: 首都圏版・北陸版・北東北版にもある路線はその色にそろえた（常磐線・水郡線・上越線・野岩鉄道・
# あいの風とやま鉄道・東北本線・奥羽本線・羽越本線）。ほかは公式のラインカラーがわからないので、隣り合う路線を見分けやすい仮の色（要確認）
COL={
'11202':'#3B7D3B','11208':'#E4007F','11214':'#00A497','11216':'#7B3F98','11217':'#72BC4A','11218':'#8DC21F','11219':'#8F5A2B',
'11220':'#1BA1C4','11221':'#F08300','11222':'#0068B7','11223':'#E8B000','11224':'#5BA632','11225':'#D7000F','11226':'#2E8B57',
'11227':'#5E5CB8','11228':'#B5462F','11229':'#3333FF','11230':'#3333FF','11231':'#3E7CB1','11338':'#E25822','11342':'#00B3E6',
'11404':'#E60012','11406':'#00A650','11407':'#6F8F3A','11408':'#EE7800','11409':'#9C7A3C','11410':'#C47A2C',
'99211':'#E95295','99213':'#00A3AF','99214':'#009944','99218':'#00A0E9','99215':'#E6007E','99216':'#B8860B','99217':'#1E90C8',
'99341':'#1F5FA8','99402':'#9B59B6','99427':'#C2185B','99423':'#2BA6A0','99424':'#D9A800','99425':'#2BA36B'}
# 路線名の「(東京～熱海)」のような区間の注記は外す。外すと他の路線と同じ名前になる場合（八高線など）は残す
_short=lambda l:re.sub(r'\([^)]*～[^)]*\)','',ln[l]['line_name'])
_cnt=collections.Counter(_short(l) for l in edges)
def lname(l):
  n=_short(l)
  return n if _cnt[n]==1 else ln[l]['line_name']
used=set()
for l in lines:
  for a,b in edges[l]: used.add(a);used.add(b)
# 乗換駅のまとめ方: 駅データ.jp のグループコードが同じでも、駅名が違えば別の駅として扱う（common.gkey）
# （例: 御茶ノ水と新御茶ノ水、京成関屋と牛田）。〈〉内の副名と「ヶ/ケ」の表記ゆれは同じ名前とみなす
gm=collections.defaultdict(list)
for c in used: gm[gkey(c)].append(c)
gkeys=sorted(gm,key=lambda k:(int(k.split('|')[0]),min(int(c) for c in gm[k])))
gidx={g:i for i,g in enumerate(gkeys)}
# 駅の位置は、線路上の位置（geom.py の build/anchor.json）があればそれを使う。なければ駅データ.jp の座標
ANC=json.load(open('build/anchor.json',encoding='utf-8'))
pos=lambda c:ANC.get(c) or [float(act[c]['lat']),float(act[c]['lon'])]
G=[]
for g in gkeys:
  mem=sorted(gm[g]);nm=collections.Counter(act[c]['station_name'] for c in mem)
  s0=act[min(mem,key=lambda c:(-nm[act[c]['station_name']],len(act[c]['station_name']),int(c)))]  # 最も多い表記、同数なら短い表記
  ws=[area(act[c]) for c in mem];w=next((x for x in ws if x),'')
  G.append({'n':s0['station_name'],'w':w,'la':round(sum(pos(c)[0] for c in mem)/len(mem),5),'lo':round(sum(pos(c)[1] for c in mem)/len(mem),5),'l':[],'o':0 if w else 1})
L=[]
GEO=json.load(open('build/geo.json',encoding='utf-8'))
for li,l in enumerate(lines):
  cs=sorted({c for e in edges[l] for c in e},key=lambda c:(int(act[c]['e_sort'] or c),int(c)))
  ix={c:i for i,c in enumerate(cs)}
  L.append({'n':lname(l),'c':('#'+ln[l]['line_color_c']) if ln[l]['line_color_c'] else COL.get(l,'#888888'),'co':co[ln[l]['company_cd']]['company_name'],
    's':[[gidx[gkey(c)],round(pos(c)[0],5),round(pos(c)[1],5)] for c in cs],'e':[[ix[a],ix[b]] for a,b in edges[l]],'g':[[v for p in GEO[f'{l}|{a}|{b}'] for v in p] if f'{l}|{a}|{b}' in GEO else 0 for a,b in edges[l]]})
  for c in cs:
    gl=G[gidx[gkey(c)]]['l']
    if li not in gl: gl.append(li)
d={'L':L,'G':G}
s=json.dumps(d,ensure_ascii=False,separators=(',',':'))
open('build/data.json','w',encoding='utf-8').write(s)
print(len(G),sum(1-g['o'] for g in G),len(s))
