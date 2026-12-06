#!/usr/bin/env python3
"""Reward economy simulation: 30 days, several kinds of child, current rules vs proposed rules (D5).

  python3 tools/economy_sim.py            prints the tables and writes tests/evidence/economy_sim.json

Uses the real lesson sizes, words and shop prices taken from the game (tests/evidence/economy_data.json) and the game's
own scoring: 2 stars for a right first answer, 1 with help, 0 on the retry of a mistake; lesson stars 3/2/1 by
mistakes; +10 lesson done, +15 perfect, +20 first lesson of the day, +50 new city, +20 daily review, +100 per 7-day
streak; 3 mini-games a day with stars; spaced review levels 0-5 with gaps 0,1,2,4,7,15 days.
It models children, it does not measure them: it shows how the RULES behave, not what children learn.
"""
import json, os, random, statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open(os.path.join(ROOT, 'tests', 'evidence', 'economy_data.json')))
LESSONS = D['lessons']; MINT = D['mint']
PRICES = sorted(x['cost'] for x in D['items'] if x['cost'] > 0)
SHOP = sorted(((x['cost'], x['lvl']) for x in D['items'] if x['cost'] > 0))
TOPIC_LAST = {}
for i, l in enumerate(LESSONS): TOPIC_LAST[l['ti']] = i

def lvl_of(t):
    n = 1
    while 60 * n * (n + 1) <= t: n += 1
    return n

# The proposed rules (same constants as REWARD in index.html)
NEW = {'practice_day': 40, 'practice_done': 5, 'practice_per_right': 1}

PROFILES = {
    # name: (base accuracy, learning per meeting a word, lessons per active day, games per day, active days pattern, habit)
    'Steady learner (6-8, plays daily)':        (0.85, 0.04, 2, 2, 'daily', 'new'),
    'Strong reader (9-10)':                     (0.93, 0.03, 3, 2, 'daily', 'new'),
    'Many mistakes (younger or struggling)':    (0.60, 0.05, 2, 2, 'daily', 'perfect'),
    'Likes revision (does due reviews)':        (0.80, 0.05, 2, 1, 'daily', 'review'),
    'Plays every other day':                    (0.80, 0.04, 2, 1, 'alternate', 'new'),
    'Star farmer (replays one easy lesson)':    (0.95, 0.02, 6, 3, 'daily', 'farm'),
}

def simulate(profile, rules, seed=1, days=30):
    p0, gain, per_day, games, pattern, habit = profile
    rnd = random.Random(seed)
    best, seen, mast = {}, {}, {}   # lesson stars, word meetings, word -> [level, due day]
    S = {'total': 0, 'streak': 0, 'last': None}
    log = {'stars': 0, 'by_kind': {'first': 0, 'improve': 0, 'review': 0, 'practice': 0, 'bonus': 0, 'games': 0},
           'plays': {'first': 0, 'improve': 0, 'review': 0, 'practice': 0}, 'practice_capped_plays': 0, 'practice_rewards': []}
    nxt = 0
    for day in range(days):
        if pattern == 'alternate' and day % 2: continue
        prac_left = rules['practice_day'] if rules else None
        S['streak'] = S['streak'] + 1 if S['last'] == day - 1 else 1; S['last'] = day
        first_today = True; reviewed_today = False
        for k in range(per_day):
            due = [w for w, m in mast.items() if m[1] <= day]
            # choose what to play
            if habit == 'review' and len(due) >= 4 and not reviewed_today:
                kind, words, n = 'review', due[:8], 2 * min(8, len(due)); idx = None
            elif habit == 'farm' and nxt >= 3:
                idx = 0; kind = None
            elif habit == 'perfect' and nxt > 0 and best.get(nxt - 1, 0) < 3 and rnd.random() < 0.6:
                idx = nxt - 1; kind = None
            else:
                idx = min(nxt, len(LESSONS) - 1); kind = None
            if idx is not None:
                L = LESSONS[idx]; words = L['words']; n = L['n']
            # play: one question per item, words spread over the questions
            mistakes, earned_full, earned_prac, earned_all = 0, 0, 0, 0
            due_at_start = set(due)
            qs = [words[i % len(words)] if words else None for i in range(n)]
            for w in qs:
                pw = min(0.98, p0 + gain * seen.get(w, 0)) if w else min(0.98, p0 + gain * best.get(idx, 0))
                ok = rnd.random() < pw
                if w:
                    seen[w] = seen.get(w, 0) + 1
                    m = mast.setdefault(w, [0, day])
                    if ok: m[0] = min(5, m[0] + 1); m[1] = day + MINT[m[0]]
                    else: m[0] = max(0, m[0] - 1); m[1] = day
                g = 2 if ok else 0          # a mistake is retried later for 0 stars
                if not ok: mistakes += 1
                earned_all += g                 # first play, improvement or review: every answer counts in full
                if w in due_at_start and ok: earned_full += g; due_at_start.discard(w)   # practice: a due word pays in full once per lesson
                elif rules and ok: earned_prac += rules['practice_per_right']
            stars = 3 if mistakes == 0 else 2 if mistakes <= 2 else 1
            bonus = 0
            if first_today: bonus += 20; first_today = False
            if kind == 'review':
                if not reviewed_today: bonus += 20; reviewed_today = True
                play = 'review'
            else:
                prev = best.get(idx)
                play = 'first' if prev is None else 'improve' if stars > prev else 'practice'
                if prev is None and idx == TOPIC_LAST.get(L['ti']): bonus += 50
                best[idx] = max(prev or 0, stars)
                if idx == nxt: nxt = min(nxt + 1, len(LESSONS))
            if not rules or play != 'practice':
                got = earned_all + 10 + (15 if stars == 3 else 0)
            else:
                small = earned_prac + rules['practice_done']
                take = min(small, prac_left); prac_left -= take
                if take < small: log['practice_capped_plays'] += 1
                got = earned_full + take
                log['practice_rewards'].append(got)
            if not rules and play == 'practice': log['practice_rewards'].append(got)
            log['plays'][play] += 1; log['by_kind'][play] += got; log['by_kind']['bonus'] += bonus
            S['total'] += got + bonus
        if S['streak'] % 7 == 0: S['total'] += 100; log['by_kind']['bonus'] += 100
        g = min(3, games) * 10; S['total'] += g; log['by_kind']['games'] += g
        # the child buys the cheapest item it can afford and has the level for, as often as it can each day
        wallet = S['total'] - S.get('spent', 0); lv = lvl_of(S['total']); bought = 0
        for c, need in SHOP:
            if (c, need) in S.setdefault('owned', set()) or need > lv: continue
            if c <= wallet: wallet -= c; S['spent'] = S.get('spent', 0) + c; S['owned'].add((c, need)); bought += 1
        log.setdefault('buys_by_day', [0] * days)[day] = bought
    # what the stars buy: cheapest items first (shop has 171 items, 148 with a price)
    spent, items = 0, 0
    for c in PRICES:
        if spent + c > S['total']: break
        spent += c; items += 1
    remembered = sum(1 for w, m in mast.items() if m[0] >= 3)
    bd = log.get('buys_by_day', [0] * days); active = [d for d in range(days) if not (pattern == 'alternate' and d % 2)]
    gaps, last = [], -1
    for d in range(days):
        if bd[d]: gaps.append(d - last); last = d
    weeks = [sum(bd[w * 7:(w + 1) * 7]) for w in range(4)] + [sum(bd[28:])]
    return {'stars_30_days': S['total'], 'stars_per_active_day': round(S['total'] / max(1, sum(1 for d in range(days) if not (pattern == 'alternate' and d % 2))), 1),
            'level': lvl_of(S['total']), 'shop_items_affordable': items, 'lessons_finished': len(best),
            'plays': log['plays'], 'stars_by_kind': log['by_kind'],
            'median_stars_per_practice_replay': statistics.median(log['practice_rewards']) if log['practice_rewards'] else None,
            'practice_plays_after_allowance': log['practice_capped_plays'], 'words_at_level_3_plus': remembered,
            'items_bought_per_week': weeks, 'longest_days_without_new_item': max(gaps + [days - last]) if last >= 0 else days, 'first_item_day': next((d + 1 for d in range(days) if bd[d]), None)}

def run(seeds=(1, 2, 3, 4, 5)):
    out = {}
    for name, prof in PROFILES.items():
        row = {}
        for label, rules in (('current', None), ('proposed', NEW)):
            rs = [simulate(prof, rules, s) for s in seeds]
            row[label] = {k: (round(statistics.mean(r[k] for r in rs), 1) if isinstance(rs[0][k], (int, float)) else [round(statistics.mean(r[k][i] for r in rs), 1) for i in range(len(rs[0][k]))] if isinstance(rs[0][k], list) else rs[0][k]) for k in rs[0]}
        out[name] = row
    return out

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:   # e.g. economy_sim.py 30 60 : try other daily practice allowances
        for cap in map(int, sys.argv[1:]):
            NEW['practice_day'] = cap; r = run()
            print(cap, {n[:20]: (x['proposed']['stars_30_days'], x['proposed']['median_stars_per_practice_replay']) for n, x in r.items()})
        sys.exit()
    res = run()
    print(f"{'Profile':44} {'stars/30d now':>14} {'proposed':>9} {'items now':>9} {'proposed':>9} {'replay ⭐ now':>12} {'proposed':>9}")
    for n, r in res.items():
        c, p = r['current'], r['proposed']
        print(f"{n:44} {c['stars_30_days']:>14} {p['stars_30_days']:>9} {c['shop_items_affordable']:>9} {p['shop_items_affordable']:>9} {str(c['median_stars_per_practice_replay']):>12} {str(p['median_stars_per_practice_replay']):>9}")
        print(f"{'':44} items bought by week (proposed): {p['items_bought_per_week']}  first item day {p['first_item_day']}  longest wait {p['longest_days_without_new_item']} days")
    json.dump({'rules_proposed': NEW, 'seeds': 5, 'results': res}, open(os.path.join(ROOT, 'tests', 'evidence', 'economy_sim.json'), 'w'), indent=1, ensure_ascii=False)
