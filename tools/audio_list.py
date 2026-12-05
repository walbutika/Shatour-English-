#!/usr/bin/env python3
"""Extract the complete list of English audio the curriculum needs, deduplicated.

Reads the curriculum straight from the running game (TOPICS, ABC, GREET, CONV, SENT, MP), so the list
can never drift from the lessons. Writes:
  audio/script.json   one entry per unique clip: id, kind, text, where it is used
  audio/script.csv    the same, for the teacher review sheet
Every clip is needed at two speeds (normal and slow), so files = 2 x clips.

  python3 tools/audio_list.py
"""
import asyncio, os, json, csv, re, sys
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')

JS = r"""()=>{
 const out=[];const add=(kind,text,where,extra)=>out.push(Object.assign({kind,text:String(text).trim(),where},extra||{}));
 let lessons=0;TOPICS.forEach(t=>lessons+=t.seq.length);
 // letters: name and isolated sound
 ABC.w.forEach(w=>{add('letter',w.en.toUpperCase(),'Letters',{letter:w.en});
   add('sound',w.en,'Letters',{letter:w.en,ipa:({a:'æ',b:'b',c:'k',d:'d',e:'ɛ',f:'f',g:'ɡ',h:'h',i:'ɪ',j:'dʒ',k:'k',l:'l',m:'m',n:'n',o:'ɒ',p:'p',q:'kw',r:'r',s:'s',t:'t',u:'ʌ',v:'v',w:'w',x:'ks',y:'j',z:'z'})[w.en],old:PH[w.en]});
   add('word',w.ex,'Letters (example word)')});
 Object.entries(MP).forEach(([l,ws])=>ws.forEach(([en])=>add('word',en,'Letters (sound pairs '+l+')')));
 add('phrase','says','Letters ("A says /æ/")');
 // words and their sentences
 TOPICS.forEach(t=>{if(t.abc)return;t.w.forEach(w=>{add('word',w.en,t.n);const s=sentOf(w);if(s){add('sentence',s.en,t.n+' sentences');
   s.en.replace(/[.!?,]/g,'').split(/\s+/).forEach(tok=>add('word',tok,t.n+' sentence tiles'))}})});
 // conversations (answers that say the avatar's name come in both versions)
 CONV.forEach(c=>{add('sentence',c.q,'Greetings conversation (question)');
   ['Shatour','Shatoura'].forEach(n=>{const a=c.a.replace('#',n);add('sentence',a,'Greetings conversation (answer)');
     a.replace(/[.!?,]/g,'').split(/\s+/).forEach(tok=>add('word',tok,'Greetings sentence tiles'))})});
 add('sentence',"Hi! I'm Shatour!",'Avatar hello');add('sentence',"Hi! I'm Shatoura!",'Avatar hello');
 return{out,lessons}}"""

def slug(s):
    s = s.lower().replace("'", '').replace('’', '')
    return re.sub(r'[^a-z0-9]+', '_', s).strip('_')

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME if os.path.exists(CHROME) else None, args=['--allow-file-access-from-files'])
        pg = await b.new_page()
        await pg.goto('file://' + os.path.join(ROOT, 'index.html'))
        await pg.wait_for_function("typeof TOPICS!=='undefined'&&typeof sentOf==='function'")
        r = await pg.evaluate(JS); await b.close()
    clips = {}
    for e in r['out']:
        kind, text = e['kind'], e['text']
        if kind == 'word':
            norm = text.lower()
            # sentence tiles keep their capital ("It", "I") but are the same sound as the word
            key = 'w_' + slug(norm)
        elif kind == 'letter': key = 'l_' + e['letter']
        elif kind == 'sound': key = 'ph_' + e['letter']
        elif kind == 'phrase': key = 'p_' + slug(text)
        else:
            key = 's_' + slug(text)
            # a "sentence" that is only a word or phrase already recorded ("Goodbye!", "Thank you!") is the same clip:
            # the game finds both by the same text, so one recording serves both
            if 'w_' + slug(text) in clips or any(e2['kind'] == 'word' and slug(e2['text']) == slug(text) for e2 in r['out']):
                key = 'w_' + slug(text); kind = 'word'
        c = clips.setdefault(key, {'id': key, 'kind': kind, 'text': text if kind != 'word' else text.lower(), 'where': []})
        if kind == 'word' and text.lower() == 'i': c['text'] = 'I'
        for k in ('letter', 'ipa', 'old'):
            if k in e: c[k] = e[k]
        if e['where'] not in c['where']: c['where'].append(e['where'])
    order = {'letter': 0, 'sound': 1, 'word': 2, 'phrase': 3, 'sentence': 4}
    L = sorted(clips.values(), key=lambda c: (order[c['kind']], c['id']))
    raw = len(r['out'])
    os.makedirs(os.path.join(ROOT, 'audio'), exist_ok=True)
    summary = {'lessons': r['lessons'], 'mentions_before_dedup': raw, 'unique_clips': len(L),
               'by_kind': {k: sum(1 for c in L if c['kind'] == k) for k in order}, 'speeds': ['normal', 'slow'],
               'files_needed': 2 * len(L)}
    json.dump({'summary': summary, 'clips': L}, open(os.path.join(ROOT, 'audio', 'script.json'), 'w'), ensure_ascii=False, indent=1)
    with open(os.path.join(ROOT, 'audio', 'script.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'kind', 'text', 'IPA (sounds)', 'used in', 'teacher OK?', 'teacher note'])
        for c in L: w.writerow([c['id'], c['kind'], c['text'], c.get('ipa', ''), '; '.join(c['where']), '', ''])
    print(json.dumps(summary, indent=1))

asyncio.run(main())
