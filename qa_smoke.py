"""Smoke-test the interactive prototype with a real Firefox browser (stdlib only)."""
import json, os, subprocess, time, threading, http.server, urllib.request, urllib.error, socket
from pathlib import Path
from functools import partial

ROOT=Path(__file__).resolve().parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT)))
threading.Thread(target=server.serve_forever,daemon=True).start()
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
driver=subprocess.Popen(['geckodriver','--port',str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
BASE='http://127.0.0.1:'+str(port)
sid=None
def call(method,path,data=None):
    req=urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'},method=method)
    try:
        with urllib.request.urlopen(req,timeout=25) as r: return json.load(r)['value']
    except urllib.error.HTTPError as e: raise RuntimeError(e.read().decode())
def session(method,path,data=None): return call(method,'/session/'+sid+path,data)
def js(script,*args): return session('POST','/execute/sync',{'script':script,'args':args})
def click(action):
    assert js("let b=[...document.querySelectorAll('[data-action]')].find(x=>x.dataset.action===arguments[0] && x.getBoundingClientRect().width);if(!b)return false;b.click();return true",action),action
def text(): return js('return document.body.innerText')
def setval(id,val): js("let el=document.getElementById(arguments[0]);el.value=arguments[1];el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));",id,val)
def submit(id): js("document.getElementById(arguments[0]).requestSubmit()",id)
def check(phrase): assert phrase in text(),phrase
def screenshot(name):
    import base64
    out=ROOT/'qa';out.mkdir(exist_ok=True)
    (out/name).write_bytes(base64.b64decode(session('GET','/screenshot')))
try:
    for i in range(40):
        try: call('GET','/status');break
        except Exception:time.sleep(.15)
    v=call('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'firefox','moz:firefoxOptions':{'args':['-headless']}}}})
    sid=v['sessionId']
    session('POST','/window/rect',{'width':1440,'height':1000})
    session('POST','/url',{'url':f'http://127.0.0.1:{server.server_port}/'})
    check('มั่นใจขึ้น');click('start');check('ก่อนคลิก');click('next-onboard');check('เก็บหลักฐาน');click('next-onboard');check('เรียนรู้');click('next-onboard');check('ยินดีต้อนรับ');click('switch-auth');check('สร้างบัญชีทดลอง')
    setval('auth-name','QA Demo');setval('auth-email','qa@example.com');setval('auth-password','test123');setval('auth-confirm','test123');submit('auth-form');time.sleep(.3);check('QA Demo');screenshot('desktop-home.png')
    js("document.querySelector('[data-promo=\"1\"]').click()")
    time.sleep(.7)
    assert js("return document.querySelector('[data-promo=\"1\"]').getAttribute('aria-current')")=='true'
    js("document.querySelector('[data-promo=\"0\"]').click()")
    time.sleep(.7)
    assert js("return document.querySelector('[data-promo=\"0\"]').getAttribute('aria-current')")=='true'
    click('go:scan');click('share-in');setval('share-url','https://example.com');submit('share-form');check('LOW RISK');click('go:scan');click('example:1');check('SUSPICIOUS');click('go:scan');click('example:2');check('HIGH RISK');screenshot('desktop-result.png')
    click('save-result');setval('case-title','QA case');setval('ev-desc','Test incident');submit('evidence-form');time.sleep(.2);check('QA case');check('Test incident');click('report-case');check('ตรวจความครบถ้วน');click('generate-report');check('สรุปเหตุการณ์เบื้องต้น');check('QA case');screenshot('desktop-report.png')
    click('go:alerts');setval('alert-search','Phishing');check('ข้อความอ้าง');click('go:learn');click('lesson:l1');click('complete-lesson');click('go:learn');check('1 / 9');click('start-quiz')
    for answer in [1,2,0]:click('quiz-answer:'+str(answer));click('quiz-next')
    check('3 / 3');click('go:learn');click('start-sim');click('sim-answer:1');check('ถูกต้อง!');click('go:profile');check('QA Demo')
    session('POST','/refresh',{});check('QA Demo');click('go:evidence');check('QA case')
    # In-app back follows actual entry route, not a hard-coded destination.
    def back_to(route):
        click('back')
        for _ in range(30):
            if js('return location.hash')=='#'+route:break
            time.sleep(.07)
        assert js('return location.hash')=='#'+route,route
    click('go:home');click('go:alerts');back_to('home')
    click('lesson:l4');back_to('home')
    click('go:scan');click('example:2');click('save-result');back_to('result');check('HIGH RISK')
    back_to('scan');back_to('home')
    click('go:evidence')
    case_action=js("return document.querySelector('[data-action^=\"case:\"]').dataset.action")
    click(case_action);click('report-case');back_to('detail');check('QA case')
    click('go:profile');click('start');click('next-onboard');back_to('onboard');check('ก่อนคลิก');click('next-onboard');click('next-onboard');click('next-onboard');click('switch-auth')
    # registration toggles can begin from either previous auth mode
    if 'สร้างบัญชีทดลอง' in text():back_to('auth');check('ยินดีต้อนรับ')
    back_to('onboard');check('เรียนรู้');click('go:auth');click('demo')
    click('go:tracking');check('PARCEL INTELLIGENCE');check('บริษัทขนส่ง');screenshot('tracking-desktop-final.png')
    click('tracking-sample');check('กำลังนำส่ง');check('ประวัติการค้นหา');screenshot('tracking-sample-before.png')
    setval('tracking-number','NOT-A-REAL-TRACKING-NUMBER');submit('tracking-form');check('ไม่พบในข้อมูลตัวอย่าง')
    click('back');check('หน้าหลัก')
    print('PASS: tracking layout, sample shipment, tracking history and not-found state.')
    print('PASS: history-aware back, scan result restoration, report-to-case, onboarding and auth.')
    # Firefox headless has a minimum outer width; emulate mobile by using a narrower viewport if necessary.
    session('POST','/window/rect',{'width':390,'height':844})
    click('go:home');assert js("return getComputedStyle(document.querySelector('.bottomnav')).display")=='flex'
    click('go:tracking');screenshot('tracking-mobile-final.png');click('tracking-sample');check('รายละเอียดการจัดส่ง');check('กลับไปประวัติ');js("document.getElementById('tracking-result').scrollIntoView({behavior:'instant',block:'start'})");time.sleep(.15);screenshot('tracking-mobile-result-detail-final.png');click('tracking-close-result');assert js("return !document.getElementById('tracking-result')");click('tracking-history:0');check('รายละเอียดการจัดส่ง');click('tracking-close-result');click('go:home')
    session('POST','/window/rect',{'width':410,'height':780});click('go:tracking');screenshot('tracking-mobile-410-final.png');assert js("return document.documentElement.scrollWidth<=innerWidth+2")
    for p in ['home','scan','evidence','learn','profile','alerts','report','tracking']:
        if p in ['report','alerts']: click('go:home')
        if p=='tracking': js("location.hash='#tracking'")
        else: click('go:'+p)
        sizes=js("return [document.documentElement.scrollWidth,innerWidth]")
        assert sizes[0]<=sizes[1]+2,(p,sizes)
    click('go:home');screenshot('mobile-home.png');click('go:scan');click('example:2');screenshot('mobile-result.png')
    # Test precise narrow viewports inside a same-origin iframe.
    session('POST','/window/rect',{'width':1000,'height':1000})
    js("let f=document.createElement('iframe');f.id='qa-frame';f.style='position:fixed;top:0;left:0;height:844px;width:390px;z-index:9999;border:0';f.src=location.origin+'/#home';document.body.append(f)")
    time.sleep(.5)
    for width in [320,390,397]:
        js("document.getElementById('qa-frame').style.width=arguments[0]+'px'",width)
        for route in ['home','scan','evidence','learn','profile','alerts','report','add','tracking']:
            js("document.getElementById('qa-frame').contentWindow.location.hash=arguments[0]",route)
            time.sleep(.08)
            sizes=js("let w=document.getElementById('qa-frame').contentWindow;return [w.document.documentElement.scrollWidth,w.innerWidth]")
            assert sizes[0]<=sizes[1]+2,(width,route,sizes)
            count=js("let d=document.getElementById('qa-frame').contentDocument;return [...d.querySelectorAll('[data-action=\"back\"]')].filter(b=>b.getBoundingClientRect().width>0).length")
            assert count==(0 if route=='home' else 1),(width,route,count)

        js("document.getElementById('qa-frame').contentWindow.location.hash='scan'")
        time.sleep(.08)
        js("document.getElementById('qa-frame').contentDocument.querySelector('[data-action=\"example:2\"]').click()")
        time.sleep(.08)
        sizes=js("let w=document.getElementById('qa-frame').contentWindow;return [w.document.documentElement.scrollWidth,w.innerWidth]")
        assert sizes[0]<=sizes[1]+2,(width,'result',sizes)
    # Alert category feedback at the user's viewport.
    js("let f=document.getElementById('qa-frame');f.style.width='410px';f.style.height='780px';f.contentWindow.location.hash='alerts'")
    time.sleep(.25)
    def ai(script,*args):
        return js("let w=document.getElementById('qa-frame').contentWindow,d=w.document;"+script,*args)
    def ac(action):
        ai("[...d.querySelectorAll('[data-action]')].find(b=>b.dataset.action===arguments[0]).click()",action)
        time.sleep(.2)
    if ai("return !d.querySelector('.alert-reset').hidden"): ac('alert-reset')
    assert ai("return d.querySelectorAll('[data-alert-id]').length")==6
    for cat,ident in [('Phishing','a1'),('หลอกลงทุน','a3'),('ซื้อขายออนไลน์','a2'),('หลอกสมัครงาน','a4'),('หลอกตีสนิท','a5'),('ฉ้อโกงทางการเงิน','a6')]:
        ac('filter:'+cat)
        stats=ai("return {pressed:d.querySelector('.alert-category.active').getAttribute('aria-pressed'),ids:[...d.querySelectorAll('[data-alert-id]')].map(el=>el.dataset.alertId),heading:d.querySelector('#alert-summary h2').textContent,first:d.querySelector('.alert-result-head').getBoundingClientRect().bottom,nav:d.querySelector('.bottomnav').getBoundingClientRect().top}")
        assert stats['ids']==[ident] and stats['heading']==cat and stats['pressed']=='true' and stats['first']<stats['nav'],stats
    for cat,ident,lesson,title in [
        ('Phishing','a1','l4','ป้องกัน Phishing'),
        ('ซื้อขายออนไลน์','a2','l6','ซื้อขายออนไลน์อย่างปลอดภัย'),
        ('หลอกลงทุน','a3','l3','รู้ทันการหลอกลงทุน'),
        ('หลอกสมัครงาน','a4','l7','รู้ทันการหลอกสมัครงาน'),
        ('หลอกตีสนิท','a5','l8','ป้องกันภัยหลอกตีสนิท'),
        ('ฉ้อโกงทางการเงิน','a6','l9','รับมือการฉ้อโกงทางการเงิน')]:
        ac('filter:'+cat);ac('lesson:'+lesson)
        assert ai("return w.location.hash")=='#lesson'
        assert ai("return d.querySelector('main h1').textContent")==title
        assert ai("return d.querySelectorAll('.light-reader .row').length")==3
        ac('back')
        assert ai("return w.location.hash")=='#alerts'
        assert ai("return d.querySelector('#alert-summary h2').textContent")==cat
    print('PASS: all six prevention lessons and return to selected filter.')
    ac('filter:Phishing')
    assert ai("return d.querySelector('.alert-result-footer .btnrow').getBoundingClientRect().bottom<=d.querySelector('.bottomnav').getBoundingClientRect().top")
    screenshot('mobile-alert-filter-full.png')
    from PIL import Image
    Image.open(ROOT/'qa'/'mobile-alert-filter-full.png').crop((0,0,410,780)).save(ROOT/'qa'/'mobile-alert-filter.png')
    ai("d.querySelector('#alert-type-select').value='เบอร์โทร';d.querySelector('#alert-type-select').dispatchEvent(new Event('change',{bubbles:true}))")
    assert ai("return d.querySelectorAll('[data-alert-id]').length")==0
    ac('alert-reset')
    assert ai("return d.querySelectorAll('[data-alert-id]').length")==6
    ai("let e=d.querySelector('#alert-search');e.value='Phishing';e.dispatchEvent(new Event('input',{bubbles:true}))")
    assert ai("return d.querySelectorAll('[data-alert-id]').length")==1
    ac('alert-reset')
    print('PASS: all alert category filters, visible result, combined filter, search and reset.',stats)
    # The real mock login flow: empty, wrong, correct, registration and re-login.
    js("let f=document.getElementById('qa-frame');f.style.width='410px';f.style.height='780px';f.contentWindow.location.hash='splash'")
    time.sleep(.25)
    from PIL import Image
    def entry_shot(name):
        screenshot(name+'-full.png')
        Image.open(ROOT/'qa'/(name+'-full.png')).crop((0,0,410,780)).save(ROOT/'qa'/(name+'.png'))
    def inner(script,*args):
        return js("let w=document.getElementById('qa-frame').contentWindow,d=w.document;"+script,*args)
    def inner_click(action):
        inner("d.querySelector('[data-action=\"'+arguments[0]+'\"]').click()",action)
        time.sleep(.2)
    entry_shot('mobile-splash-v8')
    inner_click('start');entry_shot('mobile-onboard-v8')
    inner_click('go:auth')
    metrics=inner("return {width:w.innerWidth,height:w.innerHeight,scroll:d.documentElement.scrollHeight,guest:Math.round(d.querySelector('.entry-guest').getBoundingClientRect().bottom),submit:Math.round(d.querySelector('.entry-submit').getBoundingClientRect().bottom)}")
    assert metrics['guest']<=780,metrics
    entry_shot('mobile-auth-v8')
    inner("d.querySelector('#auth-form').requestSubmit()")
    assert inner("return w.location.hash==='#auth'&&!d.querySelector('#auth-error').hidden")
    inner_click('fill-demo')
    assert inner("return d.querySelector('#auth-email').value==='demo@example.com'&&d.querySelector('#auth-password').value==='123456'")
    inner_click('toggle-password')
    assert inner("return d.querySelector('#auth-password').type")== 'text'
    inner("d.querySelector('#auth-password').value='wrong123';d.querySelector('#auth-form').requestSubmit()")
    time.sleep(.2)
    assert inner("return w.location.hash==='#auth'&&d.querySelector('#auth-error').textContent.includes('ไม่ถูกต้อง')")
    inner_click('fill-demo');inner("d.querySelector('#auth-form').requestSubmit()");time.sleep(.25)
    assert inner("return w.location.hash")== '#home'
    inner("w.location.hash='auth'");time.sleep(.2);inner_click('auth-register');inner_click('fill-demo')
    inner("d.querySelector('#toast').classList.remove('show')")
    assert inner("return d.querySelector('.entry-guest').getBoundingClientRect().bottom")<=780
    entry_shot('mobile-register-v8')
    email=inner("return d.querySelector('#auth-email').value")
    inner("d.querySelector('#auth-confirm').value='mismatch';d.querySelector('#auth-form').requestSubmit()")
    assert inner("return d.querySelector('#auth-error').textContent.includes('ไม่ตรงกัน')")
    inner("d.querySelector('#auth-confirm').value='123456';d.querySelector('#auth-form').requestSubmit()");time.sleep(.35)
    assert inner("return w.location.hash")== '#home'
    inner("w.location.hash='auth'");time.sleep(.2);inner_click('auth-login')
    inner("d.querySelector('#auth-email').value=arguments[0];d.querySelector('#auth-password').value='123456';d.querySelector('#auth-form').requestSubmit()",email);time.sleep(.35)
    assert inner("return w.location.hash")== '#home'
    inner("w.location.hash='auth'");time.sleep(.2);inner_click('demo')
    assert inner("return w.location.hash")== '#home'
    print('PASS: empty/wrong login rejected, demo autofill, registration confirmation, local account re-login, guest entry.',metrics)
    # Measure the user's exact responsive viewport.
    js("let f=document.getElementById('qa-frame');f.style.width='397px';f.style.height='689px';f.contentWindow.location.hash='home'")
    time.sleep(.2)
    metrics=js("let w=document.getElementById('qa-frame').contentWindow,d=w.document;return Object.fromEntries(['.home-mast','.quick-section','.home-status','.home-alerts','.bottomnav'].map(k=>{let r=d.querySelector(k).getBoundingClientRect();return [k,[Math.round(r.top),Math.round(r.bottom)]]}))")
    assert metrics['.home-status'][1]<metrics['.bottomnav'][0],metrics
    assert metrics['.home-alerts'][0]<metrics['.bottomnav'][0],metrics
    print('397 x 689 first-screen layout:',metrics)
    print('PASS: carousel controls and slide indicator.')
    screenshot('mobile-397x689-full.png')
    from PIL import Image
    img=Image.open(ROOT/'qa'/'mobile-397x689-full.png');img.crop((0,0,397,689)).save(ROOT/'qa'/'mobile-397x689.png')
    print('PASS: 320px, 390px and 397px layout overflow checks (9 routes + high-risk result and tracking).')
    print('PASS: onboarding, mock auth, 3 risk levels, scan→save→case→report, alerts search, learning, quiz, simulator, profile, parcel tracking, persistence, mobile nav/overflow.')

    # Additional acceptance tests: account input, image evidence, report checklist,
    # export payload, profile settings and invalid URL.
    inner("w.location.hash='scan'");time.sleep(.2)
    inner_click('scan-mode:url')
    inner("d.querySelector('#scan-url').value='javascript:alert(1)';d.querySelector('#scan-form').requestSubmit()")
    assert inner("return w.location.hash==='#scan'&&d.querySelector('#toast').textContent.includes('URL')")
    inner_click('scan-mode:account')
    inner("let e=d.querySelector('#scan-account-kind');e.value='phone';e.dispatchEvent(new Event('change',{bubbles:true}))")
    inner("d.querySelector('#scan-url').value='abc';d.querySelector('#scan-form').requestSubmit()")
    assert inner("return w.location.hash==='#scan'&&d.querySelector('#toast').textContent.includes('เบอร์โทร')")
    inner("d.querySelector('#scan-url').value='0800000000';d.querySelector('#scan-form').requestSubmit()")
    assert inner("return w.location.hash==='#result'&&d.body.innerText.includes('ยังยืนยันความเสี่ยงไม่ได้')")
    inner_click('report-link')
    assert inner("return JSON.parse(w.localStorage.getItem('cyberguard-v1')).reported.some(r=>r.url==='0800000000')")
    inner_click('save-result')
    assert inner("return d.querySelector('#ev-type').value==='phone'&&d.querySelector('#ev-value').value==='0800000000'")
    inner("d.querySelector('#case-title').value='QA additional case';d.querySelector('#ev-desc').value='Phone test';d.querySelector('#evidence-form').requestSubmit()")
    time.sleep(.2);assert inner("return w.location.hash==='#detail'")
    inner_click('add-to-case')
    inner("d.querySelector('#ev-type').value='bank';d.querySelector('#ev-value').value='0000000000';d.querySelector('#ev-bank-name').value='QA sample';d.querySelector('#ev-date').value='2026-01-02T10:00';d.querySelector('#evidence-form').requestSubmit()")
    time.sleep(.2);inner_click('add-to-case')
    inner("d.querySelector('#ev-type').value='chat';d.querySelector('#ev-date').value='2026-01-01T09:00';let a=new w.DataTransfer();let b=w.atob('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a7ioAAAAASUVORK5CYII=');a.items.add(new w.File([Uint8Array.from(b,c=>c.charCodeAt(0))],'qa.png',{type:'image/png'}));d.querySelector('#ev-file').files=a.files;d.querySelector('#evidence-form').requestSubmit()")
    time.sleep(.3)
    assert inner("return w.location.hash==='#detail'&&!!d.querySelector('img.attachment')")
    assert inner("return [...d.querySelectorAll('.timeline .event')].length===3")
    inner("w.qaExports=[];w.URL.createObjectURL=(blob)=>{blob.text().then(t=>w.qaExports.push(t));return 'blob:qa-test'};w.HTMLAnchorElement.prototype.click=function(){}")
    inner_click('export-case');time.sleep(.1)
    assert inner("return w.qaExports[0].includes('QA additional case')&&w.qaExports[0].includes('qa.png')")
    inner_click('report-case')
    assert inner("return [...d.querySelectorAll('.row')].find(x=>x.textContent.includes('มีหลักฐานการโอนเงิน')).textContent.includes('ยังไม่มีข้อมูล')")
    inner_click('generate-report');inner_click('download-report');time.sleep(.1)
    assert inner("return w.qaExports[1].includes('QA additional case')&&w.qaExports[1].includes('qa.png')")
    inner("w.location.hash='profile'");time.sleep(.2)
    inner("d.querySelector('#profile-name').value='QA updated';d.querySelector('#profile-form').requestSubmit();d.querySelector('[data-setting=tips]').click()")
    assert inner("return JSON.parse(w.localStorage.getItem('cyberguard-v1')).name==='QA updated'&&JSON.parse(w.localStorage.getItem('cyberguard-v1')).settings.tips")
    print('PASS: invalid URL/phone, account scan and typed evidence, mock report, image upload, timeline, export payload, checklist, profile and preferences.')

    # Contextual header actions in a true mobile viewport.
    inner("w.location.hash='alerts'");time.sleep(.2)
    assert inner("return d.querySelector('.context-action').dataset.action")== 'header-section:notifications'
    assert inner("return ![...d.querySelectorAll('.topbar [data-action]')].some(e=>['go:alerts','go:profile'].includes(e.dataset.action))")
    inner_click('header-section:notifications')
    assert inner("return w.location.hash==='#profile'&&d.activeElement.id==='notifications'")
    inner_click('back');assert inner("return w.location.hash==='#alerts'")
    for route,action,target in [('scan','header-section:scan-history','scan-history'),('learn','header-section:learning-progress','learning-progress'),('report','header-section:report-checklist','report-checklist'),('evidence','new-evidence','')]:
        inner("w.location.hash=arguments[0]",route);time.sleep(.15)
        assert inner("return d.querySelector('.context-action').dataset.action")==action
        inner_click(action)
        assert inner("return "+("d.activeElement.id===arguments[0]" if target else "w.location.hash==='#add'"),target)
    for width in [320,410,768]:
        js("document.getElementById('qa-frame').style.width=arguments[0]+'px'",width)
        inner("w.location.hash='alerts'");time.sleep(.15)
        assert inner("let t=d.querySelector('.topbar');return w.getComputedStyle(t).position==='sticky'&&d.documentElement.scrollWidth<=w.innerWidth+2")
        inner("w.scrollTo(0,200)")
        assert inner("return d.querySelector('.topbar').getBoundingClientRect().top>=-1")
    print('PASS: contextual header actions, settings focus, back navigation, sticky header and layout at 320/410/768.')
    print('Viewport:',js('return [innerWidth,innerHeight]'))
finally:
    if sid:
        try:session('DELETE','')
        except Exception:pass
    try:
        driver.terminate()
        try:driver.wait(timeout=5)
        except subprocess.TimeoutExpired:driver.kill()
    except PermissionError:pass
    server.shutdown()
