"""Capture a reviewed path through an authorized web UI with a fresh context per viewport."""
import argparse, hashlib, json, os, re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

MEASURE = r"""el => {
 const s=getComputedStyle(el), b=el.getBoundingClientRect()
 const keys='display position flexDirection flexWrap justifyContent alignItems gridTemplateColumns gap padding margin backgroundColor color fontFamily fontSize fontWeight lineHeight letterSpacing textAlign border borderRadius boxShadow opacity transform transition animationName animationDuration animationTimingFunction'.split(' ')
 return {tag:el.tagName.toLowerCase(), box:[b.x+scrollX,b.y+scrollY,b.width,b.height].map(n=>+n.toFixed(2)),
 style:Object.fromEntries(keys.map(k=>[k,s[k]]))}
}"""
INVENTORY = """() => {
 const measure="""+MEASURE+"""
 const rows=[], tree=document.createTreeWalker(document.body, NodeFilter.SHOW_ELEMENT)
 for(let el=document.body,n=0;el && rows.length<350 && n<4000;el=tree.nextNode(),n++){
  const b=el.getBoundingClientRect()
  if(!b.width||!b.height||getComputedStyle(el).visibility!=='visible') continue
  rows.push({...measure(el),key:el.id?'#'+el.id:el.tagName.toLowerCase()+':'+n,
   label:(el.getAttribute('aria-label')||[...el.childNodes].filter(x=>x.nodeType===3).map(x=>x.textContent).join(' ')).trim().slice(0,80)})
 }
 return {rows, width:document.documentElement.scrollWidth, height:document.documentElement.scrollHeight,
  scroll:[scrollX,scrollY],overflow:Math.max(0,document.documentElement.scrollWidth-innerWidth)}
}"""
EVENTS = """() => {
 if(window.__rebuildMotion) return
 const log=window.__rebuildMotion=[]
 for(const type of ['animationstart','transitionrun']){
  document.addEventListener(type,e=>{
    if(log.length>=100) return
    const s=getComputedStyle(e.target), k=e.type==='transitionrun'?'transition':'animation'
    log.push([e.target.id||e.target.tagName,e.propertyName||e.animationName,s[k+'Duration'],s[k+'TimingFunction'],s[k+'Delay']])
  },true)
 }
}"""

def origin(url):
    u=urlsplit(url)
    if u.scheme not in ('http','https') or not u.hostname or u.username is not None:
        raise ValueError('Use a reviewed http(s) page without embedded credentials')
    return u.scheme,u.hostname,u.port or (443 if u.scheme=='https' else 80)

def target(page, spec):
    if isinstance(spec,str): return page.locator(spec)
    if 'role' in spec: return page.get_by_role(spec['role'],name=spec.get('name'),exact=True)
    if 'label' in spec: return page.get_by_label(spec['label'],exact=True)
    return page.get_by_text(spec['text'],exact=True)

def act(page, op, loc):
    kind,*args=op
    if kind=='reload': return page.reload(wait_until='domcontentloaded')
    if kind=='key': return page.keyboard.press(args[0])
    if kind=='scroll': return page.mouse.wheel(0,args[0])
    el=loc(args[0])
    if kind in ('click','hover','focus','check','uncheck','tap'): return getattr(el,kind)()
    if kind in ('fill','press','select_option'): return getattr(el,kind)(args[1])
    if kind=='dragTo': return el.drag_to(loc(args[1]))
    if kind=='drag':
        el.scroll_into_view_if_needed()
        b=el.bounding_box()
        for i,(x,y) in enumerate(args[1:3]):
            if not (0<=x<=1 and 0<=y<=1): raise ValueError('drag coordinates must be fractions')
            page.mouse.move(b['x']+b['width']*x,b['y']+b['height']*y,steps=14 if i else 1)
            if not i: page.mouse.down()
        return page.mouse.up()
    raise ValueError('Unknown action '+kind)

def assertion(el, rule):
    kind,*args=rule
    e=expect(el)
    methods={'text':e.to_have_text,'contains':e.to_contain_text,'value':e.to_have_value,
             'attr':e.to_have_attribute,'visible':e.to_be_visible,'hidden':e.to_be_hidden,
             'count':e.to_have_count,'focused':e.to_be_focused,'enabled':e.to_be_enabled,
             'disabled':e.to_be_disabled,'checked':e.to_be_checked,'name':e.to_have_accessible_name}
    methods[kind](*args,timeout=1800)

def validate(plan):
    if plan.get('targets') is None: plan['targets']={}
    allowed={'title','views','targets','steps','settle','reduced'}
    if set(plan)-allowed: raise ValueError('Unknown plan keys '+str(set(plan)-allowed))
    if not 1<=len(plan['views'])<=12 or not 1<=len(plan['steps'])<=60: raise ValueError('Invalid matrix size')
    for wh in plan['views']:
        if len(wh)!=2 or any(type(n)!=int or not 200<=n<=4096 for n in wh): raise ValueError('Invalid viewport')
    if len(set(map(tuple,plan['views'])))!=len(plan['views']):raise ValueError('Duplicate viewport')
    if len({s['name'] for s in plan['steps']})!=len(plan['steps']): raise ValueError('Use unique step names')
    for s in plan['steps']:
        if set(s)-{'name','do','check','track','settle'}: raise ValueError('Unknown step keys')
        if not 0<=s.get('settle',plan.get('settle',220))<=10000: raise ValueError('Invalid settle')
        for check in s.get('check',[]):
            if check[0] not in plan['targets']: raise ValueError('Unknown check target '+check[0])

def run(args):
    plan=json.loads(args.plan.read_text())
    validate(plan)
    mapping=plan.get('targets',{}).copy()
    if args.map:
        override=json.loads(args.map.read_text())
        if set(override)-set(mapping): raise ValueError('Unknown selector override')
        mapping.update(override)
    allowed={origin(url) for url in [args.url,*args.asset_origin]}
    main=origin(args.url)
    if args.local_writes and main[1] not in ('localhost','127.0.0.1','::1'):
        raise ValueError('Use an isolated loopback fixture for writes')
    args.out.mkdir(parents=True,exist_ok=False)
    data={'format':1,'plan':plan,'cases':[],'blocked':0}
    def route(r):
        req=r.request
        try: dest=origin(req.url)
        except ValueError: dest=None
        read=req.method in ['GET','HEAD','OPTIONS']
        if dest in allowed and (read or (args.local_writes and dest==main)) and (not req.is_navigation_request() or dest==main):
            return r.continue_()
        data['blocked']+=1
        return r.abort()
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv('CHROME_PATH') or None)
        data['browser']=b.version
        for w,h in plan['views']:
            ctx=b.new_context(viewport={'width':w,'height':h},has_touch=True,device_scale_factor=1,
                service_workers='block',accept_downloads=False,timezone_id='UTC',locale='en-US',
                color_scheme='light',reduced_motion='reduce' if plan.get('reduced') else 'no-preference')
            ctx.route('**/*',route)
            ctx.route_web_socket('**/*',lambda ws:ws.close())
            ctx.add_init_script('('+EVENTS+')()')
            page=ctx.new_page()
            page.set_default_timeout(4500)
            page.on('popup',lambda popup:popup.close())
            page.on('dialog',lambda d:d.dismiss())
            errors=[]
            page.on('pageerror',lambda e:errors.append(type(e).__name__))
            loc=lambda k:target(page,mapping[k])
            broken=False
            for i,s in enumerate(plan['steps']):
                label=f'{w}x{h}-{i:02d}'
                row={'id':label,'name':s['name'],'checks':[],'boxes':{},'errors':[]}
                data['cases'].append(row)
                if broken:
                    row['error']='Blocked by earlier action'
                    continue
                try:
                    if not i: page.goto(args.url,wait_until='domcontentloaded',timeout=20000)
                    page.evaluate(EVENTS)
                    if i: page.evaluate('window.__rebuildMotion.length=0')
                    for action in s.get('do',[]): act(page,action,loc)
                    page.evaluate(EVENTS)
                    page.evaluate('()=>Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,3000))])')
                    page.wait_for_timeout(s.get('settle',plan.get('settle',220)))
                    for rule in s.get('check',[]):
                        try: assertion(loc(rule[0]),rule[1:]); problem=''
                        except AssertionError as e: problem=str(e).split('Call log:')[0][:300]
                        row['checks'].append({'rule':rule,'error':problem})
                    for k in s.get('track',list(mapping)):
                        el=loc(k)
                        if el.count()==1 and el.is_visible(): row['boxes'][k]=el.evaluate(MEASURE)
                    if page.locator('input[type=password]').count(): raise ValueError('Use a sanitized fixture without password fields')
                    inv=page.evaluate(INVENTORY)
                    row.update({k:inv[k] for k in ('height','width','scroll','overflow')})
                    row['motion']=page.evaluate('window.__rebuildMotion')
                    row['aria']=page.locator('body').aria_snapshot()[:24000]
                    (args.out/(label+'.json')).write_text(json.dumps(inv,indent=1,ensure_ascii=False))
                    if max(w,row['width'])*max(h,row['height'])>14000000: raise ValueError('Bound the page before full-page capture')
                    shot=page.screenshot(path=args.out/(label+'.png'),full_page=True,animations='disabled',caret='hide')
                    row['sha256']=hashlib.sha256(shot).hexdigest()
                    row['errors']=errors[:]
                    errors.clear()
                except Exception as e:
                    row['error']=str(e).split('Call log:')[0][:280]
                    broken=True
                print(label,s['name'],row.get('error',''),*[x['error'] for x in row['checks'] if x['error']],flush=True)
            ctx.close()
        b.close()
    (args.out/'run.json').write_text(json.dumps(data,indent=1,ensure_ascii=False))
    print('Blocked requests:',data['blocked'])
    return int(any(r.get('error') or r['errors'] or any(c['error'] for c in r['checks']) for r in data['cases']))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('url')
    ap.add_argument('plan',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--map',type=Path)
    ap.add_argument('--asset-origin',action='append',default=[])
    ap.add_argument('--local-writes',action='store_true')
    raise SystemExit(run(ap.parse_args()))
