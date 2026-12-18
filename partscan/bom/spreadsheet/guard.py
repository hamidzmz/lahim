"""Decide what a file is from its bytes, and refuse hostile archives before any parser sees them (spec section 5, stage 1).

The extension and the browser's content type are never trusted. Every refusal is an ImportProblem with a stable code.
"""

from __future__ import annotations

import io
import zipfile

MAX_FILE = 5 * 1024 * 1024
MAX_ENTRIES = 2000
MAX_UNCOMPRESSED = 50 * 1024 * 1024
MAX_RATIO = 100
SMALL_ARCHIVE = 5 * 1024 * 1024  # a high ratio only matters once the content is big


class ImportProblem(Exception):
    def __init__(self, code: str, *, field: str | None = "file", message: str = "", status: int = 400) -> None:
        super().__init__(f"{code}: {message}")
        self.code, self.field, self.message, self.status = code, field, message or code.replace("_", " "), status


def sniff(data: bytes) -> str:
    """"xlsx" (also xlsm), "ods", "xls", or "text". Raises ImportProblem for anything else."""
    if not data:
        raise ImportProblem("import_empty_file")
    if len(data) > MAX_FILE:
        raise ImportProblem("import_file_too_large", status=413)
    if data[:4] == b"PK\x03\x04":
        return _zip_kind(data)
    if data[:4] == bytes.fromhex("d0cf11e0"):
        return "xls"  # also how an encrypted OOXML workbook looks; the reader reports the password
    if data[:5] == b"%PDF-" or data[:2] == b"MZ" or data[:4] in (b"\x89PNG", b"GIF8", b"\xff\xd8\xff\xe0", b"\xff\xd8\xff\xe1"):
        raise ImportProblem("import_unsupported_type")
    if _binary(data):
        raise ImportProblem("import_unsupported_type")
    return "text"


def _binary(data: bytes) -> bool:
    sample = data[:4096]
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):  # UTF-16 text has NULs by design
        return False
    if b"\x00" in sample:
        return True
    control = sum(1 for b in sample if b < 9 or 13 < b < 32)
    return control / max(1, len(sample)) > 0.02


def _zip_kind(data: bytes) -> str:
    z = open_zip(data)
    names = set(z.namelist())
    if "xl/workbook.xml" in names:
        return "xlsx"
    if "content.xml" in names and "mimetype" in names and z.read("mimetype").startswith(b"application/vnd.oasis.opendocument.spreadsheet"):
        return "ods"
    raise ImportProblem("import_unsupported_type")


def open_zip(data: bytes) -> zipfile.ZipFile:
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        infos = z.infolist()
    except (zipfile.BadZipFile, OSError, ValueError, KeyError) as exc:
        raise ImportProblem("import_corrupt", message=str(exc)) from None
    if len(infos) > MAX_ENTRIES:
        raise ImportProblem("import_unsafe", message=f"{len(infos)} archive entries")
    total = sum(i.file_size for i in infos)
    if total > MAX_UNCOMPRESSED:
        raise ImportProblem("import_unsafe", message=f"{total} bytes uncompressed")
    if total > SMALL_ARCHIVE and total / max(1, len(data)) > MAX_RATIO:
        raise ImportProblem("import_unsafe", message=f"compression ratio {total // max(1, len(data))}")
    for info in infos:
        if info.filename.endswith((".xml", ".rels")):
            try:
                head = z.open(info.filename).read(4096)
            except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError) as exc:
                raise ImportProblem("import_corrupt", message=str(exc)) from None
            if b"<!DOCTYPE" in head or b"<!ENTITY" in head:
                raise ImportProblem("import_unsafe", message=f"entity declaration in {info.filename}")
    return z
