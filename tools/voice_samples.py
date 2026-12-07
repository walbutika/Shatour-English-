#!/usr/bin/env python3
"""Phase 2.2: make SAMPLE recordings of the Libyan Arabic script with Microsoft's two Libyan voices
(ar-LY-OmarNeural for Shatour, ar-LY-ImanNeural for Shatoura), for the owner to judge. Not the voice library.

  AZURE_SPEECH_KEY=... AZURE_SPEECH_REGION=westeurope python3 tools/voice_samples.py out_dir

Costs: run it only with a FREE (F0) Speech resource: 0.5 million characters a month are free; the whole sample is
about 1,400 characters (each voice says its own lines, in 2 styles). The script refuses more than 10,000 characters.
LICENCE — INTERNAL EVALUATION ONLY: Microsoft's product terms grant commercial-use rights for prebuilt neural voice
output to paid-tier customers only. Samples made on the free tier are for listening and deciding, never for bundling
in the game or any public release. If the voice is chosen, the final recordings need the applicable paid licence
(verified at that time, with the owner's approval of the cost) and a record in audio/SOURCES.md.
"""
import json, os, sys, urllib.request, html

VOICES = {'shatour': ('ar-LY-OmarNeural', 'boy'), 'shatoura': ('ar-LY-ImanNeural', 'girl')}
STYLES = {'natural': '+0%', 'brighter': '+12%'}   # the brighter style raises the pitch a little, for a friendlier character
LIMIT = 10000

def main(out):
    key, region = os.environ.get('AZURE_SPEECH_KEY'), os.environ.get('AZURE_SPEECH_REGION')
    if not key or not region: sys.exit('STOP: AZURE_SPEECH_KEY and AZURE_SPEECH_REGION are needed (free F0 resource).')
    script = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'audio', 'voice-samples', 'script.json')))['lines']
    jobs = []
    for ch, (voice, form) in VOICES.items():
        for st, pitch in STYLES.items():
            for ln in [l for l in script if 'status' not in l]:   # the 15-line sample set only; avatar = guide: Shatour to boys, Shatoura to girls
                jobs.append((f'i_{ln["id"]}_ar-{ch}__{st}', voice, pitch, ln[form]))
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
    json.dump({'use': 'internal evaluation only (free tier); not for distribution', 'characters': total, 'files': len(jobs), 'voices': VOICES, 'styles': STYLES}, open(os.path.join(out, 'info.json'), 'w'), indent=1)
    print(f'{len(jobs)} samples, {total} characters')

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'voice-samples-out')
