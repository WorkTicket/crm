#!/usr/bin/env python3
"""Second pass over renderer/index.html: Kinexis logo, brand skin, clickable Facebook links.
Run after make-renderer.py (the npm script build:renderer does both)."""
import re, sys
P = 'renderer/index.html'
s = open(P, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n < 1 or (count and n != count):
        sys.exit('patch-ui: anchor matched %d times: %s' % (n, old[:90]))
    s = s.replace(old, new)

# ---- logo ---------------------------------------------------------------
s = re.sub(r'<link rel="icon" href="[^"]*">', '<link rel="icon" href="/img/mark.png">', s, count=1)
side_brand = re.search(r'<a class="brand" href="https://www\.kinexisdigital\.com".*?</a>', s, re.S)
assert side_brand
s = s.replace(side_brand.group(0),
  '<a class="brand brand-logo" href="https://www.kinexisdigital.com" target="_blank" rel="noopener" aria-label="Kinexis Digital"><img src="/img/logo.png" alt="Kinexis" width="196"><span class="brand-tag">Outreach CRM</span></a>', 1)
top_brand = re.search(r'<a class="brand" href="#today">.*?</a>', s, re.S)
assert top_brand
s = s.replace(top_brand.group(0),
  '<a class="brand brand-top" href="#today" aria-label="Kinexis CRM"><img src="/img/logo.png" alt="Kinexis" height="34"></a>', 1)

# ---- Facebook helpers ------------------------------------------------------
helpers = r'''
IC.ext='<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>';
function fbHref(l){var u=String((l&&l.fbUrl)||'').trim();if(!u)return '';
  if(/^https?:\/\//i.test(u)){return 'https://'+u.replace(/^https?:\/\//i,'');}
  if(/^(www\.|m\.|web\.)?(facebook\.com|fb\.com|fb\.me|m\.me|messenger\.com)(\/|$)/i.test(u))return 'https://'+u.replace(/^\/+/,'');
  return '';}
function fbBtn(l,mode){var h=fbHref(l),sm=(mode==='card'||mode==='row')?' sm':'';
  if(h)return '<a class="fb-btn'+sm+'" href="'+esc(h)+'" target="_blank" rel="noopener noreferrer" data-act="fb-open" data-id="'+esc(l.id)+'" title="Open on Facebook (copies your script)">'+ic('ext',14)+'Facebook</a>';
  if(l.channel!=='text')return '<button class="fb-btn off'+sm+'" type="button" data-act="edit-lead" data-id="'+esc(l.id)+'">'+ic('plus',14)+(sm?'Add link':'Add Facebook link')+'</button>';
  return '';}
'''
rep("function chip(s){", helpers + "function chip(s){")

# today lists
rep('''<div class="acts"><button class="btn primary sm" type="button" data-act="send" data-id="${esc(l.id)}">${ic('send',14)}Sent</button>''',
    '''<div class="acts">${fbBtn(l,'row')}<button class="btn primary sm" type="button" data-act="send" data-id="${esc(l.id)}">${ic('send',14)}Sent</button>''')
rep('''<div class="acts"><button class="btn sm" type="button" data-act="send" data-id="${esc(l.id)}">${ic('send',14)}Sent message</button>''',
    '''<div class="acts">${fbBtn(l,'row')}<button class="btn sm" type="button" data-act="send" data-id="${esc(l.id)}">${ic('send',14)}Sent message</button>''')
# pipeline card
rep('''<div class="row">${chB(l.channel)}<span>${esc(loc(l)||'')}</span></div>''',
    '''<div class="row">${chB(l.channel)}<span>${esc(loc(l)||'')}</span></div>${l.channel!=='text'?'<div class="row">'+fbBtn(l,'card')+'</div>':''}''')
# leads table
rep('''    return `<button class="lrow" type="button" data-act="open-lead" data-id="${esc(l.id)}">''',
    '''    return `<div class="lwrap"><button class="lrow" type="button" data-act="open-lead" data-id="${esc(l.id)}">''')
rep('''<span class="c-meta">${esc(meta)}</span></button>`;}).join('');''',
    '''<span class="c-meta">${esc(meta)}</span></button><span class="lrow-fb">${fbBtn(l,'row')}</span></div>`;}).join('');''')
# drawer / outreach mode
rep('''var fb=l.fbUrl?(/^https:\\/\\//i.test(l.fbUrl)?`<a href="${esc(l.fbUrl)}" target="_blank" rel="noopener">Open profile ${ic('globe',13)}</a>`:esc(l.fbUrl)):'—';''',
    '''var fb=fbBtn(l,'drawer')||'—';''')
rep('''var fb=/^https:\\/\\//i.test(l.fbUrl||'')?'<a class="btn sm" href="'+esc(l.fbUrl)+'" target="_blank" rel="noopener">'+ic('globe',14)+'Open profile</a>':'';''',
    '''var fb=fbBtn(l,'om');''')
rep('''<button class="btn" type="button" data-act="edit-lead" data-id="${esc(l.id)}">${ic('edit',16)}Edit</button></div>''',
    '''${fbBtn(l,'head')}<button class="btn" type="button" data-act="edit-lead" data-id="${esc(l.id)}">${ic('edit',16)}Edit</button></div>''')
rep("phone:channel==='text'?'(555) 01'+String(10+i):''});","phone:channel==='text'?'(555) 01'+String(10+i):'',fbUrl:channel==='text'?'':'https://www.facebook.com/'});")
# click: copy the script when opening Facebook
rep('''  else if(a==='copy-text')copyText(el.dataset.text,'Copied');''',
    '''  else if(a==='copy-text')copyText(el.dataset.text,'Copied');
  else if(a==='fb-open'&&l){var fsc=state.scripts.get(l.scriptId);if(fsc)copyText(fill(fsc.body,l),'Script');}''')
# link field: accept facebook.com/... without https
rep('''<input id="lf-fb" name="fbUrl" type="url" autocomplete="off" value="${esc(v.fbUrl)}" placeholder="https://facebook.com/...">''',
    '''<input id="lf-fb" name="fbUrl" type="text" inputmode="url" autocomplete="off" value="${esc(v.fbUrl)}" placeholder="Paste the Facebook profile, Page or Messenger link">''')

# ---- skin -------------------------------------------------------------------
css = open('build/skin.css', encoding='utf-8').read()
rep('<div class="app">', '<style id="kx-skin">\n' + css + '\n</style>\n<div class="app">')

open(P, 'w', encoding='utf-8').write(s)
print('patch-ui ok', len(s))
