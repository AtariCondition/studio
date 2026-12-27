# Pilot delivery — example-project v001

Frozen from sq010/sh0020 edit/master v001 (1080x1920 square pixels, 24 fps, 144 frames, 6.000 s). The master is a byte-identical copy.
NOTE: structural fixture — all media is synthetic ffmpeg output derived from pinned inputs;
no generative model was used.

## Folder-only verification (needs ONLY this folder)

    python3 - <<'EOF'
    import json, hashlib, pathlib
    d = json.load(open('delivery.json'))
    for c in d['contents']:
        p = pathlib.Path(c['path'])
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        print('OK  ' if h == c['sha256'] and p.stat().st_size == c['bytes'] else 'FAIL', c['path'])
    EOF

The studio's own recipient checker (verify_delivery.py, not shipped in this package) does the
same plus an inventory check; the studio validator (`validate.py <project> --level L2`) does
the full source/conform verification against the project.
