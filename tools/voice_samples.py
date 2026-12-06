#!/usr/bin/env python3
"""Phase 2.2: make SAMPLE recordings of the Libyan Arabic script with Microsoft's two Libyan voices
(ar-LY-OmarNeural for Shatour, ar-LY-ImanNeural for Shatoura), for the owner to judge. Not the voice library.

  AZURE_SPEECH_KEY=... AZURE_SPEECH_REGION=westeurope python3 tools/voice_samples.py out_dir

Costs: run it only with a FREE (F0) Speech resource: 0.5 million characters a month are free; the whole sample is
about 3,000 characters (2 voices x 2 styles). The script refuses to send more than 10,000 characters.
Licence: before any sample is used in the game, Microsoft's terms for the account must allow distributing the audio
in a free app; check this, and keep the record (audio/SOURCES.md), as for every other source.
"""
import json, os, sys, urllib.request, html

VOICES = {'shatour': ('ar-LY-OmarNeural', 'm'), 'shatoura': ('ar-LY-ImanNeural', 'f')}
STYLES = {'natural': '+0%', 'brighter': '+12%'}   # the brighter style raises the pitch a little, for a friendlier character
NAMES = {'shatour': 'شطّور', 'shatoura': 'شطّورة'}
LIMIT = 10000

def main(out):
    key, region = os.environ.get('AZURE_SPEECH_KEY'), os.environ.get('AZURE_SPEECH_REGION')
    if not key or not region: sys.exit('STOP: AZURE_SPEECH_KEY and AZURE_SPEECH_REGION are needed (free F0 resource).')
    script = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'audio', 'voice-samples', 'script.json')))['lines']
    jobs = []
    for ch, (voice, form) in VOICES.items():
        for st, pitch in STYLES.items():
            for ln in script:
                for g in ('m', 'f'):
                    if g == 'f' and 'f' not in ln: continue
                    text = ln.get(g, ln['m']).replace('{name}', NAMES[ch])
                    jobs.append((f'{ch}_{st}_{ln["id"]}_{g}', voice, pitch, text))
    total = sum(len(j[3]) for j in jobs)
    if total > LIMIT: sys.exit(f'STOP: {total} characters is more than the {LIMIT} safety limit.')
    os.makedirs(out, exist_ok=True)
    url = f'https://{region}.tts.speech.microsoft.com/cognitiveservices/v1'
    for name, voice, pitch, text in jobs:
        ssml = (f"<speak version='1.0' xml:lang='ar-LY'><voice name='{voice}'><prosody rate='-8%' pitch='{pitch}'>"
                f"{html.escape(text)}</prosody></voice></speak>").encode()
        req = urllib.request.Request(url, data=ssml, headers={'Ocp-Apim-Subscription-Key': key, 'Content-Type': 'application/ssml+xml',
                                     'X-Microsoft-OutputFormat': 'audio-24khz-48kbitrate-mono-mp3', 'User-Agent': 'shatour-voice-samples'})
        with urllib.request.urlopen(req, timeout=60) as r: open(os.path.join(out, name + '.mp3'), 'wb').write(r.read())
        print('made', name, flush=True)
    json.dump({'characters': total, 'files': len(jobs), 'voices': VOICES, 'styles': STYLES}, open(os.path.join(out, 'info.json'), 'w'), indent=1)
    print(f'{len(jobs)} samples, {total} characters')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'voice-samples-out')
