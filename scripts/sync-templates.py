#!/usr/bin/env python3
"""Community Applications reads the Unraid templates from this repository, but each app keeps its own template in
its own repository. This copies the newest one of each here. What was added here for Community Applications and is
missing in the app's copy stays: the TemplateURL pointing here, ReadMe, Requires, and a "Before you install"
warning at the start of the Overview."""
import re, sys, urllib.request, xml.dom.minidom, pathlib

RAW = 'https://raw.githubusercontent.com/bdlnaredi/{}'
APPS = {  # the template here: where the app keeps it
    'goatmediastackarr.xml': 'goatmediastackarr/main/unraid/goatmediastackarr.xml',
    'bahi.xml': 'bahi/main/unraid/bahi.xml',
    'sasta.xml': 'sasta/main/unraid/sasta.xml',
    'stasharr.xml': 'stasharr/main/unraid/stasharr.xml',
    'photos.xml': 'Photos/main/unraid/templates/photos.xml',
    'photos-ml.xml': 'Photos/main/unraid/templates/photos-ml.xml',
    'photos-postgres.xml': 'Photos/main/unraid/templates/photos-postgres.xml',
    'photos-redis.xml': 'Photos/main/unraid/templates/photos-redis.xml',
}
HERE = pathlib.Path(__file__).resolve().parent.parent / 'unraid'

def tag(x, name):
    m = re.search(r'<%s>(.*?)</%s>' % (name, name), x, re.S)
    return m.group(1) if m else None

def put(x, name, value, after='Project'):
    if tag(x, name) is not None:
        return re.sub(r'<%s>.*?</%s>' % (name, name), lambda _: '<%s>%s</%s>' % (name, value, name), x, count=1, flags=re.S)
    m = re.search(r'(\n[ \t]*)<%s>.*?</%s>' % (after, after), x, re.S) or re.search(r'(\n[ \t]*)<Overview>', x)
    pad = m.group(1) if m else '\n  '
    i = m.end() if m and m.group(0).startswith(pad + '<%s>' % after) else (m.start() if m else x.index('</Container>'))
    return x[:i] + '%s<%s>%s</%s>' % (pad, name, value, name) + x[i:]

def merge(new, old):
    if old is None:
        return new
    if tag(old, 'TemplateURL') and 'bdlnaredi/mediahub/' in tag(old, 'TemplateURL'):
        new = put(new, 'TemplateURL', tag(old, 'TemplateURL'))
    for name in ('ReadMe', 'Requires'):
        if tag(new, name) is None and tag(old, name) is not None:
            new = put(new, name, tag(old, name))
    ov_old, ov_new = tag(old, 'Overview') or '', tag(new, 'Overview') or ''
    warn = re.match(r'\s*(\[b\]Before you install:.*?\[/b\]\s*)', ov_old, re.S)
    if warn and 'Before you install' not in ov_new:
        new = put(new, 'Overview', warn.group(1) + ov_new)
    return new

changed = []
for here, src in APPS.items():
    try:
        new = urllib.request.urlopen(RAW.format(src), timeout=30).read().decode('utf-8')
        xml.dom.minidom.parseString(new.encode('utf-8'))
    except Exception as e:
        print(f'{here}: skipped ({e})'); continue
    p = HERE / here
    old = p.read_text(encoding='utf-8') if p.exists() else None
    out = merge(new, old)
    xml.dom.minidom.parseString(out.encode('utf-8'))
    if out != old:
        p.write_text(out, encoding='utf-8'); changed.append(here)
print('Updated: ' + (', '.join(changed) if changed else 'nothing'))
