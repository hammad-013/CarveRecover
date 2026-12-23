import html
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import Candidate, Scan

_LIMITATIONS = [
    "Fragmented files whose pieces are stored non-contiguously cannot be rebuilt; only the first fragment is carved.",
    "Data overwritten by the filesystem after deletion is unrecoverable.",
    "File types without a reliable footer marker (e.g. BMP, ELF, PE) may have size-guessed extents that are too large or too small.",
    "Embedded files (such as thumbnails inside JPEG or images inside PDF) can produce nested or duplicate candidates.",
    "Original filenames, directory paths, and timestamps are not recovered; carved files are assigned random storage names.",
    "A structurally valid file does not prove the content is the original file; only a hash match against a known original does.",
    "Entropy values are a statistical hint only; encrypted data and compressed data produce similar high-entropy readings.",
    "Only a capped sample of rejected candidates is listed; the rejected_total counter reflects all rejections.",
    "Carved files are stored without their original metadata; tool-imposed size limits may exclude very large files.",
]


def build_report(db: Session, scan: Scan) -> dict:
    image = scan.image

    if image.sha256_after is None:
        integrity = "unknown"
    elif image.sha256_after == image.sha256_before:
        integrity = "match"
    else:
        integrity = "MISMATCH"

    candidates = (
        db.query(Candidate)
        .filter(Candidate.scan_id == scan.id)
        .order_by(Candidate.start_offset)
        .all()
    )

    status_counts: dict[str, int] = {}
    candidate_rows = []
    for c in candidates:
        status_counts[c.status] = status_counts.get(c.status, 0) + 1
        rec = c.recovered
        candidate_rows.append({
            "type": c.file_type,
            "start_offset": c.start_offset,
            "start_offset_hex": hex(c.start_offset),
            "end_offset": c.end_offset,
            "end_offset_hex": hex(c.end_offset),
            "size_bytes": c.size_bytes,
            "status": c.status,
            "note": c.note,
            "sha256": rec.sha256 if rec else None,
            "sha512": rec.sha512 if rec else None,
        })

    summary = dict(status_counts)
    summary["rejected_total"] = scan.rejected_total

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "image": {
            "filename": image.filename,
            "size_bytes": image.size_bytes,
            "sha256_before": image.sha256_before,
            "sha256_after": image.sha256_after,
            "integrity": integrity,
        },
        "scan": {
            "id": scan.id,
            "status": scan.status,
            "types": scan.types,
            "sector_aligned": scan.sector_aligned,
            "max_file_size": scan.max_file_size,
            "duration_ms": scan.duration_ms,
            "limit_reached": scan.limit_reached,
        },
        "summary": summary,
        "candidates": candidate_rows,
        "limitations": _LIMITATIONS,
    }


def _e(value) -> str:
    return html.escape(str(value), quote=True)


def render_html(report: dict) -> str:
    img = report["image"]
    sc = report["scan"]
    summary = report["summary"]
    candidates = report["candidates"]
    rejected_total = summary.get("rejected_total", 0)
    rejected_shown = summary.get("rejected", 0)

    rows = []
    for c in candidates:
        rows.append(
            f"<tr><td>{_e(c['type'])}</td>"
            f"<td>{_e(c['start_offset'])}</td><td>{_e(c['start_offset_hex'])}</td>"
            f"<td>{_e(c['end_offset'])}</td><td>{_e(c['end_offset_hex'])}</td>"
            f"<td>{_e(c['size_bytes'])}</td><td>{_e(c['status'])}</td>"
            f"<td>{_e(c['note'])}</td>"
            f"<td>{_e(c['sha256'] or '')}</td></tr>"
        )

    lim_items = "".join(f"<li>{_e(l)}</li>" for l in report["limitations"])

    rejected_note = ""
    if rejected_total > 0:
        rejected_note = f"<p>showing {_e(rejected_shown)} of {_e(rejected_total)} rejected</p>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>CarveRecover Report — Scan {_e(sc['id'])}</title>
<style>
body{{font-family:monospace;margin:2em}}
table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #ccc;padding:4px 8px;text-align:left}}
th{{background:#f0f0f0}}
</style>
</head>
<body>
<h1>CarveRecover Report</h1>
<p>Generated: {_e(report['generated_at'])}</p>

<h2>Image</h2>
<table>
<tr><th>Filename</th><td>{_e(img['filename'])}</td></tr>
<tr><th>Size (bytes)</th><td>{_e(img['size_bytes'])}</td></tr>
<tr><th>SHA-256 before</th><td>{_e(img['sha256_before'])}</td></tr>
<tr><th>SHA-256 after</th><td>{_e(img['sha256_after'] or 'n/a')}</td></tr>
<tr><th>Integrity</th><td>{_e(img['integrity'])}</td></tr>
</table>

<h2>Scan</h2>
<table>
<tr><th>ID</th><td>{_e(sc['id'])}</td></tr>
<tr><th>Status</th><td>{_e(sc['status'])}</td></tr>
<tr><th>Types</th><td>{_e(', '.join(sc['types']))}</td></tr>
<tr><th>Sector aligned</th><td>{_e(sc['sector_aligned'])}</td></tr>
<tr><th>Max file size</th><td>{_e(sc['max_file_size'])}</td></tr>
<tr><th>Duration (ms)</th><td>{_e(sc['duration_ms'])}</td></tr>
<tr><th>Limit reached</th><td>{_e(sc['limit_reached'])}</td></tr>
</table>

<h2>Summary</h2>
<table>
{"".join(f"<tr><th>{_e(k)}</th><td>{_e(v)}</td></tr>" for k, v in summary.items())}
</table>
{rejected_note}

<h2>Candidates</h2>
<table>
<tr><th>Type</th><th>Start</th><th>Start (hex)</th><th>End</th><th>End (hex)</th>
<th>Size</th><th>Status</th><th>Note</th><th>SHA-256</th></tr>
{"".join(rows)}
</table>

<h2>Limitations</h2>
<ul>{lim_items}</ul>
</body>
</html>"""
