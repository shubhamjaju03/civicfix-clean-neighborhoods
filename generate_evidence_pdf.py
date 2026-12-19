"""Generate public evidence and, with an explicit project log, a local submission copy.
Run tests/browser_smoke.py first for screenshots. Python dependencies: reportlab, Pillow, pypdf.
"""
import csv
import io
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

base = Path(__file__).resolve().parent
assets = base / 'tmp/pdfs'
output = base / 'output/pdf'
output.mkdir(parents=True, exist_ok=True)
project = 'CivicFix'
repo = 'https://github.com/shubhamjaju03/civicfix-clean-neighborhoods'
live = 'https://civicfix-clean-neighborhoods.nivora-ledger-shubham.workers.dev'
deployment = '496c65c8-9f5c-4d8b-9656-b56b4d2a3980'
revision = '78ad3c0'
ist = timezone(timedelta(hours=5, minutes=30))
gitlog = subprocess.check_output(['git','log','--reverse','--format=%h|%aI|%s',revision], cwd=base).decode('utf8')
commits = [row.split('|',2) for row in gitlog.splitlines()]
topics = [
'Choose a challenge idea','Focus on CivicFix','React and Python stack','Explore scope','Set a 48-hour target',
'Agree on scope','Define citizen workflows','Maps and demo integrations','Guest reporting','INR rewards','Prototype the wallet',
'Identify staged dumping','Introduce verification','Fair-use policy','Review image authenticity','Local witness survey',
'Volunteer field visits','Add directions','Live camera capture','Map operational roles','Test the lifecycle',
'Review remaining gaps','Plan operations screens','Clean-city strategy','Ward scores and usability','Submission materials',
'English copy','English branding','Cloudflare release','Prepare Git history','Publish the repository',
'Fix launch and sign-in','Sync the repository','Sessions and routing','Repair category links',
'Check the whole site','Initial evidence draft','Redesign, test and document','Final release checks and pack']
caps = ['Understand','Understand','Plan','Plan','Plan','Plan','Build','Build','Plan','Plan','Build','Review','Build','Review','Review','Plan','Build','Build','Build','Plan','Test','Review','Build','Understand','Build','Document','Document','Document','Ship','Ship','Ship','Build','Ship','Build','Review','Test','Document','Automate']
caps.append('Document')
fields = ['input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens','total_tokens']

def timestamp(s):
    return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(ist)

def redact(s):
    s = re.sub(r'https://accounts\.google\.com/\S+', '[account link removed]',s)
    s = re.sub(r'https://docs\.google\.com/forms/\S+', '[form link removed]',s)
    s = re.sub(r'[\w.%+-]+@[\w.-]+\.[a-zA-Z]{2,}', '[email removed]',s)
    s = re.sub(r'(?i)\b(?:resident|admin|volunteer|officer|manager|finance|moderator|auditor)123\b','[demo password removed]',s)
    s = re.sub(r'(?i)C:[\\/]+Users[\\/]+.*?Gfg(?:%20| )project[\\/]+', '',s)
    s = re.sub(r'(?i)C:[\\/]Users[\\/][^\n)]*','[local path removed]',s)
    s = re.sub(r'(?<!\d)₹?500(?!\d)','[limit removed]',s)
    s = re.sub(r'\b\d{10}\b','[phone removed]',s)
    return s.strip()

def summarize(log):
    turns, calls, messages = [], [], []
    response_ids = set()
    last = None
    for line in log.open(encoding='utf8'):
        if not line.strip():
            continue
        row = json.loads(line)
        p = row['payload']
        kind = row['type']
        if kind not in ('event_msg','response_item','turn_context','token_usage_record'):
            continue
        when = timestamp(row['timestamp'])
        typ = p.get('type')
        if kind == 'event_msg' and typ == 'task_started':
            t = dict(start=when,id=p['turn_id'],n=len(turns)+1,events=[],usage=Counter(),tools=Counter(),
                     calls=0,model='unreported',effort='unreported',state='open',duration=None)
            turns.append(t)
        if not turns:
            continue
        if kind == 'turn_context':
            t.update(model=p.get('model','unreported'),effort=p.get('effort','unreported'))
        if kind == 'event_msg' and typ in ('task_complete','turn_aborted'):
            t.update(state='closed' if typ=='task_complete' else 'stopped',duration=p.get('duration_ms'),end=when)
        if kind == 'response_item' and typ in ('custom_tool_call','function_call'):
            t['tools'][p.get('name','other')]+=1
        if kind == 'response_item' and typ=='message' and p.get('role') in ('user','assistant'):
            text = '\n'.join(x.get('text','') if x['type']!='input_image' else '[Screenshot attached in chat]' for x in p['content'])
            if text.startswith(('<environment_context>', '<turn_aborted>', '# AGENTS.md instructions for ')):
                continue
            text = redact(re.sub(r'</?image\b[^>]*>','',text))
            speaker = 'User' if p['role']=='user' else 'Codex reply' if p.get('phase')=='final_answer' else 'Codex update'
            if text.startswith('::browser-complete'):
                speaker = 'Browser status'
                text = text.split('"')[1]
            msg=(t['n'],when,speaker,text)
            t['events'].append(msg)
            messages.append(msg)
        if kind == 'token_usage_record':
            assert p['turn_id']==t['id'] and p['response_id'] not in response_ids
            response_ids.add(p['response_id'])
            t['calls']+=1
            t['model']=p['model']
            usage={k:p['usage'][k] for k in fields}
            assert usage['input_tokens']+usage['output_tokens']==usage['total_tokens']
            t['usage'].update(usage)
            calls.append([t['n'],t['calls'],when.isoformat(timespec='milliseconds'),p['model'],t['effort'],*usage.values()])
            last = p['thread_token_usage']
        cutoff=when
    assert len(turns)==len(topics)
    usage=sum((t['usage'] for t in turns),Counter())
    assert all(last[k]==usage[k] for k in fields)
    return turns,calls,messages,usage,cutoff

def duration(t):
    if t['duration'] is None:
        return t['state']
    seconds=round(t['duration']/1000)
    return f'{seconds//60}m {seconds%60:02}s'

def write_csv(name,rows):
    buffer=io.StringIO(newline='')
    csv.writer(buffer).writerows(rows)
    files[name]=buffer.getvalue().encode('utf-8-sig')

def logs():
    write_csv('Model_calls.csv',[['turn','call_in_turn','recorded_at_IST','model','effort',*fields],*calls])
    write_csv('Turn_ledger.csv',[['turn','topic','stage','start_IST','end_IST','state','completed_duration_ms','model','effort',
                                 'messages','model_calls','tool_calls',*fields]]+
       [[t['n'],topics[j],caps[j],t['start'].isoformat(),t['end'].isoformat() if 'end' in t else '',t['state'],
         t['duration'],t['model'],t['effort'],len(t['events']),t['calls'],t['tools'].total(),*[t['usage'][k] for k in fields]]
        for j,t in enumerate(turns)])
    transcript = ['CivicFix | Project conversation | '+cutoff.isoformat(timespec='seconds'),
       'Original message text. Email addresses, local paths, account links, passwords and the reward limit are masked.',
       'The screenshot is marked in the conversation. Tool output and private instructions are excluded.']
    for n,when,who,body in messages:
        transcript.extend(['',f'Turn {n:02} | {when.isoformat(timespec="milliseconds")} | {who}',body])
    files['Conversation.txt']='\n'.join(transcript).encode('utf-8')
    for name,data in files.items():
        (output/name).write_bytes(data)
    assert not re.search(rb'(?i)C:[\\/]Users|@civicfix\.demo|@gmail\.com|(?:admin|volunteer|resident|officer)123|ghp_|sk-proj-',files['Conversation.txt'])

W,H=A4
margin=40
width=W-2*margin
ink='#143831'
green='#05654e'
muted='#435e59'
pale='#e4f4ec'
line='#dbe8e2'
white='#ffffff'
fonts=Path('C:/Windows/Fonts')
if not fonts.exists():
    fonts=Path('/usr/share/fonts/truetype/dejavu')
for name,windows,other in [('Body','segoeui.ttf','DejaVuSans.ttf'),('Bold','segoeuib.ttf','DejaVuSans-Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(fonts/(windows if (fonts/windows).exists() else other))))

def text(x,y,txt,size=10,font='Body',color=ink,right=False):
    c.setFont(font,size)
    c.setFillColor(HexColor(color))
    txt=str(txt)
    length=pdfmetrics.stringWidth(txt,font,size)
    assert x+(-length if right else length) >= 8 and (right or x+length<W-8) and y<H-10,(x,y,txt)
    (c.drawRightString if right else c.drawString)(x,H-y,txt)

def box(x,y,w,h,color=pale,r=9):
    c.setFillColor(HexColor(color))
    c.roundRect(x,H-y-h,w,h,r,stroke=0,fill=1)

def wrap(value,w,size,font='Body'):
    result=[]
    for s in value.splitlines():
        if not s.strip():
            result.append('')
            continue
        buf=''
        for word in s.split():
            if buf and pdfmetrics.stringWidth(buf+' '+word,font,size)>w:
                result.append(buf)
                buf=''
            while pdfmetrics.stringWidth(word,font,size)>w:
                i=1
                while pdfmetrics.stringWidth(word[:i+1],font,size)<=w:
                    i+=1
                result.append(word[:i])
                word=word[i:]
            buf=(buf+' '+word).strip()
        result.append(buf)
    return result

def para(x,y,txt,w=width,size=11,leading=16,color=muted,font='Body'):
    for s in wrap(txt,w,size,font):
        text(x,y,s,size,font,color)
        y+=leading
    return y

def link(x,y,s,url,size=10):
    text(x,y,s,size,'Bold',green)
    c.linkURL(url,(x,H-y-3,x+pdfmetrics.stringWidth(s,'Bold',size),H-y+size),relative=0,thickness=0)

def pic(name,x,y,w):
    image=ImageReader(str(assets/(name+'.png')))
    a,b=image.getSize()
    height=w*b/a
    c.drawImage(image,x,H-y-height,w,height)
    return y+height

def page(section,title=''):
    global number
    if number:
        c.showPage()
    number+=1
    text(40,38,'CivicFix',15,'Bold',green)
    text(W-40,36,section.upper(),9,'Bold',muted,True)
    box(40,50,width,1,line,0)
    box(40,799,width,1,line,0)
    text(40,819,'BUILD WITH CODEX     /     SHUBHAM JAJU     /     19 DEC 2026',8,'Bold',muted)
    text(W-40,819,f'{number:02}',9,'Bold',green,True)
    if title:
        text(40,90,title,23,'Bold')
        c.bookmarkPage('page'+str(number))
        c.addOutlineEntry(title,'page'+str(number))

def section(x,y,w,heading,body,size=10.8):
    text(x,y,heading,13,'Bold',green)
    return para(x,y+19,body,w,size,15)

def main_pages():
    page('Codex evidence pack   /   Challenge submission' if private else 'Public project record')
    text(40,91,'Clean Neighborhoods, Better Cities',27,'Bold')
    para(40,120,'A resident spots an open manhole. How can a volunteer verify the hazard, a city officer track the repair and neighbors see the outcome?',width,13,18,ink)
    pic('cover',40,162,width)
    text(40,560,'Shubham Jaju',15,'Bold')
    text(W-40,560,'React   /   Flask   /   SQLite   /   Cloudflare Workers',10,'Bold',green,True)
    para(40,587,'CivicFix is a mobile-first demonstration for a fictional neighborhood. The public site uses sample reports. Visitors can try a complete repair workflow in one browser without sending personal information to a city team.')
    box(40,646,width,92)
    text(54,668,'LIVE PROJECT   /   CLOUDFLARE',8.5,'Bold',green)
    link(54,685,live,live,10)
    text(54,709,'SOURCE CODE   /   GITHUB',8.5,'Bold',green)
    link(54,726,repo,repo,10)
    text(40,768,'Evidence covers the eight challenge stages, release tests and source history.',10,'Body',muted)
    if private:
        text(40,784,'Model usage starts on page 6. The conversation starts on page 9.',10,'Bold',green)
    page('Lifecycle   /   01 to 08','How the idea became a working demo')
    items=[
      ('Understand','The builder raised a practical concern. Could someone create a mess to earn points? That question shaped the decision to delay eligibility until a repair is verified and closed.','Conversation turns 01, 09 to 16'),
      ('Plan','The builder chose React and a Python-first backend. Codex separated account-free reporting from staff work, defined four report states and scoped the public release to fictional data.','Turns 02 to 08 and 20 to 25'),
      ('Build','Codex implemented the board, map, camera and GPS controls, SQLite records and API routes. The hosted version isolates practice changes in each browser.','frontend/src/Pages.jsx   /   backend/app.py   /   cloudflare_worker.js'),
      ('Test','Codex ran Flask and JavaScript tests, built the client and exercised the local preview and the deployed Cloudflare site in Chromium. One test followed a volunteer and an officer through the same case.','tests/test_api.py   /   tests/scenario.test.mjs   /   tests/browser_smoke.py'),
      ('Review','A missing React entry point, broken deep links and empty categories led to fixes. A second review removed private fields from public issue responses and restricted the older status endpoint.','Commits e3fbca9, 22c9d6b, f467989 and cbd4c25'),
      ('Document','README.md contains a short presentation walkthrough, setup commands and the demo boundaries. AGENTS.md explains repository structure and privacy expectations.','README.md   /   AGENTS.md   /   this evidence pack'),
      ('Ship','Codex deployed the client and demo API to Cloudflare Workers. A live check caught sample dates initialized in 1969. Moving initialization into the first request restored the correct priority.','wrangler.jsonc   /   cloudflare_worker.js   /   release 78ad3c0'),
      ('Automate','A GitHub Actions workflow defines checks for pushes and pull requests. Flask calculates deadlines and scores and queues a weekly summary while its local process runs.',' .github/workflows/check.yml   /   backend/app.py')]
    for n,(stage,body,source) in enumerate(items):
        y=124+83*n
        box(40,y-13,31,30,pale,8)
        text(49,y+6,f'{n+1:02}',11,'Bold',green)
        text(83,y,stage,13,'Bold')
        end=para(83,y+17,body,470,10.1,13)
        assert end<=y+57
        text(83,y+60,source,8.5,'Bold',green)
    page('Walkthrough   /   Citizen to officer','Follow one repair from start to finish')
    para(40,116,'Use a fresh browser or select Reset demo. Stay in the same browser as you switch roles. The sign-in page lists the sample accounts.',width,11,16)
    pic('phone',40,165,166)
    steps=[
        ('01   Find the hazard','Open Safety and select “Open manhole near the crossing” (CF-0003). The report has five confirmations and severity 5.'),
        ('02   Explain the score','Severity contributes 50 and the confirmations add 25. The initial score is 75. Each day adds one point up to 30.'),
        ('03   Record a field visit','Sign in as the volunteer, open CF-0003, simulate GPS check-in, select four witnesses and record that the issue was pre-existing.'),
        ('04   Close the repair','Sign out and return as the officer. Open the same case. Enter a reason to start work and another to mark it resolved.'),
        ('05   Inspect the result','The timeline shows four stages. A resolved pre-existing report with five confirmations has 40 eligible points. The wallet uses a separate sample balance.')]
    for n,(head,body) in enumerate(steps):
        y=179+80*n
        end=section(229,y,325,head,body,10.1)
        assert end<y+82
    box(40,589,width,160,'#f0f6f3')
    text(56,614,'What happens to the data?',14,'Bold',green)
    para(56,638,'The hosted report form can fill a fictional sample. The board stores practice text and substitutes sample coordinates. It excludes the reporter name, phone, exact device coordinates and camera file from the saved report.',width-32,10.8,15)
    para(56,696,'For a second demonstration, open Riverfront in Mission control. Its six example cleanliness scores decline from 74 to 66. The recurring market waste example suggests a covered bin and an evening pickup.',width-32,10.8,15)
    link(40,779,'Open the safety queue',live+'/issues/safety')
    link(231,779,'Visit mission control',live+'/mission-control')
    page('Test and review   /   Evidence','What the release checks covered')
    sections=[
      ('07','Python API checks','Health, invalid categories, creation and confirmation, duplicate suggestions and CSV, the role workflow, public data filtering and status permissions, category filters and PDF output.','python -m pytest -q'),
      ('03','JavaScript checks','Role transitions and points, nearby issues and repeated votes, spreadsheet output and isolation between Worker requests.','node --test tests/scenario.test.mjs'),
      ('02','Browser runs','The production preview and public Cloudflare deployment passed. The script exercised six categories, nine markers, seven sign-ins, history navigation, comments, offline draft reload, wallet review, closure and CSV.','python tests/browser_smoke.py   /   repeated with the Cloudflare URL'),
      ('05','Viewport widths','Chromium checked the board at 320, 390, 768, 1024 and 1440 pixels. Screenshot review caught an illustration overlapping text. The final layout reserves space for both.','frontend/src/styles.css   /   tests/browser_smoke.py')]
    for j,(n,head,body,proof) in enumerate(sections):
        y=126+j*91
        text(40,y+13,n,24,'Bold',green)
        text(100,y,head,13,'Bold')
        end=para(100,y+17,body,452,10.2,13.5)
        assert end<=y+60
        text(100,y+64,proof,9,'Bold',green)
    box(40,481,width,1,line,0)
    section(40,509,width,'Cloudflare presentation','The public build uses a Worker and browser storage. The role switch demonstrates the intended flow. Sample credentials are public and the client can be reset. City metrics are illustrative. Browser checks skipped external map tiles and used simulated GPS. They did not test a physical camera or a real field visit.')
    section(40,606,width,'Local Python implementation','Flask handles sessions, role checks, duplicate screening, report receipts and a SQLite audit trail. A vote is limited by browser session. The witness form records a count and finding. Neither mechanism independently proves a person’s identity or location.')
    section(40,699,width,'Scope of the evidence','The build and local test commands passed. The CI workflow is included as source. Delivery providers, payouts and automated image classification remain demonstrations. This release has no production security certification.')
    page('Ship   /   Version history','From first commit to live release')
    para(40,115,'Git author timestamps on 19 December 2026 in India Standard Time (UTC+05:30). Each revision links to its source on GitHub.',width,10.8,15)
    descriptions=['Initial platform and API tests','Link the public repository to the pack','Repair app startup and cache handling','Pin Python dependencies','Add staff sign-in and accessible labels','Seven-day sessions and hover help','Routed views and site icon','Keep category paths on Cloudflare','Populate routes and align GPS fields','Redesign, isolate demo data and test role handoffs']
    descriptions.extend(['Align the Worker API with the browser demo','Correct sample dates and check the live score'])
    for j,(sha,stamp,subject) in enumerate(commits):
        y=168+j*27
        if j%2==0:box(40,y-16,width,25,'#f1f7f4',4)
        text(49,y,timestamp(stamp).strftime('%H:%M:%S'),10,'Body',muted)
        link(123,y,sha,repo+'/commit/'+sha)
        text(198,y,descriptions[j],10.3)
    text(40,507,'Cloudflare Workers',15,'Bold')
    link(40,530,live,live,10.3)
    text(40,552,'Worker version ID   '+deployment,10,'Body',muted)
    text(40,576,'The Vite build produced the following entry points.',10.6)
    text(40,594,'index-Bm0psb3F.js     /     MapBoard-nD720Q9F.js     /     index-D-wVr7WF.css',10,'Bold',green)
    box(40,619,width,140)
    text(54,645,'Inspect the implementation',14,'Bold',green)
    paths=['backend/app.py','frontend/src/main.jsx','frontend/src/scenario.mjs','cloudflare_worker.js','tests/browser_smoke.py','.github/workflows/check.yml','AGENTS.md','README.md']
    for j,path in enumerate(paths):
        link(54+245*(j%2),671+22*(j//2),path,repo+'/blob/'+revision+'/'+path,10.2)

def telemetry():
    page('Usage   /   Recorded session','Model use and measured effort')
    counts=Counter(m[2] for m in messages)
    done=[t for t in turns if t['state']=='closed']
    elapsed=(cutoff-turns[0]['start']).total_seconds()
    runtime=sum(t['duration'] or 0 for t in done)/1000
    text(40,117,'Project session   /   '+turns[0]['start'].strftime('%d %b %Y, %H:%M:%S')+' to '+cutoff.strftime('%H:%M:%S IST'),11,'Bold',green)
    para(40,141,f"The project log contains {len(turns)} turns, {counts['User']} user messages, {counts['Codex reply']} Codex replies, {counts['Codex update']} progress updates and {counts['Browser status']} browser status messages. A turn can include several messages.",width,11,16)
    def clock(s):
        return f'{int(s//3600)}h {int(s%3600//60)}m {int(s%60)}s'
    box(40,190,width,72)
    for x,total,tag in [(55,len(calls),'Model calls'),(184,clock(runtime),'Closed turn durations'),(376,clock(elapsed),'Elapsed session')]:
        text(x,221,total,18,'Bold',green)
        text(x,245,tag,10.5)
    para(40,285,f'The duration sum uses {len(done)} completed turns. Elapsed time includes gaps between messages. Turn 37 was interrupted and turn 39 was open at cutoff. Both contribute recorded usage. These timings do not measure human labor.',width,10.6,15)
    text(40,356,'Token accounting',15,'Bold')
    groups={}
    for t in turns:
        groups.setdefault((t['model'],t['effort']),Counter()).update(t['usage'])
    cols=[(40,'Model / effort'),(264,'Input'),(368,'Cached input'),(449,'Output'),(554,'Total')]
    for x,label in cols:
        text(x,384,label,9.6,'Bold',muted,x!=40)
    for j,((model,effort),data) in enumerate([*groups.items(),(('All calls',''),usage)]):
        y=412+j*26
        text(40,y,model+(' / '+effort if effort else ''),10.1,'Bold',green)
        for (x,_),key in zip(cols[1:],['input_tokens','cached_input_tokens','output_tokens','total_tokens']):
            text(x,y,format(data[key],','),10,'Body',ink,True)
    para(40,496,f"Input includes {usage['cached_input_tokens']/usage['input_tokens']:.1%} cached tokens. Repeated context is counted on each call. Output includes {usage['reasoning_output_tokens']:,} reasoning tokens. The total adds input and output once. It agrees with the session counter at cutoff.",width,10.7,15)
    section(40,574,width,'How to read the record','The next two pages group usage by turn. Effort identifies a configured model setting. Individual chat bubbles have no separate token meter. The attached call ledger preserves measured usage per model invocation. No cost estimate is inferred.')
    section(40,670,width,'Source and privacy','The local project session supplies the original conversation and recorded usage. The PDF includes a searchable transcript plus three attachments for text and spreadsheet readers. Account links, emails, local paths, passwords and an internal reward threshold are masked. The screenshot is marked in place. Private instructions, reasoning text and raw tool output are excluded.')
    for start in [0,20]:
        page('Usage   /   IST   /   19 Dec 2026',f'Turns {start+1:02} to {min(start+20,len(turns)):02}')
        xlist=[48,74,262,345,400,450,545]
        for x,name in zip(xlist,['ID','Project activity','Start','Time','Calls','Msgs','Total tokens']):
            text(x,124,name,9,'Bold',muted,x>=345)
        for j,t in enumerate(turns[start:start+20]):
            y=153+j*27
            if j%2==0:box(40,y-17,width,27,'#f0f6f3',5)
            vals=[f"{t['n']:02}",topics[t['n']-1],t['start'].strftime('%H:%M:%S'),duration(t),t['calls'],len(t['events']),format(t['usage']['total_tokens'],',')]
            for x,s in zip(xlist,vals):
                text(x,y,s,9.2,'Bold' if x in (48,545) else 'Body',green if x==48 else ink,x>=345)
        text(40,707,'Reading the ledger',12,'Bold',green)
        para(40,729,'Start times use the task-start record. Time rounds the recorded duration to the nearest second. Msgs counts user, reply, progress and browser status entries. Calls counts model usage records. Turns 01 to 37 use gpt-5.6-luna at medium effort. Turns 38 and 39 use gpt-6.3-astra at ultra effort.',width,10.5,14)

def transcript():
    def clean(s):
        return s.replace('😄','[smile]').replace('✅','[check]').replace('–','-').replace('—','-').replace('→','->').replace('\xa0',' ')
    def fresh():
        page('Archive   /   Original conversation')
        return 78
    y=fresh()
    text(40,y+10,'Project conversation',23,'Bold')
    y=para(40,y+37,'The following records preserve the original English and Hinglish. Earlier suggestions and status updates reflect what was said at the time. Pages 1 to 5 describe the tested release. Formatting and selected symbols are normalized for print. The attached text retains the original symbols.',width,10.6,15)+19
    for i,t in enumerate(turns):
        if y>665:
            y=fresh()
        c.bookmarkPage('turn'+str(i))
        c.addOutlineEntry(f"{i+1:02}   {topics[i]}",'turn'+str(i))
        box(40,y-13,width,47,pale,6)
        text(51,y+4,f"{i+1:02}    {topics[i]}",12,'Bold',ink)
        text(545,y+4,caps[i],9.4,'Bold',green,True)
        text(51,y+23,f"{t['model']}   /   {t['effort']}   /   {t['calls']} calls   /   {t['usage']['total_tokens']:,} tokens   /   {duration(t)}",9.2,'Body',green)
        y+=57
        for n,when,speaker,body in t['events']:
            label=when.strftime('%H:%M:%S')+' IST     '+speaker
            if y>733:
                y=fresh()
            text(40,y,label,9.1,'Bold',green if speaker=='User' else muted)
            y+=16
            for s in wrap(clean(body),width-8,9.8):
                if y>782:
                    y=fresh()
                    text(40,y,f'Turn {n:02}    /    {label}    /    continued',9,'Bold',muted)
                    y+=17
                if s:
                    text(47,y,s,9.8)
                    y+=13.4
                else:
                    y+=5.5
            y+=13
        y+=12

def generate(is_private):
    global private,number,c
    private=is_private
    number=0
    stream=io.BytesIO()
    c=Canvas(stream,pagesize=A4,pageCompression=1)
    c.setTitle('CivicFix | Codex evidence pack')
    c.setAuthor('Shubham Jaju')
    c.setSubject('Build with Codex | CivicFix challenge evidence')
    main_pages()
    if private:
        telemetry()
        transcript()
    c.save()
    raw=stream.getvalue()
    target=base/'CivicFix_Codex_Evidence_Pack.pdf'
    if private:
        target=output/'CivicFix_Codex_Evidence_Pack.pdf'
        writer=PdfWriter(clone_from=io.BytesIO(raw))
        for name,data in files.items():
            writer.add_attachment(name,data)
        dest=io.BytesIO()
        writer.write(dest)
        raw=dest.getvalue()
    reader=PdfReader(io.BytesIO(raw))
    assert len(reader.pages)==number and len(raw)<10_000_000
    assert len(reader.attachments)==(3 if private else 0)
    if private:
        for key in files:
            assert reader.attachments[key][0]==files[key]
    extract='\n'.join(p.extract_text() for p in reader.pages)
    assert 'CivicFix' in extract and revision in extract
    if private:
        for speaker, count in Counter(m[2] for m in messages).items():
            assert len(re.findall(r'(?m)^\d\d:\d\d:\d\d IST +'+speaker+r' *$',extract))==count, speaker
        assert 'enchance my project' in extract
    target.write_bytes(raw)
    print(target,number,'pages',len(raw),'bytes',len(reader.attachments),'attachments')

if __name__=='__main__':
    generate(False)
    if len(sys.argv)>1:
        files={}
        turns,calls,messages,usage,cutoff=summarize(Path(sys.argv[1]))
        print('Messages',Counter(m[2] for m in messages),'calls',len(calls),usage,'cutoff',cutoff)
        print('Models',Counter((t['model'],t['effort']) for t in turns))
        logs()
        generate(True)
