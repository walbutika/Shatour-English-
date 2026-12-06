#!/usr/bin/env python3
"""Phase 2.1 lesson map: reads the 59 lessons from the game itself and writes docs/LESSON-MAP.md and
tests/evidence/lesson_map.json. Objectives and difficulty are written from the lesson's type and content; anything
that is a judgement (difficulty, curriculum match) is labelled as an estimate."""
import asyncio, json, os, re, collections
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, 'assets', 'audio', 'manifest.json')))

SKILL = {  # question kind -> (skill, what the child does)
    'learn': ('intro', 'meets a new word: picture, English, Arabic, sound'), 'aL': ('intro', 'meets a new letter: shape, name, sound'),
    'sI': ('intro', 'meets a new sentence'), 'cI': ('intro', 'meets a short conversation'), 'mpI': ('intro', 'hears two sounds that are easy to mix up'),
    'say': ('speaking', 'listens and repeats (self-check; not assessed)'),
    'listen': ('listening', 'hears a word, chooses the picture'), 'aS': ('listening', 'hears a letter name, chooses the letter'),
    'aP': ('phonics', 'hears a letter sound, chooses the letter'), 'aF': ('phonics', 'chooses the first letter of a picture'),
    'mp': ('phonics', 'hears a word, chooses between two similar sounds'), 'sl': ('listening', 'hears a sentence, chooses the picture'),
    'pic': ('reading', 'reads/hears a word, chooses the picture'), 'word': ('reading', 'sees a picture, chooses the English word'),
    'match': ('reading', 'matches pictures to words (or letters to pictures)'), 'sr': ('reading', 'reads a sentence, chooses the picture'),
    'cv': ('reading', 'chooses the right reply in a conversation'),
    'spell': ('spelling', 'builds the word from letters'), 'sb': ('spelling', 'builds the sentence from words'),
}

JS = """()=>{QA.fresh('boy');S.noMic=false;const out=[];
 TOPICS.forEach((t,ti)=>t.seq.forEach((j,pos)=>{lesson(ti,j,true);const q=LS.q;const ws=[];const seen=new Set();
  q.forEach(x=>{const list=x.ws||(x.w?[x.w]:[]);list.forEach(w=>{if(w&&w.en&&!seen.has(w.en)){seen.add(w.en);ws.push({en:w.en,ar:w.ar||'',L:!!w.L,t:w.t||''})}})});
  const sents=q.filter(x=>['sI','sl','sr','sb'].includes(x.k)).map(x=>{try{return (x.s||sentOf(x.w)).en}catch(e){return null}}).filter(Boolean);
  const c=(typeof CITIES!=='undefined'&&CITIES[t.id])||[];
  out.push({key:t.id+j,ti,j,pos,topic:t.n,topic_ar:t.ar,ic:t.ic,city:c[1]||'',city_ar:c[0]||'',kinds:q.map(x=>x.k),words:ws,sentences:[...new Set(sents)],last:pos===t.seq.length-1});home()}));
 return out}"""

def clip_for(text, kind='w'):
    slug = re.sub(r'[^a-z0-9]+', '_', text.lower()).strip('_')
    for cid, c in MAN['clips'].items():
        if c.get('t', '').lower() == text.lower(): return cid, c.get('status', '')
    return None, None

async def extract():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--allow-file-access-from-files'])
        pg = await b.new_page(); await pg.goto('file://' + os.path.join(ROOT, 'index.html'))
        await pg.wait_for_function('typeof TOPICS!=="undefined"&&typeof S!=="undefined"'); await pg.wait_for_timeout(1000)
        await pg.add_script_tag(content=open(os.path.join(ROOT, 'tests', 'helpers.js')).read())
        L = await pg.evaluate(JS); await b.close(); return L

def ltype(l):
    k, j = l['key'], l['j']
    if l['topic'] == 'Letters':
        return {5: 'Letters review', 6: 'Sound pairs (p/b, f/v)'}.get(j, 'Letters ' + str(j + 1))
    if l['topic'] == 'Greetings':
        return {0: 'Greetings 1', 1: 'Greetings 2', 3: 'Conversations', 2: 'Greetings test'}.get(j, f'Greetings {j}')
    return {0: 'New words 1–4', 1: 'New words 5–8', 3: 'Sentences', 2: 'City test'}[j]

def objective(l, words):
    w = ', '.join(x['en'] for x in words if not x['L'])
    t = ltype(l)
    if t.startswith('Letters ') and t[-1].isdigit():
        letters = ' '.join(x['en'] for x in words if x['L'])
        return f'Recognise the letters {letters}: shape, name and sound; link each to a word that starts with it.'
    if t == 'Letters review': return 'Review all 26 letters: name to shape, and the first sound of a picture.'
    if t.startswith('Sound pairs'): return 'Hear the difference between p/b and f/v (sounds Arabic speakers often mix).'
    if l['topic'] == 'Greetings':
        return {'Greetings 1': 'Say and recognise basic greetings: ' + w + '.', 'Greetings 2': 'Say and recognise more greetings: ' + w + '.',
                'Conversations': 'Understand and build short polite exchanges.', 'Greetings test': 'Recall all greetings without the learning cards.'}[t]
    if t.startswith('New words'): return f'Learn {len([x for x in words if not x["L"]])} {l["topic"].lower()} words ({w}): recognise them by sound and picture; spell two.'
    if t == 'Sentences': return f'Understand, read and build simple sentences with the {l["topic"].lower()} words.'
    return f'City test: recall all 8 {l["topic"].lower()} words by listening, reading and spelling, without learning cards.'

def difficulty(l, sk):
    t = ltype(l)
    base = {'intro': 0}.get('', 0)
    if t.startswith('Letters ') or t.startswith('Greetings 1'): d = 1
    elif t.startswith('New words') or t.startswith('Greetings 2') or t == 'Letters review': d = 2
    elif t.startswith('Sound pairs') or t == 'Sentences' or t == 'Conversations': d = 3
    else: d = 3
    if l['ti'] >= 8 and d < 3: d += 1
    return d

def main():
    L = asyncio.run(extract())
    rows = []
    for n, l in enumerate(L, 1):
        sk = collections.Counter(SKILL.get(k, ('other', ''))[0] for k in l['kinds'])
        words = l['words']
        clips = [clip_for(x['en']) for x in words if not x['L']] + [clip_for(s) for s in l['sentences']]
        st = collections.Counter((s or 'MISSING') for _, s in clips)
        pics = sum(1 for x in words if not x['L'] and (os.path.exists(os.path.join(ROOT, 'assets', 'words', re.sub(r'[^a-z0-9]+', '-', x['en'].lower()).strip('-') + '.webp'))))
        prereq = 'none' if n == 1 else ('Letters lessons (spelling uses a–z)' if ltype(l).startswith('New words 1') and l['topic'] not in ('Letters', 'Greetings') else 'previous lesson in this city')
        if ltype(l) == 'City test': prereq = 'all lessons in this city'
        rev = 'City test revisits all 8 words; daily review brings back due words' if l['topic'] not in ('Letters',) else 'Letters review lesson; letter questions return in later spelling'
        rows.append({'n': n, 'key': l['key'], 'city': l['city'] or l['topic'], 'topic': l['topic'], 'type': ltype(l), 'objective': objective(l, words),
                     'words': [x['en'] for x in words], 'sentences': l['sentences'], 'prereq': prereq, 'difficulty_est': difficulty(l, sk),
                     'skills': dict(sk), 'questions': len(l['kinds']), 'revision': rev, 'audio': dict(st), 'pictures': f'{pics}/{len([x for x in words if not x["L"]])}' if any(not x['L'] for x in words) else 'letter pictures'})
    json.dump(rows, open(os.path.join(ROOT, 'tests', 'evidence', 'lesson_map.json'), 'w'), indent=1, ensure_ascii=False)
    return rows

if __name__ == '__main__':
    rows = main()
    print(len(rows)); print(json.dumps(rows[0], ensure_ascii=False)[:600]); print(json.dumps(rows[20], ensure_ascii=False)[:800])
