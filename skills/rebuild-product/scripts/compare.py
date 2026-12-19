"""Compare matched browser runs or a pair of static images. No network or model required."""
from pathlib import Path
import argparse, base64, hashlib, io, json, re
import numpy as np
from PIL import Image, ImageOps

def read_image(f, expected=None):
    raw=f.read_bytes()
    if expected and hashlib.sha256(raw).hexdigest()!=expected: raise ValueError('Changed screenshot '+f.name)
    im=Image.open(io.BytesIO(raw))
    if im.width*im.height>15000000: raise ValueError('Image larger than 15 megapixels')
    im=ImageOps.exif_transpose(im).convert('RGBA')
    return Image.alpha_composite(Image.new('RGBA',im.size,'white'),im).convert('RGB')

def encoded(im):
    buf=io.BytesIO()
    im.save(buf,'PNG')
    return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()

def pixels(a,b,tolerance):
    w,h=max(a.width,b.width),max(a.height,b.height)
    if w*h>18000000: raise ValueError('Comparison bounds too large')
    aa,bb=[Image.new('RGB',(w,h),'#e2e7ef') for _ in range(2)]
    aa.paste(a); bb.paste(b)
    delta=np.zeros((h,w),dtype=np.uint8)
    for i in range(0,h,512):
        box=(0,i,w,min(i+512,h))
        diff=np.asarray(aa.crop(box),dtype='int16')-np.asarray(bb.crop(box))
        delta[i:i+512]=np.abs(diff).max(axis=2)
    delta[min(a.height,b.height):,:]=255
    delta[:,min(a.width,b.width):]=255
    mask=delta>tolerance
    # Rank local 64px tiles independently of the global average.
    tiles=[]
    for y in range(0,h,64):
        for x in range(0,w,64):
            n=int(mask[y:y+64,x:x+64].sum())
            if n: tiles.append([n,x,y])
    heat=Image.blend(aa.convert('L').convert('RGB'),Image.new('RGB',(w,h),'white'),.72)
    heat.paste('#df2557',mask=Image.fromarray(mask.astype('uint8')*255))
    return {'width':w,'height':h,'refSize':a.size,'newSize':b.size,'pixels':int(mask.sum()),
            'changed':round(100*int(mask.sum())/(w*h),6),'hot':sorted(tiles,reverse=True)[:5]},[aa,bb,heat]

def load_run(d):
    m=json.loads((d/'run.json').read_text())
    if m.get('format')!=1: raise ValueError('Unrecognized capture format')
    want=[f'{w}x{h}-{i:02d}' for w,h in m['plan']['views'] for i in range(len(m['plan']['steps']))]
    if [r['id'] for r in m['cases']]!=want or not want: raise ValueError('Incomplete or reordered run')
    for n,r in enumerate(m['cases']):
        if not re.fullmatch(r'[0-9]+x[0-9]+-[0-9]+',r['id']): raise ValueError('Invalid case id')
        s=m['plan']['steps'][n%len(m['plan']['steps'])]
        if not r.get('error') and (not r.get('sha256') or r['name']!=s['name'] or
           [c['rule'] for c in r['checks']]!=s.get('check',[])): raise ValueError('Missing checks or evidence')
    return m

def layout(a,b):
    drift=[]
    for k in sorted(a.keys()|b.keys()):
        if k not in a or k not in b:
            drift.append([k,None,'missing in '+('build' if k not in b else 'reference')])
            continue
        v=[round(y-x,2) for x,y in zip(a[k]['box'],b[k]['box'])]
        styles=[j for j,x in a[k]['style'].items() if b[k]['style'].get(j)!=x]
        if any(v) or styles:
            detail=' / '.join(f'{x:+g}' for x in v)
            if styles: detail+=' · '+', '.join(styles)
            drift.append([k,max(map(abs,v)),detail])
    return sorted(drift,key=lambda d: -1e9 if d[1] is None else -d[1])

def compare(args):
    a,b,out=args.reference,args.build,args.output
    static=a.is_file() and b.is_file()
    if static:
        left=right={'plan':{'title':'Image comparison','steps':[{}]},'cases':[{'name':'Still image','id':'image'}]}
    else:
        left,right=map(load_run,[a,b])
        if left['plan']!=right['plan']: raise ValueError('Use identical plans. Remap locators with --map')
    plan=left['plan']
    data={'title':plan.get('title','Product review'),'cases':[],'tolerance':args.tolerance,'limit':args.limit,
          'warnings':[],'passed':0,'checks':0,'failed':0,'total':len(left['cases'])}
    if static: data['warnings'].append('Still images only. Behavior was not exercised.')
    elif left['browser']!=right['browser']: data['warnings'].append('Browser versions differ.')
    for name,r in [('Reference',left),('Build',right)]:
        if r.get('blocked'): data['warnings'].append(f"{name} blocked {r['blocked']} requests. Review missing dependencies.")
    out.mkdir(parents=True,exist_ok=False)
    media=[]
    for n,(x,y) in enumerate(zip(left['cases'],right['cases'])):
        k=x['id']
        step=plan['steps'][n%len(plan['steps'])]
        item={'name':x['name'],'id':k,'issues':[],'checks':[],'drift':[]}
        data['cases'].append(item)
        for side,r in [('Reference',x),('Build',y)]:
            if r.get('error'): item['issues'].append(side+' · '+r['error'])
            if r.get('errors'): item['issues'].append(side+' · uncaught page error')
            if r.get('overflow'): item['issues'].append(side+' · horizontal overflow '+str(r['overflow'])+'px')
        for i,rule in enumerate(step.get('check',[])):
            problems=[]
            for side,r in [('Reference',x),('Build',y)]:
                err='blocked' if r.get('error') else r['checks'][i]['error']
                if err: problems.append(side+' · '+err)
            item['checks'].append([' '.join(map(str,rule)),problems])
            data['checks']+=1
            data['passed']+=int(not problems)
        if x.get('error') or y.get('error'):
            media.append([])
        else:
            if not static:
                item['tracked']=len(x['boxes'])+len(y['boxes'])
                item['drift']=layout(x['boxes'],y['boxes'])
                item['ariaSame']=x['aria']==y['aria']
                item['motion']=[x['motion'],y['motion']]
                if any(row[1] is None for row in item['drift']): item['issues'].append('A tracked element is missing')
            try:
                im1,im2=[read_image(p if static else p/(k+'.png'),row.get('sha256')) for p,row in [(a,x),(b,y)]]
                stats,ims=pixels(im1,im2,args.tolerance)
                item.update(stats)
                if im1.size!=im2.size: item['issues'].append('Different canvas sizes')
                if item['pixels']*100>args.limit*item['width']*item['height']: item['issues'].append('Pixel budget exceeded')
                ims[-1].save(out/(k+'-diff.png'))
                media.append([encoded(im) for im in ims])
            except (OSError,ValueError) as err:
                item['issues'].append('Image unavailable · '+str(err))
                media.append([])
        item['failed']=bool(item['issues'] or any(errors for _,errors in item['checks']))
        data['failed']+=int(item['failed'])
    (out/'metrics.json').write_text(json.dumps(data,indent=1,ensure_ascii=False))
    data['media']=media
    html=Path(__file__).with_name('report.html').read_text()
    (out/'report.html').write_text(html.replace('/*REPORT_DATA*/',json.dumps(data).replace('<',r'\u003c')))
    print({k:v for k,v in data.items() if k not in ('media','cases')})
    return int(bool(data['failed']))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ['reference','build','output']: ap.add_argument(key,type=Path)
    ap.add_argument('--tolerance',type=int,default=8,help='Maximum per-channel RGB difference to ignore')
    ap.add_argument('--limit',type=float,default=1,help='Allowed percentage of changed pixels per state')
    args=ap.parse_args()
    if not 0<=args.limit<=100 or not 0<=args.tolerance<255: ap.error('Invalid thresholds')
    raise SystemExit(compare(args))
