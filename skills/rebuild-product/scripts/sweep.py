"""Locate changes in the orientation or visibility of two regions on a reviewed page."""
import argparse, json, os
from pathlib import Path
from probe import origin, sync_playwright

def scan(sample, start, end, step):
    widths=list(range(start,end,step))+[end]
    changes=[]
    def narrow(l,r):
        if sample(l)==sample(r): return
        if r-l==1:
            changes.append([l,sample(l),r,sample(r)])
            return
        mid=(l+r)//2
        narrow(l,mid)
        narrow(mid,r)
    for l,r in zip(widths,widths[1:]):narrow(l,r)
    return changes

def run(args):
    if not 240<=args.start<args.end<=3200 or not 16<=args.step<=500: raise ValueError('Invalid sweep bounds')
    dest=origin(args.url)
    allowed={dest,*map(origin,args.asset_origin)}
    samples={}
    blocked=[0]
    def route(r):
        q=r.request
        try: o=origin(q.url)
        except ValueError: o=None
        if q.method in ['GET','HEAD','OPTIONS'] and o in allowed and (not q.is_navigation_request() or o==dest):
            return r.continue_()
        blocked[0]+=1
        r.abort()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv('CHROME_PATH') or None)
        ctx=b.new_context(reduced_motion='reduce',service_workers='block',accept_downloads=False,locale='en-US',timezone_id='UTC')
        ctx.route('**/*',route)
        ctx.route_web_socket('**/*',lambda ws:ws.close())
        page=ctx.new_page()
        page.on('dialog',lambda d:d.dismiss())
        page.on('popup',lambda p:p.close())
        page.goto(args.url,wait_until='domcontentloaded',timeout=20000)
        page.evaluate('()=>document.fonts.ready')
        def sample(w):
            if w not in samples:
                page.set_viewport_size({'width':w,'height':900})
                page.wait_for_timeout(90)
                boxes=[]
                for key in [args.first,args.second]:
                    el=page.locator(key)
                    if el.count()>1: raise ValueError('Choose unique CSS selectors')
                    boxes.append(el.bounding_box() if el.count() and el.is_visible() else None)
                a,c=boxes
                if not a or not c: kind='hidden '+str([i+1 for i,x in enumerate(boxes) if not x])
                elif a['x']+a['width']<=c['x']+0.5: kind='left'
                elif c['x']+c['width']<=a['x']+0.5: kind='right'
                elif a['y']+a['height']<=c['y']+0.5: kind='above'
                elif c['y']+c['height']<=a['y']+0.5: kind='below'
                else: kind='overlap'
                samples[w]={'position':kind,'boxes':boxes,'overflow':page.evaluate('Math.max(0,document.documentElement.scrollWidth-innerWidth)')}
            return samples[w]['position']
        changes=scan(sample,args.start,args.end,args.step)
        b.close()
    result={'changes':changes,'samples':dict(sorted(samples.items())),'blocked':blocked[0]}
    with args.out.open('x') as f:json.dump(result,f,indent=1)
    print('Transitions',changes,'requests blocked',blocked[0])
    return int(not any(all(v['boxes']) for v in samples.values()))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('url')
    ap.add_argument('first',help='CSS selector')
    ap.add_argument('second',help='CSS selector')
    ap.add_argument('out',type=Path)
    for name,val in [('start',320),('end',1440),('step',80)]:ap.add_argument('--'+name,type=int,default=val)
    ap.add_argument('--asset-origin',action='append',default=[])
    raise SystemExit(run(ap.parse_args()))
