"""UCR 0.3.1. Python 3.11+. Source and license notes in README.md."""
from pathlib import Path
import re, urllib.request, json, datetime, os, sys
from concurrent.futures import ThreadPoolExecutor
P=Path
META='https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/'
SUKKA='https://raw.githubusercontent.com/SukkaLab/ruleset.skk.moe/master/Clash/non_ip/ai.txt'
sources={k:META+k+'.list' for k in ('openai','anthropic','google-deepmind','xai')}
sources['sukka']=SUKKA
groups='dev media direct ai direct ads proxy ai proxy proxy media proxy dev proxy direct proxy'.split()
def require(ok,msg):
    if not ok: raise ValueError(msg)
def valid(s):
    return bool(re.fullmatch(r'DOMAIN(?:-SUFFIX)?,(?:[a-z0-9_-]+\.)+[a-z]{2,63}',s)) and len(s)<270
def fetch(k):
    with urllib.request.urlopen(sources[k],timeout=25) as r:
        text=r.read(150001).decode('utf8')
    require(len(text)<150000,'large source')
    rows=set()
    for x in text.splitlines():
        x=x.strip().lower()
        if not x or x.startswith('#'):continue
        if k=='sukka':
            t,_,h=x.partition(',')
            if t=='domain-keyword':continue
            row=t.upper()+','+h
        else:row=('DOMAIN-SUFFIX,'+x[2:] if x.startswith('+.') else 'DOMAIN,'+x)
        require(valid(row),'invalid '+k+' line '+repr(row[:75]))
        rows.add(row)
    sentinel=dict(openai='chatgpt.com',anthropic='claude.ai',xai='x.ai',sukka='chatgpt.com')
    sentinel['google-deepmind']='gemini.google.com'
    require(len(rows)>=4 and any(x.endswith(','+sentinel[k]) for x in rows),'missing anchor '+k)
    return sorted(rows)
def covers(r,h):
    typ,x=r.split(',')
    return x==h or (typ=='DOMAIN-SUFFIX' and h.endswith('.'+x))
def overlap(a,b):return covers(a,b.split(',')[1]) or covers(b,a.split(',')[1])
def load(i):
    lines=P(f'ucr{i:02}.yaml').read_text().splitlines()
    require(lines[0]=='payload:' and len(lines)>1 and all(x.startswith('- ') and valid(x[2:]) for x in lines[1:]),'invalid file '+str(i))
    return [x[2:] for x in lines[1:]]
def test(files):
    samples={'ai':'ws.chatgpt.com android.chat.openai.com ios.chat.openai.com api.anthropic.com gemini.google.com accounts.google.com generativelanguage.googleapis.com grok.com api.x.ai api.githubcopilot.com','media':'www.youtube.com youtubei.googleapis.com googlevideo.com','dev':'github.com huggingface.co docker.io','ads':'doubleclick.net','direct':'bilibili.com','proxy':'apple.com microsoft.com'}
    for group,hosts in samples.items():
        for h in hosts.split():

            got=next((g for g,rs in zip(groups,files) for r in rs if covers(r,h)),None)
            require(got==group,'routing regression '+h)
    require(not overlap('DOMAIN-SUFFIX,openai.com','DOMAIN,notopenai.com'),'boundary')
    require(overlap('DOMAIN-SUFFIX,x.com','DOMAIN-SUFFIX,grok.x.com'),'collision')
def run():
    files=[load(i) for i in range(1,17)]
    test(files)
    if '--test' in sys.argv:return
    state=P('tracking.json')
    prev=json.loads(state.read_text()) if state.exists() else {}
    with ThreadPoolExecutor(5) as pool:now=dict(zip(sources,pool.map(fetch,sources)))
    today=str(datetime.date.today())
    meta=set().union(*(set(now[k]) for k in sources if k!='sukka'))
    both=meta & set(now['sukka'])
    report=['# UCR '+today]
    log=[]
    for k,rows in now.items():
        old=set(prev.get('sources',{}).get(k,[]))
        plus=set(rows)-old
        minus=old-set(rows)
        report.append(f'### {k} ({len(rows)}) +{len(plus)} / -{len(minus)}')
        report.extend('    + '+s for s in sorted(plus))
        report.extend('    - '+s for s in sorted(minus))
        if old:require(len(minus)<=max(3,len(old)//4) and len(plus)<=max(8,len(old)//2),'unexpected volume '+k)
    managed=prev.get('managed',{})
    manual=[x for x in files[3] if x not in managed]
    require(len(manual)>=45,'manual baseline missing')
    fixed=[(g,r) for i,rs in enumerate(files) for r in (manual if i==3 else rs) for g in [groups[i]]]
    auto={}
    review=[]
    for r in sorted(both | set(managed)):
        if r in managed and r not in files[3]:raise ValueError('manual deletion of managed rule')
        if r not in both:
            if r in meta or r in now['sukka']:auto[r]=None
            elif not managed[r] or (datetime.date.today()-datetime.date.fromisoformat(managed[r])).days<7:auto[r]=managed[r] or today
            else:log.append('- '+r)
            continue
        hits=[g for g,x in fixed if overlap(x,r)]
        if r in managed:
            require(not set(hits)-{'ai'},'new policy collision')
        elif hits or any(overlap(x,r) for x in auto):
            if set(hits)-{'ai'}:review.append(r)
            continue
        elif len(r.split(',')[1].split('.'))<2 or r.split(',')[1] in {'co.uk','com.cn','com.au','co.jp'}:continue
        else:log.append('+ '+r)
        auto[r]=None
    report+=['### Conflicts / review']+['    '+r for r in review]+['### Single source']+['    '+r for r in sorted(meta ^ set(now['sukka']))]+['### Published candidates']+['    '+x for x in log]
    summary='\n'.join(report)+'\n'
    print(summary)
    if os.getenv('GITHUB_STEP_SUMMARY'):P(os.environ['GITHUB_STEP_SUMMARY']).write_text(summary)
    require(len(log)<=12,'too many changes')
    files[3]=manual+sorted(auto)
    test(files)
    if '--apply' not in sys.argv:return
    P('ucr04.yaml').write_text('payload:\n'+''.join('- '+r+'\n' for r in files[3]))
    state.write_text(json.dumps({'managed':auto,'sources':now},indent=2,sort_keys=True)+'\n')
    if log:
        with open('changes.md','a') as f:f.write('## '+today+'\n\n'+'\n'.join('    '+s for s in log)+'\n\n')
if __name__=='__main__':run()

