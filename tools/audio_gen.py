#!/usr/bin/env python3
"""Generate Shatour's pronunciation clips with Kokoro-82M (open model, Apache-2.0 licence: free for commercial use,
no per-use cost, runs offline once downloaded). Used on a GitHub runner because the model must be downloaded.

  python3 tools/audio_gen.py LIST.json OUTDIR [voice ...]

LIST.json: {"items":[{"id":"w_cat","kind":"word","say":"cat"}, {"id":"ph_b","kind":"sound","ipa":{"a":"b","b":"b"}}, ...]}
  say  text to speak (letters use a respelling such as "bee" so the model says the letter name)
  ipa  phonemes per accent ("a" = American, "b" = British) for isolated letter sounds
Writes OUTDIR/<voice>/<id>.m4a (normal) and <id>.slow.m4a (slow): mono AAC, silence trimmed, loudness evened out.
"""
import sys, os, json, subprocess, tempfile
import numpy as np, soundfile as sf
from kokoro import KPipeline

SR = 24000
try:
    import imageio_ffmpeg; FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    FFMPEG = 'ffmpeg'
NORMAL, SLOW = 0.92, 0.72

def main():
    lst, out = sys.argv[1], sys.argv[2]
    voices = sys.argv[3:] or ['af_heart']
    items = json.load(open(lst))['items']
    pipes = {}
    log = []
    for v in voices:
        acc = v[0]                     # a... = American voice, b... = British voice
        if acc not in pipes: pipes[acc] = KPipeline(lang_code=acc)
        P = pipes[acc]
        os.makedirs(os.path.join(out, v), exist_ok=True)
        for it in items:
            for tag, speed in (('', NORMAL), ('.slow', SLOW)):
                if it.get('speed'): speed = it['speed'] * (SLOW / NORMAL if tag == '.slow' else 1)
                if it['kind'] == 'sound' and tag == '.slow' and it.get('stop'):
                    speed = NORMAL         # a stop consonant (b, t, k...) cannot be slowed down
                audio, how = synth(P, it, acc, speed, v)
                if audio is None:
                    log.append({'voice': v, 'id': it['id'] + tag, 'error': how}); continue
                wav = os.path.join(tempfile.gettempdir(), 'x.wav'); sf.write(wav, audio, SR)
                dst = os.path.join(out, v, it['id'] + tag + '.m4a')
                # trim silence at both ends, even out loudness, short fades, mono AAC 48 kbit/s
                subprocess.run([FFMPEG, '-y', '-loglevel', 'error', '-i', wav, '-af',
                    'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,areverse,'
                    'silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.06,areverse,'
                    'loudnorm=I=-18:TP=-2:LRA=7,afade=t=in:d=0.01,apad=pad_dur=0.05',
                    '-ar', '24000', '-ac', '1', '-c:a', 'aac', '-b:a', '48k', dst], check=True)
                log.append({'voice': v, 'id': it['id'] + tag, 'how': how, 'bytes': os.path.getsize(dst)})
    json.dump(log, open(os.path.join(out, 'log.json'), 'w'), indent=1)
    bad = [l for l in log if 'error' in l]
    print(f'{len(log) - len(bad)} clips made, {len(bad)} failed')
    for l in bad: print('FAILED', l)

def synth(P, it, acc, speed, voice):
    chunks = []
    try:
        if it.get('ipa'):
            ph = it['ipa'].get(acc) or it['ipa'].get('a')
            gen, how = None, 'phonemes'
            if hasattr(P, 'generate_from_tokens'):
                try: gen = list(P.generate_from_tokens(tokens=ph, voice=voice, speed=speed))
                except Exception: gen = None
            if not gen:
                gen = list(P(f'[x](/{ph}/)', voice=voice, speed=speed)); how = 'phoneme-markup'
        else:
            say = it['say']
            if isinstance(say, dict): say = say.get(acc) or say.get('a')
            gen, how = list(P(say, voice=voice, speed=speed)), 'text'
        for r in gen:
            a = r.audio if hasattr(r, 'audio') else r[2]
            if a is None: continue
            chunks.append(a.detach().cpu().numpy() if hasattr(a, 'detach') else np.asarray(a))
    except Exception as e:
        return None, repr(e)
    if not chunks: return None, 'no audio'
    return np.concatenate(chunks), how

if __name__ == '__main__':
    main()
