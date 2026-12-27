"""Job Hunt: per-user job applications, plus spreadsheet import and CSV export."""
import csv
import io
import re
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from psycopg2.extras import execute_values
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

import importer
from auth import current_user
from db import cursor
from validators import clean_email, clean_website

Location = Literal["global", "local"]
JobStatus = Literal["not_applied", "applied", "emailed", "followed_up", "replied", "interview", "rejected", "dead_lead"]

router = APIRouter(prefix="/api/jobs", dependencies=[Depends(current_user)])


class JobFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    years_asked: Optional[str] = None
    pay: Optional[str] = None
    source: Optional[str] = None
    link: Optional[str] = None
    contact: Optional[str] = None
    founder: Optional[str] = None
    founder_email: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("years_asked", "pay", "source", "contact", "founder", "notes")
    @classmethod
    def _text(cls, v):
        return v.strip() or None if v else None

    @field_validator("link")
    @classmethod
    def _link(cls, v):
        return clean_website(v)

    @field_validator("founder_email")
    @classmethod
    def _email(cls, v):
        return clean_email(v)

def _required(v):
    if v is None or not v.strip():
        raise ValueError("required")
    return v.strip()


class JobIn(JobFields):
    company: str
    role: str
    location: Location = "global"
    status: JobStatus = "not_applied"

    _names = field_validator("company", "role")(_required)


class JobPatch(JobFields):
    company: Optional[str] = None
    role: Optional[str] = None
    location: Optional[Location] = None
    status: Optional[JobStatus] = None

    # Runs only when the field is sent, so an explicit null is rejected rather than hitting NOT NULL.
    _names = field_validator("company", "role")(_required)

    @field_validator("location", "status")
    @classmethod
    def _not_null(cls, v):
        if v is None:
            raise ValueError("required")
        return v


@router.get("")
def list_jobs(user: dict = Depends(current_user)):
    with cursor() as cur:
        cur.execute("SELECT * FROM job_applications WHERE user_id=%s ORDER BY created_at DESC, id", (user["id"],))
        return cur.fetchall()


@router.post("", status_code=201)
def create_job(body: JobIn, user: dict = Depends(current_user)):
    data = {**body.model_dump(), "user_id": user["id"]}
    with cursor() as cur:
        cur.execute(
            f"INSERT INTO job_applications ({','.join(data)}) VALUES ({','.join(['%s'] * len(data))}) RETURNING *",
            list(data.values()),
        )
        return cur.fetchone()


@router.put("/{jid}")
def update_job(jid: int, body: JobPatch, user: dict = Depends(current_user)):
    data = body.model_dump(exclude_unset=True)
    if not data:
        raise HTTPException(400, "nothing to update")
    sets, args = [f"{k}=%s" for k in data], list(data.values())
    with cursor() as cur:
        cur.execute(
            f"UPDATE job_applications SET {','.join(sets)}, updated_at=now() WHERE id=%s AND user_id=%s RETURNING *",
            [*args, jid, user["id"]],
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(404, "not found")
    return row


@router.delete("/{jid}", status_code=204)
def delete_job(jid: int, user: dict = Depends(current_user)):
    with cursor() as cur:
        cur.execute("DELETE FROM job_applications WHERE id=%s AND user_id=%s", (jid, user["id"]))
    return Response(status_code=204)


HEADERS = {
    "company": "company", "role": "role", "location": "location", "location_wording": "location",
    "years_asked": "years_asked", "pay": "pay", "source": "source", "link": "link",
    "contact": "contact", "contact_in_post": "contact", "status": "status",
    "founder_/_cto": "founder", "founder": "founder", "founder_email": "founder_email",
    "notes": "notes",
}


# (header, column). Headers are ones the import accepts, so an export can be re-imported.
EXPORT_COLUMNS = [
    ("Company", "company"), ("Role", "role"), ("Location wording", "location"), ("Years asked", "years_asked"),
    ("Pay", "pay"), ("Source", "source"), ("Link", "link"), ("Contact in post", "contact"), ("Status", "status"),
    ("Founder / CTO", "founder"), ("Founder email", "founder_email"),
    ("Notes", "notes"),
]


def _export_value(column, value):
    if column == "location":
        return value.capitalize()
    if column == "status":
        return value.replace("_", " ").capitalize()
    return importer._safe_cell(value)


@router.get("/export")
def export_jobs(user: dict = Depends(current_user)):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([header for header, _ in EXPORT_COLUMNS])
    for job in list_jobs(user):
        w.writerow([_export_value(c, job[c]) for _, c in EXPORT_COLUMNS])
    return Response(
        "\ufeff" + buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="jobs-{datetime.now():%Y-%m-%d}.csv"'},
    )


def _from_sheet(raw: dict) -> dict:
    """Map sheet values onto the table's: free-text location, status labels."""
    data = {k: v for k, v in raw.items() if v != ""}
    wording = data.get("location", "").lower()
    data["location"] = "global" if re.search(r"global|worldwide|anywhere", wording) else "local"
    if "status" in data:
        data["status"] = data["status"].lower().replace(" ", "_")
    return data


def _key(job: dict):
    return job["link"] or (job["company"].lower(), job["role"].lower())


# Header -> (required, example, hint), for the import dialog and the sample file.
IMPORT_HINTS = {
    "Company": (True, "Acme", "Company name"),
    "Role": (True, "Backend Engineer", "Job title"),
    "Location wording": (False, "Global", "Global, worldwide or anywhere become Global; other text becomes Local"),
    "Years asked": (False, "3", "Free text"),
    "Pay": (False, "$4k/month", "Free text"),
    "Source": (False, "Remotive", "Free text"),
    "Link": (False, "https://example.com/jobs/1", "Domain or URL, or blank"),
    "Contact in post": (False, "hiring@example.com", "Free text"),
    "Status": (False, "Not applied", "Not applied, Applied, Emailed, Followed up, Replied, Interview, Rejected, Dead lead"),
    "Founder / CTO": (False, "Sam Lee", "Free text"),
    "Founder email": (False, "sam@example.com", "Valid email or blank"),
    "Notes": (False, "Referral from a friend", "Free text"),
}


def _load_import(file: UploadFile, user_id: int) -> list[dict]:
    """Parse + validate an uploaded file. Bad file -> 400; bad rows are reported, not raised."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in importer.EXTENSIONS:
        raise HTTPException(400, "Only .csv and .xlsx files are supported")
    blob = file.file.read(importer.MAX_BYTES + 1)
    if len(blob) > importer.MAX_BYTES:
        raise HTTPException(400, "File too large")
    try:
        grid = importer._read_csv(blob) if ext == ".csv" else importer._read_xlsx(blob)
    except importer.ImportFormatError as e:
        raise HTTPException(400, str(e))
    if not grid:
        raise HTTPException(400, "File is empty")
    header = [HEADERS.get(importer.norm_header(h)) for h in grid[0]]
    if "company" not in header or "role" not in header:
        raise HTTPException(400, "First row must include Company and Role columns")
    body = [(n, r) for n, r in enumerate(grid[1:], start=2) if any(r)]
    if not body:
        raise HTTPException(400, "No data rows found under the header")
    if len(body) > importer.MAX_ROWS:
        raise HTTPException(400, f"Too many rows. Max {importer.MAX_ROWS} per import")

    with cursor() as cur:
        cur.execute("SELECT company, role, link FROM job_applications WHERE user_id=%s", (user_id,))
        seen = {_key(r) for r in cur.fetchall()}
    out = []
    for rownum, row in body:
        raw = {h: v for h, v in zip(header, row) if h}
        try:
            job = JobIn(**_from_sheet(raw)).model_dump()
        except ValidationError as e:
            errors = [f"{err['loc'][-1]}: {err['msg'].replace('Value error, ', '')}" for err in e.errors()]
            out.append({"row": rownum, "job": None, "errors": errors, "duplicate": False})
            continue
        out.append({"row": rownum, "job": job, "errors": [], "duplicate": _key(job) in seen})
        seen.add(_key(job))
    return out


@router.get("/import/spec")
def import_spec():
    columns = [{"name": n, "required": r, "example": e, "hint": h} for n, (r, e, h) in IMPORT_HINTS.items()]
    return {"columns": columns, "max_rows": importer.MAX_ROWS, "max_mb": importer.MAX_BYTES // 1024 // 1024}


@router.get("/import/template")
def import_template():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(IMPORT_HINTS)
    w.writerow([example for _, example, _ in IMPORT_HINTS.values()])
    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="jobs-template.csv"'},
    )


@router.post("/import/preview")
def import_preview(file: UploadFile, user: dict = Depends(current_user)):
    rows = _load_import(file, user["id"])
    bad = [r for r in rows if r["errors"]]
    sample = [r for r in rows if not r["errors"]][:10]
    return {
        "total": len(rows),
        "valid": sum(1 for r in rows if not r["errors"] and not r["duplicate"]),
        "duplicates": sum(1 for r in rows if r["duplicate"]),
        "invalid": len(bad),
        # keyed by header name, which is what the dialog's columns are called
        "sample": [
            {
                "row": r["row"],
                "duplicate": r["duplicate"],
                "data": {h: None if r["job"][c] is None else _export_value(c, r["job"][c]) for h, c in EXPORT_COLUMNS},
            }
            for r in sample
        ],
        "errors": [{"row": r["row"], "messages": r["errors"]} for r in bad[:100]],
    }


@router.post("/import", status_code=201)
def import_jobs(file: UploadFile, user: dict = Depends(current_user)):
    """Inserts valid rows not already present. Columns the table does not have are ignored."""
    rows = _load_import(file, user["id"])
    good = [{**r["job"], "user_id": user["id"]} for r in rows if not r["errors"] and not r["duplicate"]]
    if good:
        cols = list(good[0])
        with cursor() as cur:
            execute_values(
                cur,
                f"INSERT INTO job_applications ({','.join(cols)}) VALUES %s",
                [[d[c] for c in cols] for d in good],
            )
    return {
        "imported": len(good),
        "skipped_duplicates": sum(1 for r in rows if r["duplicate"]),
        "skipped_invalid": sum(1 for r in rows if r["errors"]),
    }
