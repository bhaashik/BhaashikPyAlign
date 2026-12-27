"""Local bilingual review workspace."""
from importlib.resources import files


def asset(name):
    mime = {
        "index.html": "text/html",
        "review.css": "text/css",
        "structure.mjs": "text/javascript",
        "storage.mjs": "text/javascript",
        "calibrate.mjs": "text/javascript",
        "comparison.mjs": "text/javascript",
        "adjudication.mjs": "text/javascript",
        "app.mjs": "text/javascript",
        "model.mjs": "text/javascript",
    }[name]
    return files(__package__).joinpath(name).read_bytes(), mime + "; charset=utf-8"
