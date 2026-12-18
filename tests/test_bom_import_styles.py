"""Hand-written real-world styles of BOM files (tests/fixtures/bom/styles), independent of the tests/bomgen corpus.

`make_styles.py` there writes the files and `expected.json`: for every file the quantity and a part-number fragment of each
line the importer must return (excluded lines left out), in order.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from partscan.bom.spreadsheet import ImportProblem, import_bom

STYLES = Path(__file__).parent / "fixtures" / "bom" / "styles"
CASES = json.loads((STYLES / "expected.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["file"])
def test_style_is_read_as_the_person_meant_it(case: dict) -> None:
    result = import_bom((STYLES / case["file"]).read_bytes())
    got = [(ln["qty"], ln["query"]) for ln in result["lines"] if not ln["excluded"]]
    assert len(got) == len(case["expected"]), (case["note"], got)
    for (qty, fragment), (g_qty, g_query) in zip(case["expected"], got):
        assert g_qty == qty and fragment.lower() in g_query.lower(), (case["note"], got)


# --- Layouts and files found by the independent verifier (run 14) ---------------------------------
def _csv(text: str) -> dict:
    return import_bom(text.encode("utf-8"))


@pytest.mark.parametrize("text, expect", [
    ("Name,Value,Qty\nResistor,10k,2\nResistor,4.7k,5\nResistor,100k,3\nCapacitor,100nF,1\n",
     [(2, "10k"), (5, "4.7k"), (3, "100k"), (1, "100nF")]),
    ("Component,Value,Footprint,Qty\nResistor,10k,0805,2\nResistor,4.7k,0603,5\n", [(2, "10k"), (5, "4.7k")]),
    ("نام کالا,مقدار,تعداد\nمقاومت,10k,2\nمقاومت,4.7k,5\n", [(2, "10k"), (5, "4.7k")]),
    ("Name,Description,Qty\nVoltage regulator,LM7805 5V TO-220,2\nTimer,NE555P timer,3\n", [(2, "LM7805"), (3, "NE555P")]),
])
def test_a_name_column_never_hides_the_value_or_description_column(text: str, expect: list) -> None:
    got = [(ln["qty"], ln["query"]) for ln in _csv(text)["lines"]]
    assert [q for q, _ in got] == [q for q, _ in expect]
    for (_, fragment), (_, query) in zip(expect, got):
        assert fragment.lower() in query.lower(), got


def test_group_labels_with_digits_stay_labels_when_the_sheet_has_several_columns() -> None:
    result = _csv("Part,Qty\nSection2,\nNE555P,2\nLM7805,1\nGroup1,\nBC547,3\nRev2,\n")
    assert [(ln["qty"], ln["query"]) for ln in result["lines"]] == [(2, "NE555P"), (1, "LM7805"), (3, "BC547")]


def _ods(rows_xml: str) -> bytes:
    import io
    import zipfile

    body = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
            'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
            'office:version="1.2"><office:body><office:spreadsheet><table:table table:name="BOM">' + rows_xml
            + "</table:table></office:spreadsheet></office:body></office:document-content>")
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet", compress_type=zipfile.ZIP_STORED)
        z.writestr("content.xml", body)
        z.writestr("META-INF/manifest.xml", '<?xml version="1.0" encoding="UTF-8"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.spreadsheet"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/></manifest:manifest>')
    return out.getvalue()


def test_an_ods_that_repeats_a_data_row_a_million_times_is_refused_before_it_is_read() -> None:
    cells = "".join('<table:table-cell office:value-type="string"><text:p>NE555P</text:p></table:table-cell>' for _ in range(59))
    bomb = _ods(f'<table:table-row table:number-rows-repeated="1048575">{cells}</table:table-row>')
    with pytest.raises(ImportProblem) as exc:
        import_bom(bomb)
    assert exc.value.code == "import_too_many_rows"


def test_an_ods_padded_with_empty_repeated_rows_is_still_read() -> None:
    row = '<table:table-row><table:table-cell office:value-type="string"><text:p>NE555P</text:p></table:table-cell></table:table-row>'
    pad = '<table:table-row table:number-rows-repeated="1048000"><table:table-cell table:number-columns-repeated="1024"/></table:table-row>'
    assert [ln["query"] for ln in import_bom(_ods(row + pad))["lines"]] == ["NE555P"]


def test_an_xlsx_with_one_cell_in_the_far_corner_is_refused_with_a_code() -> None:
    import io

    import openpyxl

    wb = openpyxl.Workbook()
    wb.active["BG1048576"] = "x"
    out = io.BytesIO()
    wb.save(out)
    with pytest.raises(ImportProblem) as exc:
        import_bom(out.getvalue())
    assert exc.value.code == "import_too_many_rows"


@pytest.mark.parametrize("attribute", [
    'table:number-rows-repeated="1048575"',
    "table:number-rows-repeated='1048575'",
    'table:number-rows-repeated = "1048575"',
])
def test_the_ods_row_guard_does_not_depend_on_how_the_attribute_is_written(attribute: str) -> None:
    cells = "".join('<table:table-cell office:value-type="string"><text:p>NE555P</text:p></table:table-cell>' for _ in range(59))
    with pytest.raises(ImportProblem) as exc:
        import_bom(_ods(f"<table:table-row {attribute}>{cells}</table:table-row>"))
    assert exc.value.code == "import_too_many_rows"


def test_the_ods_row_guard_ignores_whitespace_and_counts_many_repeated_rows() -> None:
    cell = '<table:table-cell office:value-type="string"><text:p>NE555P</text:p></table:table-cell>'
    far = '<table:table-row table:number-rows-repeated="1048575">' + " " * 6000 + cell + "</table:table-row>"
    with pytest.raises(ImportProblem):
        import_bom(_ods(far))
    many = "".join(f'<table:table-row table:number-rows-repeated="4999">{cell}</table:table-row>' for _ in range(6))
    with pytest.raises(ImportProblem):
        import_bom(_ods(many))


def test_the_xlsx_guard_does_not_trust_the_dimension_tag() -> None:
    import io
    import zipfile

    import openpyxl

    wb = openpyxl.Workbook()
    wb.active["BG1048576"] = "x"
    out = io.BytesIO()
    wb.save(out)
    src = zipfile.ZipFile(io.BytesIO(out.getvalue()))
    forged = io.BytesIO()
    with zipfile.ZipFile(forged, "w", zipfile.ZIP_DEFLATED) as z:
        for info in src.infolist():
            blob = src.read(info.filename)
            if info.filename == "xl/worksheets/sheet1.xml":
                import re

                blob = re.sub(rb"<dimension[^>]*/>", b'<dimension ref="A1:B2"/>', blob)
            z.writestr(info.filename, blob)
    with pytest.raises(ImportProblem) as exc:
        import_bom(forged.getvalue())
    assert exc.value.code == "import_too_many_rows"
