"""Export only the three pending Hindi development queues for private evaluation."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED


def encode(record):
    return (json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n").encode()


def export(root, output):
    original = json.loads((root / "manifest.json").read_bytes())
    if original["format"] != "bhaashik.review-batches/1" or not original["plan_sha256"]:
        raise ValueError("Expected frozen review queues")
    files = {}
    for src in ("bho_Deva", "mai_Deva", "mag_Deva"):
        name = src + "-hin_Deva/dev-pending.jsonl"
        raw = (root / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != original["sha256"][name]:
            raise ValueError("Queue checksum mismatch")
        rows = []
        for line in raw.splitlines():
            r = json.loads(line)
            if (r["source_lang"], r["target_lang"]) != (src, "hin_Deva"):
                raise ValueError("Wrong route")
            item = {
                k: r[k]
                for k in (
                    "id",
                    "source",
                    "target",
                    "source_lang",
                    "target_lang",
                    "document_id",
                )
            }
            info = r.get("parallel") or {}
            if "flags" in info:
                item["parallel"] = {"flags": info["flags"]}
                if info.get("direction"):
                    item["parallel"]["direction"] = {
                        "label": info["direction"]["label"]
                    }
            rows.append(encode(item))
        if not rows:
            raise ValueError("Empty development queue")
        files[name] = b"".join(rows)
    files["manifest.json"] = encode(
        dict(
            format=original["format"],
            plan_sha256=original["plan_sha256"],
            sha256={n: hashlib.sha256(b).hexdigest() for n, b in files.items()},
        )
    )
    with ZipFile(output, "x") as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    export(**vars(parser.parse_args()))
