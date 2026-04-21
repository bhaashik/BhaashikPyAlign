# Django Host Bridge

`BhaashikPyAlign` can be mounted into `DjangoCoreExtensibleProject` as a plugin
app instead of embedding Django-specific hosting logic into the alignment
library itself.

Current plugin app:

- app: `bhaashik.align.web.django`
- urls: `bhaashik.align.web.django.urls`
- recommended mount prefix: `tools/align`

Example host wiring:

```bash
export DCE_PLUGIN_APPS="bhaashik.align.web.django"
export DCE_PLUGIN_URLS="tools/align=bhaashik.align.web.django.urls"
export PYTHONPATH="../BhaashikPyAlign/src/current:../BhaashikPyAlign/src/legacy${PYTHONPATH:+:$PYTHONPATH}"
python manage.py runserver
```

This bridge exposes:

- an HTML dashboard at `/tools/align/`
- JSON overview at `/tools/align/overview.json`
- sample alignment data at `/tools/align/sample-alignment/`
- corpus preview data at `/tools/align/corpus-preview/`

Desktop wrapping remains a `BhaashikPyClient` responsibility. The Django host
is for web aggregation; the desktop shell should keep going through PyClient.
