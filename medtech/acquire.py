"""Download publisher originals on demand and stage reviewable PDF page text."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

from medtech.build import load_catalog

MAX_BYTES = 60 * 1024 * 1024


def extract_pages(target, directory):
    command = shutil.which("pdftotext")
    if command:
        with tempfile.TemporaryDirectory(dir=directory) as workspace:
            output = Path(workspace).resolve() / "pages.txt"
            try:
                subprocess.run(
                    [command, "-layout", "-enc", "UTF-8", str(target.resolve()), str(output)],
                    check=True, capture_output=True,
                )
            except subprocess.CalledProcessError:
                pass
            else:
                return output.read_text(encoding="utf-8").split("\f")[:-1], "pdftotext -layout"
    from pypdf import PdfReader

    return [page.extract_text(extraction_mode="layout") for page in PdfReader(target).pages], "pypdf layout"


def stage(source, directory, local=None):
    url = source["url"]
    suffix = ".docx" if url.endswith(".docx") else ".pdf"
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / (source["id"] + suffix)
    if local:
        if local.stat().st_size > MAX_BYTES:
            raise ValueError("Source exceeded download size limit")
        raw = local.read_bytes()
    else:
        request = Request(url, headers={"User-Agent": "MedTechTenderIntelligence/1.0"})
        with urlopen(request, timeout=30) as response:
            raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES or not raw.startswith(b"%PDF-" if suffix == ".pdf" else b"PK"):
        raise ValueError(f"Unexpected download format or size for {source['id']}")
    observed = hashlib.sha256(raw).hexdigest()
    if source["sha256"] and observed != source["sha256"]:
        raise ValueError(f"Publisher bytes changed for {source['id']}: {observed}")
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(raw)
    temporary.replace(target)
    manifest = {"source": source["id"], "url": url, "sha256": observed, "pages": []}
    if suffix == ".pdf":
        pages, manifest["extractor"] = extract_pages(target, directory)
        if source["pages"] and len(pages) != source["pages"]:
            raise ValueError(f"Unexpected page count for {source['id']}: {len(pages)}")
        for page, body in enumerate(pages, 1):
            manifest["pages"].append({
                "page": page, "text": body.strip(),
                "route": "review text" if body.strip() else "visual transcription required",
            })
    else:
        manifest["extractor"] = "manual review"
    (directory / f"{source['id']}.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("--directory", type=Path, default=Path(".cache/raw"))
    parser.add_argument("--local", type=Path)
    options = parser.parse_args()
    sources = {s["id"]: s for s in load_catalog()["sources"]}
    selected = sources.get(options.source)
    if not selected or not selected["url"].lower().endswith((".pdf", ".docx")):
        parser.error("Select a document source with a PDF or DOCX URL")
    staged = stage(selected, options.directory, options.local)
    print(f"{staged['source']} · {staged['sha256']} · {len(staged['pages'])} PDF pages")
