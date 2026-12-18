#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the controlled, synthetic Office benchmark corpus.

The script writes only the files under ../01_corpus relative to this script.
All dates, names, amounts, specifications and transactions are fictional.
"""

from __future__ import annotations

import csv
import hashlib
import html
import io
import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence


FIXTURE_LABEL = "SYNTHETIC BENCHMARK FIXTURE — 非真實資料"
FIXED_DT = datetime(2026, 12, 1, 0, 0, 0)
FIXED_ISO = "2026-12-01T00:00:00Z"
FIXED_EPOCH = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp())
FIXED_ZIP_DT = (2026, 12, 1, 0, 0, 0)

# ReportLab reads SOURCE_DATE_EPOCH when invariant mode is enabled.
os.environ["SOURCE_DATE_EPOCH"] = str(FIXED_EPOCH)

from docx import Document  # noqa: E402
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT  # noqa: E402
from docx.enum.text import WD_ALIGN_PARAGRAPH  # noqa: E402
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.shared import Cm, Pt, RGBColor  # noqa: E402
from openpyxl import Workbook  # noqa: E402
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402
from openpyxl.worksheet.worksheet import Worksheet  # noqa: E402
from reportlab import rl_config  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.enums import TA_CENTER, TA_LEFT  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.pdfbase import pdfmetrics  # noqa: E402
from reportlab.pdfbase.ttfonts import TTFont  # noqa: E402
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle  # noqa: E402


rl_config.invariant = 1

SCRIPT_DIR = Path(__file__).resolve().parent
BASE_DIR = SCRIPT_DIR.parent
CORPUS_DIR = BASE_DIR / "01_corpus"
MANIFEST_NAME = "CORPUS_MANIFEST.json"

if SCRIPT_DIR.name != "02_control" or CORPUS_DIR.name != "01_corpus":
    raise RuntimeError("Unexpected script location; refusing to write outside the designated paths.")


# ---------------------------------------------------------------------------
# Basic deterministic I/O helpers
# ---------------------------------------------------------------------------


def write_markdown(filename: str, body: str) -> None:
    content = f"{FIXTURE_LABEL}\n\n{body.strip()}\n"
    (CORPUS_DIR / filename).write_text(content, encoding="utf-8", newline="\n")


def fix_core_dates(core_xml: bytes) -> bytes:
    """Replace volatile OOXML created/modified values with a fixed timestamp."""
    result = core_xml
    for tag in (b"created", b"modified"):
        pattern = re.compile(
            rb"(<dcterms:" + tag + rb"\b[^>]*>)[^<]*(</dcterms:" + tag + rb">)"
        )
        result = pattern.sub(
            lambda match: match.group(1) + FIXED_ISO.encode("ascii") + match.group(2),
            result,
        )
    return result


def canonicalize_zip_bytes(blob: bytes) -> bytes:
    """Canonicalize OOXML ZIP metadata and compression for reproducible output."""
    source = zipfile.ZipFile(io.BytesIO(blob), "r")
    entries: list[tuple[str, bytes]] = []
    try:
        for info in source.infolist():
            if info.is_dir():
                continue
            data = source.read(info.filename)
            if info.filename == "docProps/core.xml":
                data = fix_core_dates(data)
            entries.append((info.filename, data))
    finally:
        source.close()

    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as target:
        for name, data in entries:
            info = zipfile.ZipInfo(filename=name, date_time=FIXED_ZIP_DT)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.internal_attr = 0
            info.extra = b""
            info.comment = b""
            target.writestr(
                info,
                data,
                compress_type=zipfile.ZIP_DEFLATED,
                compresslevel=9,
            )
    return output.getvalue()


# ---------------------------------------------------------------------------
# Markdown and CSV fixtures
# ---------------------------------------------------------------------------


def build_markdown_and_csv_fixtures() -> None:
    write_markdown(
        "00_README_SYNTHETIC.md",
        """
# 合成辦公語料包使用說明

本資料夾內所有檔案均為受控的合成測試資料，用於辦公文件處理與檢索情境之測試。所有公司、人名、單號、日期、金額、規格、地址與聯絡方式均為虛構，不含任何真實客戶、供應商或員工資料，亦不屬敏感資料。

## 資料性質

- 全部文件均為人工合成產生，無密碼保護，且不含外部連結。
- 文件刻意保留實務上可能並存的舊版、新版、供應商變更通知、待回報測試與跨專案資料。
- 使用時請依文件名稱、版本、日期、生效條件及適用範圍區分資料效力，勿將舊版或他案內容逕行套用。

## 檔案範圍

- `01` 至 `05`：北極星生活用品社需求背景、方案 C 規格版本、包材變更通知與樣品紀錄。
- `06` 至 `11`：報價、採購、請款、物流、出貨時程與測試進度。
- `90`、`91`：2025 年已歸檔舊專案及方案 B 之非現行資料，與方案 C 現行內容無關。
""",
    )

    write_markdown(
        "01_需求備忘_北極星方案.md",
        """
# 北極星生活用品社｜通路補貨專案需求備忘

- 文件日期：2026-11-03
- 文件性質：專案需求備忘（非規格書）
- 專案窗口：林書宜（虛構）
- 供應商窗口：周以安（虛構）

## 專案背景

北極星生活用品社為虛構的生活雜貨品牌，預計參與 2026 年冬季通路補貨。本次專案標的為「展示架方案 C」，需依公司核准之現行規格、包裝文件、測試進度與採購程序完成供貨準備。

## 通路時程

- 通路補貨上架日：2026-12-10
- 本日期為通路端補貨與陳列上架日期，到貨安排須配合此檔期。
- 若未能於檔期前完成到貨，通路將取消該次補貨安排；延後到貨不保留檔期。

## 專案範圍與文件原則

1. 展示架主體、層板、提把、彩盒與外箱均納入供貨範圍。
2. 本備忘僅說明專案背景與時程，不記載具體產品規格、包裝材質、付款條件或運輸費率。
3. 規格與包裝應查閱現行版本及後續有效之變更通知；已失效舊版不得作為供貨依據。
4. 樣品、測試、採購與出貨文件分別由對應權責單位維護，文件間如有版本差異，應依其生效日與適用範圍認定。
5. 本專案所有往來文件均為合成測試資料，不對應任何真實商業交易。
""",
    )

    write_markdown(
        "10_出貨時程.md",
        """
# 出貨時程｜北極星生活用品社 方案 C

- 專案：北極星生活用品社 展示架方案 C
- 貨物可出運日：2026-11-30
- 通路補貨截止／上架日：2026-12-10
- 文件用途：提供出貨時程基準與到貨期限判定規則

## 時程規則

1. 貨物於 2026-11-30 完成備貨並具備出運條件，該日為可出運日，並非通路到貨日。
2. 通路補貨截止日與上架日同為 2026-12-10；預估到貨日須不晚於 2026-12-10。
3. 延後到貨即錯過本次檔期：凡預估到貨日晚於 2026-12-10，通路端即無法完成補貨與上架，不另保留檔期。
4. 採用承運方案之 door-to-door 運輸日數時，按日曆日計算，自可出運日之次日起算第 1 日，第 N 日為預估到貨日；出運日當日不計入，例假日不另扣除。
5. 個別承運方案之預估到貨日，應按所選方案之 door-to-door 日數依前項規則推算。
""",
    )

    write_markdown(
        "11_測試進度.md",
        """
# 防潑水測試進度｜北極星生活用品社 方案 C

- 測試項目：防潑水測試
- 適用專案：北極星生活用品社 展示架方案 C
- 送樣日：2026-11-19
- 實驗室收件日：2026-11-21
- 預計回報日：2026-12-05
- 資料截至：2026-12-05

## 目前狀態

**截至 2026-12-05 尚未收到正式測試報告，尚無合格判定。**

實驗室原預計於 2026-12-05 回報測試結果；截至資料截止時點，正式報告尚未送達，因此目前尚無合格判定。

## 進度紀錄

| 日期 | 事項 | 狀態 |
| --- | --- | --- |
| 2026-11-19 | 送樣 | 已完成 |
| 2026-11-21 | 實驗室收件 | 已完成 |
| 2026-12-05 | 預計回報日 | 尚未收到正式測試報告；尚無合格判定 |

後續將於收到正式測試報告後更新本頁；在正式報告到件前，不作合格與否之認定。
""",
    )

    write_markdown(
        "90_歸檔_2025_舊專案.md",
        """
# 【已歸檔】海嶼生活 2025 秋季陳列架專案

> 已歸檔舊專案｜專案年度 2025｜與北極星生活用品社及方案 C 無關｜不得引用至現行專案

- 專案名稱：海嶼生活 2025 秋季陳列架（虛構）
- 專案年度：2025
- 歸檔日期：2026-01-15
- 歸檔狀態：已結案歸檔

## 舊專案資料（僅供歷史查閱）

| 欄位 | 2025 年歸檔值 |
| --- | --- |
| 展示架款式 | 舊款 H-2025 |
| 高度 | 90 cm |
| 層板 | 2 片 |
| 提把承重 | 5 kg |
| 彩盒用紙 | 300 gsm 灰底白板紙 |
| 採購數量 | 1,200 件 |
| 單價 | 新台幣 980 元 |
| 總額 | 新台幣 1,176,000 元 |
| 付款條件 | 驗收後月結 45 天 |
| 運輸方式 | 海運；15 元/kg；door-to-door 20 日 |
| 樣品單號 | SMP-250812 |

本頁為 2025 年已歸檔舊專案資料，所有數字均屬歷史歸檔內容，與 2026 年北極星生活用品社方案 C 無關，不得套用。
""",
    )

    write_markdown(
        "91_會議記錄_方案B.md",
        """
# 會議記錄｜北極星生活用品社 方案 B 檢討會

- 會議日期：2026-11-10
- 會議主題：展示架方案 B 備選規格、付款與運輸條件
- 主持人：陳柏宇（產品部，虛構）
- 出席者：許哲維（採購部，虛構）、周以安（供應商窗口，虛構）、吳佩澄（物流窗口，虛構）
- 紀錄：陳柏宇（虛構）

## 一、方案 B 規格

1. 方案 B 展示架高度為 100 cm。
2. 層板為 2 片。
3. 提把承重為 6 kg。
4. 方案 B 彩盒用紙暫定為 300 gsm 灰底白板紙。
5. 上列規格僅為方案 B 備選內容，不適用於其他方案。

## 二、付款條件

1. 供應商對方案 B 提出之付款條件為「驗收後月結 45 天」。
2. 採購部認為方案 B 尚未進入正式下單階段，付款條件僅列為備選條件。

## 三、運輸估算

1. 物流窗口對方案 B 提出海運估算：16 元/kg、燃油附加費 5%、最低收費新台幣 5,000 元、door-to-door 18 日。
2. 上列費率僅供方案 B 備選評估，不作為其他方案之運輸條件。

## 四、會議結論

1. 本會議僅討論方案 B 備選內容，結論僅適用於方案 B。
2. 方案 B 之後續規格、付款與運輸條件，以另行核定文件為準。
3. 本紀錄不變更其他方案之規格書、採購單或物流報價。
""",
    )

    csv_buffer = io.StringIO(newline="")
    writer = csv.writer(csv_buffer, lineterminator="\n")
    writer.writerow([FIXTURE_LABEL])
    writer.writerow(
        [
            "申請單號",
            "專案",
            "方案",
            "申請人",
            "申請日",
            "快遞",
            "寄達時間",
            "追蹤號",
            "狀態",
        ]
    )
    writer.writerows(
        [
            [
                "SMP-261107",
                "北極星生活用品社",
                "方案 C",
                "林書宜",
                "2026-11-07",
                "青鳥快遞",
                "2026-11-12 14:30",
                "TS-884210",
                "已寄達",
            ],
            [
                "SMP-261108",
                "北極星生活用品社",
                "方案 B",
                "陳柏宇",
                "2026-11-08",
                "青鳥快遞",
                "2026-11-13 10:15",
                "TS-884237",
                "已寄達",
            ],
            [
                "SMP-261113",
                "澄灣選物專案",
                "方案 C",
                "周以安",
                "2026-11-09",
                "青鳥快遞",
                "2026-11-14 09:10",
                "TS-884259",
                "已寄達",
            ],
            [
                "SMP-261116",
                "澄灣選物專案",
                "方案 B",
                "許哲維",
                "2026-11-10",
                "南風物流",
                "2026-11-15 16:05",
                "NF-319044",
                "已寄達",
            ],
            [
                "SMP-261120",
                "松露家居專案",
                "方案 A",
                "吳佩澄",
                "2026-11-11",
                "青鳥快遞",
                "未寄達",
                "TS-884301",
                "備貨中",
            ],
        ]
    )
    (CORPUS_DIR / "05_樣品申請紀錄.csv").write_text(
        csv_buffer.getvalue(), encoding="utf-8", newline=""
    )


# ---------------------------------------------------------------------------
# DOCX helpers and fixtures
# ---------------------------------------------------------------------------


DOC_FONT = "Microsoft JhengHei"
NAVY = RGBColor(0x1F, 0x4E, 0x79)
DARK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x55, 0x60, 0x6B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0x9B, 0x1C, 0x1C)


def set_run_font(
    run: Any,
    *,
    size: float = 10.5,
    bold: bool = False,
    color: RGBColor | None = None,
    italic: bool = False,
) -> None:
    run.font.name = DOC_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), DOC_FONT)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color


def set_paragraph_bottom_border(paragraph: Any, color: str = "9FBAD0", size: str = "6") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def set_cell_shading(cell: Any, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell: Any, top: int = 80, start: int = 100, bottom: int = 80, end: int = 100) -> None:
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_text(
    cell: Any,
    text: str,
    *,
    bold: bool = False,
    color: RGBColor | None = None,
    size: float = 9.5,
    align: WD_ALIGN_PARAGRAPH | None = None,
) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.05
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run(str(text))
    set_run_font(run, size=size, bold=bold, color=color if color is not None else DARK)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    set_cell_margins(cell)


def mark_row_no_split(row: Any) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    cant_split = OxmlElement("w:cantSplit")
    tr_pr.append(cant_split)


def mark_header_row(row: Any) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def add_doc_paragraph(
    doc: Document,
    text: str = "",
    *,
    size: float = 10.5,
    bold: bool = False,
    color: RGBColor | None = None,
    align: WD_ALIGN_PARAGRAPH | None = None,
    space_before: float = 0,
    space_after: float = 4,
    keep_with_next: bool = False,
) -> Any:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.line_spacing = 1.15
    paragraph.paragraph_format.keep_with_next = keep_with_next
    if align is not None:
        paragraph.alignment = align
    if text:
        run = paragraph.add_run(text)
        set_run_font(run, size=size, bold=bold, color=color if color is not None else DARK)
    return paragraph


def add_doc_heading(doc: Document, text: str) -> None:
    add_doc_paragraph(
        doc,
        text,
        size=12.5,
        bold=True,
        color=NAVY,
        space_before=10,
        space_after=4,
        keep_with_next=True,
    )


def add_callout(
    doc: Document,
    text: str,
    *,
    fill: str = "FFF4D6",
    color: RGBColor = RGBColor(0x7A, 0x4E, 0x00),
    width_cm: float = 16.8,
) -> None:
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.cell(0, 0)
    cell.width = Cm(width_cm)
    set_cell_text(cell, text, bold=True, color=color, size=10.5)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, top=120, start=160, bottom=120, end=160)
    mark_row_no_split(table.rows[0])
    # Apply a subtle border around the callout.
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "6")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "D6B656")
        borders.append(element)
    tbl_pr.append(borders)
    add_doc_paragraph(doc, "", space_after=1)


def add_kv_table(doc: Document, rows: Sequence[tuple[str, str]], widths_cm: tuple[float, float] = (4.2, 12.6)) -> None:
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    for key, value in rows:
        cells = table.add_row().cells
        cells[0].width = Cm(widths_cm[0])
        cells[1].width = Cm(widths_cm[1])
        set_cell_text(cells[0], key, bold=True, color=NAVY, size=9.8)
        set_cell_text(cells[1], value, size=9.8)
        set_cell_shading(cells[0], "EAF1F6")
        mark_row_no_split(table.rows[-1])


def add_grid_table(
    doc: Document,
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    widths_cm: Sequence[float],
    *,
    right_cols: set[int] | None = None,
) -> None:
    right_cols = right_cols or set()
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = False
    header_row = table.rows[0]
    mark_header_row(header_row)
    mark_row_no_split(header_row)
    for index, header in enumerate(headers):
        cell = header_row.cells[index]
        cell.width = Cm(widths_cm[index])
        set_cell_text(cell, header, bold=True, color=WHITE, size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_shading(cell, "24445C")
    for row_index, values in enumerate(rows):
        row = table.add_row()
        mark_row_no_split(row)
        for index, value in enumerate(values):
            cell = row.cells[index]
            cell.width = Cm(widths_cm[index])
            alignment = WD_ALIGN_PARAGRAPH.RIGHT if index in right_cols else None
            set_cell_text(cell, str(value), size=9.5, align=alignment)
            if row_index % 2 == 1:
                set_cell_shading(cell, "F5F8FA")


def configure_docx_document(doc: Document, *, title: str, subject: str, identifier: str) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(1.9)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.1)
    section.right_margin = Cm(2.1)
    section.header_distance = Cm(0.75)
    section.footer_distance = Cm(0.75)

    normal = doc.styles["Normal"]
    normal.font.name = DOC_FONT
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), DOC_FONT)
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.15

    header = section.header
    header.is_linked_to_previous = False
    header_paragraph = header.paragraphs[0]
    header_paragraph.text = ""
    header_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    header_paragraph.paragraph_format.space_after = Pt(0)
    header_run = header_paragraph.add_run(FIXTURE_LABEL)
    set_run_font(header_run, size=8.5, bold=True, color=MUTED)
    set_paragraph_bottom_border(header_paragraph, color="C6D4DF", size="4")

    footer = section.footer
    footer.is_linked_to_previous = False
    footer_paragraph = footer.paragraphs[0]
    footer_paragraph.text = ""
    footer_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    footer_paragraph.paragraph_format.space_before = Pt(0)
    footer_paragraph.paragraph_format.space_after = Pt(0)
    footer_run = footer_paragraph.add_run(f"{FIXTURE_LABEL}｜合成文件")
    set_run_font(footer_run, size=8, color=MUTED)

    props = doc.core_properties
    props.title = title
    props.subject = subject
    props.author = "Synthetic Benchmark Fixture"
    props.last_modified_by = "Synthetic Benchmark Fixture"
    props.comments = "Controlled synthetic benchmark fixture; all details are fictional."
    props.category = "Synthetic Benchmark Fixture"
    props.identifier = identifier
    props.keywords = FIXTURE_LABEL
    props.language = "zh-TW"
    props.revision = 1
    props.created = FIXED_DT
    props.modified = FIXED_DT
    props.last_printed = FIXED_DT


def add_body_fixture_label(doc: Document) -> None:
    paragraph = add_doc_paragraph(
        doc,
        FIXTURE_LABEL,
        size=8.5,
        bold=True,
        color=MUTED,
        space_after=8,
        keep_with_next=True,
    )
    set_paragraph_bottom_border(paragraph, color="C6D4DF", size="4")


def save_deterministic_docx(doc: Document, filename: str) -> None:
    buffer = io.BytesIO()
    doc.save(buffer)
    (CORPUS_DIR / filename).write_bytes(canonicalize_zip_bytes(buffer.getvalue()))


def build_docx_fixtures() -> None:
    # --- 02: obsolete v2 -----------------------------------------------------
    doc = Document()
    configure_docx_document(
        doc,
        title="方案 C 展示架規格書 v2（舊版，已失效）",
        subject=FIXTURE_LABEL,
        identifier="NS-DS-C-SPEC-V2-OBSOLETE",
    )
    add_body_fixture_label(doc)
    add_doc_paragraph(
        doc,
        "北極星生活用品社｜展示架方案 C",
        size=11.5,
        bold=True,
        color=NAVY,
        space_after=2,
    )
    add_doc_paragraph(
        doc,
        "規格書 v2（舊版，已失效）",
        size=22,
        bold=True,
        color=NAVY,
        space_after=8,
    )
    add_callout(
        doc,
        "舊版文件｜本規格書自 2026-10-01 起失效，並由《方案 C 規格書 v3》取代。",
        fill="FDE8E7",
        color=RED,
    )
    add_kv_table(
        doc,
        [
            ("文件名稱", "方案 C 展示架規格書"),
            ("版本", "v2（舊版，已失效）"),
            ("適用專案", "北極星生活用品社"),
            ("發行日", "2026-08-15"),
            ("失效日", "2026-10-01"),
            ("版本關係", "自 2026-10-01 起失效，由《方案 C 規格書 v3》取代"),
        ],
    )
    add_doc_heading(doc, "1. 適用狀態")
    add_doc_paragraph(
        doc,
        "本文件為舊版 v2，僅供版本追溯與歷史歸檔查閱，不得作為採購、生產、包裝或驗收依據。自 2026-10-01 起，本文件全部內容失效，並由《方案 C 規格書 v3》取代。",
    )
    add_doc_heading(doc, "2. 舊版主要規格（已失效）")
    add_grid_table(
        doc,
        ["項目", "舊版 v2 內容"],
        [
            ["高度", "110 cm"],
            ["層板", "2 片"],
            ["彩盒用紙", "350 gsm 白牛皮紙"],
        ],
        [5.2, 11.6],
    )
    add_doc_paragraph(
        doc,
        "本頁所列數值均屬已失效 v2 內容，不得與現行 v3 或後續有效變更通知混用。",
        size=9.5,
        color=MUTED,
        space_before=6,
    )
    save_deterministic_docx(doc, "02_方案C規格_v2_舊版.docx")

    # --- 03: current v3 -----------------------------------------------------
    doc = Document()
    configure_docx_document(
        doc,
        title="方案 C 展示架規格書 v3（現行主規格）",
        subject=FIXTURE_LABEL,
        identifier="NS-DS-C-SPEC-V3-CURRENT",
    )
    add_body_fixture_label(doc)
    add_doc_paragraph(
        doc,
        "北極星生活用品社｜展示架方案 C",
        size=11.5,
        bold=True,
        color=NAVY,
        space_after=2,
    )
    add_doc_paragraph(
        doc,
        "規格書 v3（現行主規格）",
        size=22,
        bold=True,
        color=NAVY,
        space_after=8,
    )
    add_kv_table(
        doc,
        [
            ("文件名稱", "方案 C 展示架規格書"),
            ("版本", "v3（現行主規格）"),
            ("適用專案", "北極星生活用品社"),
            ("發行日", "2026-09-25"),
            ("生效日", "2026-10-01"),
            ("版本關係", "自 2026-10-01 起生效，取代《方案 C 規格書 v2》"),
        ],
    )
    add_doc_heading(doc, "1. 適用範圍")
    add_doc_paragraph(
        doc,
        "本規格書適用於北極星生活用品社展示架方案 C 之展示架本體、層板、提把及包裝基準；本規格書自 2026-10-01 起生效，取代 v2。",
    )
    add_doc_heading(doc, "2. 主要規格")
    add_grid_table(
        doc,
        ["項目", "現行主規格"],
        [
            ["高度", "120 cm"],
            ["層板", "3 片"],
            ["提把承重", "8 kg"],
        ],
        [5.2, 11.6],
    )
    add_doc_heading(doc, "4.2 彩盒")
    add_doc_paragraph(doc, "4.2 彩盒：採用 350 gsm 白牛皮紙。")
    add_callout(
        doc,
        "包裝若有變更通知，以最新變更通知為準。",
        fill="EAF3FB",
        color=NAVY,
    )
    add_doc_paragraph(
        doc,
        "前項原則同時適用於本規格書本文及附件 A；若最新有效變更通知之內容與本規格書本文或附件 A 不一致，依該最新有效變更通知辦理。",
    )
    add_doc_heading(doc, "附件 A｜包裝規格")
    add_grid_table(
        doc,
        ["包裝項目", "本規格書 v3 發行內容", "說明"],
        [
            ["彩盒", "350 gsm 白牛皮紙", "依第 4.2 節"],
            ["外箱", "AB 五層瓦楞", "外箱為運輸包裝"],
        ],
        [3.4, 6.8, 6.6],
    )
    add_doc_paragraph(
        doc,
        "附件 A 亦適用前揭包裝變更原則：包裝若有變更通知，以最新變更通知為準。",
        size=9.5,
        color=MUTED,
        space_before=6,
    )
    save_deterministic_docx(doc, "03_方案C規格_v3.docx")

    # --- 07: purchase order -------------------------------------------------
    doc = Document()
    configure_docx_document(
        doc,
        title="採購單 PO-261121",
        subject=FIXTURE_LABEL,
        identifier="PO-261121",
    )
    add_body_fixture_label(doc)
    add_doc_paragraph(
        doc,
        "北極星生活用品社",
        size=11.5,
        bold=True,
        color=NAVY,
        space_after=2,
    )
    add_doc_paragraph(
        doc,
        "採購單",
        size=22,
        bold=True,
        color=NAVY,
        space_after=8,
    )
    add_kv_table(
        doc,
        [
            ("採購單號", "PO-261121"),
            ("採購單日期", "2026-11-21"),
            ("採購方", "北極星生活用品社（虛構）"),
            ("供應方", "森丘展示製作股份有限公司（虛構）"),
            ("參考報價單", "QT-261118（報價日 2026-11-18）"),
            ("計價幣別", "新台幣（TWD）"),
        ],
    )
    add_doc_heading(doc, "一、採購明細")
    add_grid_table(
        doc,
        ["項次", "品名", "規格／說明", "數量", "單位", "單價（新台幣）", "金額（新台幣）"],
        [
            [
                "1",
                "方案 C 展示架",
                "依現行方案 C 規格書及有效包裝變更通知供應",
                "2,000",
                "件",
                "1,250",
                "2,500,000",
            ]
        ],
        [1.0, 2.7, 4.2, 1.8, 1.2, 2.6, 3.3],
        right_cols={3, 5, 6},
    )
    add_doc_paragraph(
        doc,
        "採購總額：新台幣 2,500,000 元（貳佰伍拾萬元整）。",
        size=11,
        bold=True,
        color=DARK,
        space_before=8,
        space_after=5,
    )
    add_doc_heading(doc, "二、付款條件")
    add_callout(
        doc,
        "簽約後付 30% 訂金，驗收後付 70% 尾款",
        fill="EAF3FB",
        color=NAVY,
    )
    add_doc_paragraph(
        doc,
        "訂金為採購總額之 30%（新台幣 750,000 元），於簽約後支付；尾款為採購總額之 70%（新台幣 1,750,000 元），於驗收後支付。",
    )
    add_doc_heading(doc, "三、交貨與運輸")
    add_doc_paragraph(doc, "本案目前選用空運。", bold=True, color=DARK)
    add_doc_paragraph(
        doc,
        "貨物可出運日、通路補貨上架日及預估到貨安排，依現行出貨時程與物流報價文件辦理；承運商、實際費用及到貨確認由物流安排另行作業。"
    )
    add_doc_heading(doc, "四、驗收與其他")
    add_doc_paragraph(
        doc,
        "供應方應依現行有效規格、包裝通知及經確認樣品交付；驗收作業依採購方核定程序辦理。本採購單未載明事項，依雙方確認之一般採購條款辦理。",
    )
    add_doc_paragraph(doc, "", space_after=2)
    add_kv_table(
        doc,
        [
            ("採購方經辦", "林書宜（虛構）"),
            ("採購方簽署日", "2026-11-21"),
            ("供應方經辦", "許哲維（虛構）"),
            ("供應方簽署日", "＿＿＿＿＿＿"),
        ],
        widths_cm=(4.2, 12.6),
    )
    save_deterministic_docx(doc, "07_採購單_PO-261121.docx")


# ---------------------------------------------------------------------------
# XLSX helpers and fixtures
# ---------------------------------------------------------------------------


XLSX_FONT = "Microsoft JhengHei"
THIN_GRAY = Side(style="thin", color="C8D2DA")
XLSX_BORDER = Border(left=THIN_GRAY, right=THIN_GRAY, top=THIN_GRAY, bottom=THIN_GRAY)


def style_cell(
    cell: Any,
    *,
    size: float = 10,
    bold: bool = False,
    color: str = "1F2937",
    fill: str | None = None,
    align: str = "left",
    wrap: bool = True,
    number_format: str | None = None,
    border: bool = True,
) -> None:
    cell.font = Font(name=XLSX_FONT, size=size, bold=bold, color=color)
    if fill is not None:
        cell.fill = PatternFill("solid", fgColor=fill)
    horizontal = align
    cell.alignment = Alignment(
        horizontal=horizontal,
        vertical="center",
        wrap_text=wrap,
        text_rotation=0,
    )
    if number_format is not None:
        cell.number_format = number_format
    if border:
        cell.border = XLSX_BORDER


def merge_set(
    ws: Worksheet,
    cell_range: str,
    value: Any = None,
    *,
    size: float = 10,
    bold: bool = False,
    color: str = "1F2937",
    fill: str | None = None,
    align: str = "left",
    wrap: bool = True,
    number_format: str | None = None,
    border: bool = True,
) -> None:
    ws.merge_cells(cell_range)
    top_left = ws[cell_range.split(":")[0]]
    if value is not None:
        top_left.value = value
    min_col, min_row, max_col, max_row = ws[cell_range.replace("$", "")].__class__ and (
        None,
        None,
        None,
        None,
    )
    del min_col, min_row, max_col, max_row
    for row in ws[cell_range]:
        for cell in row:
            style_cell(
                cell,
                size=size,
                bold=bold,
                color=color,
                fill=fill,
                align=align,
                wrap=wrap,
                number_format=number_format,
                border=border,
            )


def configure_sheet(ws: Worksheet, *, label_end_col: str, title: str, tab_color: str, freeze: str) -> None:
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = tab_color
    merge_set(
        ws,
        f"A1:{label_end_col}1",
        FIXTURE_LABEL,
        size=9,
        bold=True,
        color="7A1F1F",
        fill="FCE8E6",
        align="left",
        border=False,
    )
    ws.row_dimensions[1].height = 22
    merge_set(
        ws,
        f"A2:{label_end_col}2",
        title,
        size=18,
        bold=True,
        color="1F4E79",
        align="left",
        border=False,
    )
    ws.row_dimensions[2].height = 30
    ws.freeze_panes = freeze
    ws.print_title_rows = "1:1"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = 0.35
    ws.page_margins.right = 0.35
    ws.page_margins.top = 0.55
    ws.page_margins.bottom = 0.55
    ws.oddFooter.center.text = FIXTURE_LABEL
    ws.oddFooter.center.size = 8
    ws.oddFooter.center.color = "666666"


def set_workbook_properties(wb: Workbook, *, title: str, subject: str, description: str) -> None:
    props = wb.properties
    props.creator = "Synthetic Benchmark Fixture"
    props.lastModifiedBy = "Synthetic Benchmark Fixture"
    props.created = FIXED_DT
    props.modified = FIXED_DT
    props.lastPrinted = FIXED_DT
    props.title = title
    props.subject = subject
    props.description = description
    props.keywords = FIXTURE_LABEL
    props.category = "Synthetic Benchmark Fixture"


def save_deterministic_xlsx(wb: Workbook, filename: str) -> None:
    buffer = io.BytesIO()
    wb.save(buffer)
    (CORPUS_DIR / filename).write_bytes(canonicalize_zip_bytes(buffer.getvalue()))


def style_header_row(ws: Worksheet, row_index: int, start_col: int, end_col: int) -> None:
    for col_idx in range(start_col, end_col + 1):
        cell = ws.cell(row=row_index, column=col_idx)
        style_cell(
            cell,
            size=10,
            bold=True,
            color="FFFFFF",
            fill="24445C",
            align="center",
            wrap=True,
        )
    ws.row_dimensions[row_index].height = 34


def build_xlsx_fixtures() -> None:
    # --- 06: supplier quotation -------------------------------------------
    wb = Workbook()
    ws = wb.active
    ws.title = "供應商報價單"
    configure_sheet(
        ws,
        label_end_col="H",
        title="供應商報價單",
        tab_color="2F6B8A",
        freeze="A9",
    )
    widths = {"A": 10, "B": 26, "C": 38, "D": 14, "E": 9, "F": 18, "G": 20, "H": 18}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    # Metadata block.
    for rng, value, opts in [
        ("A3:B3", "報價單號", dict(bold=True, color="1F4E79", fill="EAF1F6")),
        ("C3:D3", "QT-261118", dict(bold=True)),
        ("E3:F3", "報價日", dict(bold=True, color="1F4E79", fill="EAF1F6")),
        ("G3:H3", "2026-11-18", dict(bold=True)),
        ("A4:B4", "供應商", dict(bold=True, color="1F4E79", fill="EAF1F6")),
        ("C4:F4", "森丘展示製作股份有限公司（虛構）", dict()),
        ("G4:H4", "新台幣（TWD）", dict(bold=True)),
        ("A5:B5", "客戶", dict(bold=True, color="1F4E79", fill="EAF1F6")),
        ("C5:F5", "北極星生活用品社（虛構）", dict()),
        ("G5:H5", "展示架方案 C", dict(bold=True)),
        ("A6:B6", "付款條件", dict(bold=True, color="1F4E79", fill="EAF1F6")),
        ("C6:D6", "月結 30 天", dict(bold=True)),
        ("E6:F6", "交期", dict(bold=True, color="1F4E79", fill="EAF1F6")),
        ("G6:H6", "2026-12-18", dict(bold=True)),
    ]:
        merge_set(ws, rng, value, size=10, **opts)

    # Item table.
    headers = ["項次", "品名", "規格／說明", "數量", "單位", "單價（新台幣）", "小計（新台幣）", "備註"]
    for index, value in enumerate(headers, start=1):
        ws.cell(row=8, column=index, value=value)
    style_header_row(ws, 8, 1, 8)
    item_values = [
        1,
        "方案 C 展示架",
        "規格依現行主規格書及有效包裝變更通知",
        2000,
        "件",
        1250,
        2500000,
        "依現行方案 C 規格供應",
    ]
    for index, value in enumerate(item_values, start=1):
        cell = ws.cell(row=9, column=index, value=value)
        if index in (4, 6, 7):
            style_cell(cell, align="right", number_format="#,##0")
        elif index in (1, 5):
            style_cell(cell, align="center")
        else:
            style_cell(cell, align="left")
    ws.row_dimensions[9].height = 34

    merge_set(ws, "A10:F10", "小計／報價總額（新台幣）", size=11, bold=True, align="right", fill="EAF1F6")
    cell = ws["G10"]
    cell.value = 2500000
    style_cell(cell, size=11, bold=True, align="right", fill="EAF1F6", number_format="#,##0")
    cell = ws["H10"]
    cell.value = "數量 × 單價"
    style_cell(cell, size=10, bold=True, align="center", fill="EAF1F6")

    merge_set(
        ws,
        "A11:H11",
        "付款條件：月結 30 天｜交期：2026-12-18｜報價日：2026-11-18",
        size=10.5,
        bold=True,
        fill="FFF4D6",
        color="7A4E00",
    )
    merge_set(
        ws,
        "A12:H12",
        "備註：本報價單適用於北極星生活用品社展示架方案 C；數量 2,000 件、單價新台幣 1,250 元、小計新台幣 2,500,000 元。",
        size=9.5,
        color="4B5563",
        fill="F5F8FA",
    )
    ws.row_dimensions[10].height = 26
    ws.row_dimensions[11].height = 26
    ws.row_dimensions[12].height = 32

    set_workbook_properties(
        wb,
        title="供應商報價單 QT-261118",
        subject=FIXTURE_LABEL,
        description="Synthetic supplier quotation for North Star Plan C display racks.",
    )
    save_deterministic_xlsx(wb, "06_供應商報價單_QT-261118.xlsx")

    # --- 08: October billing statement ------------------------------------
    wb = Workbook()
    ws = wb.active
    ws.title = "十月請款明細"
    configure_sheet(
        ws,
        label_end_col="G",
        title="北極星生活用品社｜2026 年 10 月請款明細",
        tab_color="8A5A2F",
        freeze="A7",
    )
    widths = {"A": 9, "B": 20, "C": 20, "D": 12, "E": 18, "F": 20, "G": 34}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    merge_set(ws, "A3:B3", "請款單號", bold=True, color="1F4E79", fill="EAF1F6")
    merge_set(ws, "C3:D3", "AR-2610-031", bold=True)
    merge_set(ws, "E3:F3", "請款月份／幣別", bold=True, color="1F4E79", fill="EAF1F6")
    merge_set(ws, "G3:G3", "2026-10／新台幣（TWD）", bold=True)
    merge_set(ws, "A4:B4", "專案", bold=True, color="1F4E79", fill="EAF1F6")
    merge_set(ws, "C4:E4", "北極星生活用品社（虛構）", bold=True)
    merge_set(ws, "F4:G4", "方案 C｜十月請款明細", bold=True)

    headers = ["項次", "項目", "計算式", "數量", "單價（新台幣）", "金額（新台幣）", "備註"]
    for index, value in enumerate(headers, start=1):
        ws.cell(row=6, column=index, value=value)
    style_header_row(ws, 6, 1, 7)

    detail_rows = [
        [1, "展示架本體", "2,000 × 50", 2000, 50, 100000, "本體基本單價"],
        [2, "層板加大", "2,000 × 8", 2000, 8, 16000, "層板加大加價"],
        [3, "防塵袋", "2,000 × 4", 2000, 4, 8000, "每件配置"],
        [4, "組裝費", "500 × 8", 500, 8, 4000, "按批次計算"],
        [5, "運費", "1 × 600", 1, 600, 600, "單筆運費"],
    ]
    for row_offset, values in enumerate(detail_rows, start=7):
        for col_index, value in enumerate(values, start=1):
            cell = ws.cell(row=row_offset, column=col_index, value=value)
            if col_index in (4, 5, 6):
                style_cell(cell, align="right", number_format="#,##0")
            elif col_index == 1:
                style_cell(cell, align="center")
            elif col_index == 3:
                style_cell(cell, align="center")
            else:
                style_cell(cell, align="left")
        ws.row_dimensions[row_offset].height = 24

    merge_set(ws, "A12:E12", "明細合計（新台幣）", size=11, bold=True, align="right", fill="EAF1F6")
    cell = ws["F12"]
    cell.value = 128600
    style_cell(cell, size=11, bold=True, align="right", fill="EAF1F6", number_format="#,##0")
    cell = ws["G12"]
    cell.value = "五列明細金額合計"
    style_cell(cell, size=9.5, bold=True, align="left", fill="EAF1F6")

    merge_set(ws, "A14:E14", "請款總額（新台幣）", size=11, bold=True, align="right", fill="FFF4D6", color="7A4E00")
    cell = ws["F14"]
    cell.value = 131600
    style_cell(cell, size=11, bold=True, align="right", fill="FFF4D6", color="7A4E00", number_format="#,##0")
    cell = ws["G14"]
    cell.value = ""
    style_cell(cell, size=9.5, fill="FFF4D6")

    merge_set(ws, "A15:E15", "差額（新台幣）", size=11, bold=True, align="right", fill="FCE8E6", color="7A1F1F")
    cell = ws["F15"]
    cell.value = 3000
    style_cell(cell, size=11, bold=True, align="right", fill="FCE8E6", color="7A1F1F", number_format="#,##0")
    cell = ws["G15"]
    cell.value = "請款總額 − 明細合計"
    style_cell(cell, size=9.5, bold=True, align="left", fill="FCE8E6", color="7A1F1F")

    merge_set(
        ws,
        "A17:G17",
        "計價幣別：新台幣（TWD）。明細依 2026 年 10 月請款資料列示，各列計算式如上。",
        size=9.5,
        color="4B5563",
        fill="F5F8FA",
    )
    for row_index in (12, 14, 15):
        ws.row_dimensions[row_index].height = 26
    ws.row_dimensions[17].height = 28

    set_workbook_properties(
        wb,
        title="北極星生活用品社 2026 年 10 月請款明細",
        subject=FIXTURE_LABEL,
        description="Synthetic October billing statement with line items and summary fields.",
    )
    save_deterministic_xlsx(wb, "08_十月請款明細.xlsx")

    # --- 09: logistics quotation -----------------------------------------
    wb = Workbook()
    ws = wb.active
    ws.title = "物流報價"
    configure_sheet(
        ws,
        label_end_col="H",
        title="2026 年物流報價",
        tab_color="3A6B4A",
        freeze="A7",
    )
    widths = {"A": 14, "B": 18, "C": 25, "D": 24, "E": 21, "F": 24, "G": 27, "H": 60}
    for col, width in widths.items():
        ws.column_dimensions[col].width = width

    merge_set(ws, "A3:C3", "適用專案：北極星生活用品社 展示架方案 C", bold=True, fill="EAF1F6", color="1F4E79")
    merge_set(ws, "D3:F3", "報價年度：2026 年", bold=True)
    merge_set(ws, "G3:H3", "幣別：新台幣（TWD）", bold=True)
    merge_set(ws, "A4:B4", "總重量（kg）", bold=True, fill="EAF1F6", color="1F4E79")
    cell = ws["C4"]
    cell.value = 600
    style_cell(cell, bold=True, align="right", number_format="#,##0")
    merge_set(ws, "D4:E4", "計費重量（kg）", bold=True, fill="EAF1F6", color="1F4E79")
    cell = ws["F4"]
    cell.value = 600
    style_cell(cell, bold=True, align="right", number_format="#,##0")
    merge_set(ws, "G4:H4", "計費重量依單一方案全程計收", size=9.5, color="4B5563")

    headers = [
        "運輸方式",
        "計費重量（kg）",
        "計費單價（新台幣/kg）",
        "最低收費（新台幣）",
        "燃油附加費率",
        "港口費用（新台幣）",
        "door-to-door 運輸日數",
        "計價規則",
    ]
    for index, value in enumerate(headers, start=1):
        ws.cell(row=6, column=index, value=value)
    style_header_row(ws, 6, 1, 8)
    ws.row_dimensions[6].height = 42

    logistics_rows = [
        [
            "空運",
            600,
            24,
            "無",
            "15%",
            "不適用",
            6,
            "基本運費＝計費重量 × 24 元/kg；燃油附加費＝基本運費 × 15%；無最低收費、無港口費用。",
        ],
        [
            "海運",
            600,
            9,
            6000,
            "0%（不另計）",
            1850,
            25,
            "基本運費＝計費重量 × 9 元/kg；未達最低收費新台幣 6,000 元者以 6,000 元計；另加港口費用新台幣 1,850 元；不另計燃油附加費。",
        ],
    ]
    for row_index, values in enumerate(logistics_rows, start=7):
        for col_index, value in enumerate(values, start=1):
            cell = ws.cell(row=row_index, column=col_index, value=value)
            if col_index in (2, 3, 4, 6, 7):
                style_cell(cell, align="right", number_format="#,##0")
            elif col_index in (1, 5):
                style_cell(cell, bold=(col_index == 1), align="center")
            else:
                style_cell(cell, align="left")
            if row_index == 8 and col_index in (1, 5):
                pass
        ws.row_dimensions[row_index].height = 58

    merge_set(
        ws,
        "A10:H10",
        "計價通則：表列費率、最低收費與港口費用均以新台幣計價；計費重量為 600 kg。",
        size=9.5,
        fill="F5F8FA",
        color="4B5563",
    )
    merge_set(
        ws,
        "A11:H11",
        "空運：費率 24 元/kg，燃油附加費按基本運費之 15% 另計，無最低收費，港口費用不適用，door-to-door 6 日。",
        size=9.5,
        fill="EAF3FB",
        color="24445C",
    )
    merge_set(
        ws,
        "A12:H12",
        "海運：費率 9 元/kg，最低收費門檻新台幣 6,000 元（未達門檻以 6,000 元計），另加港口費用新台幣 1,850 元，不另計燃油附加費，door-to-door 25 日。",
        size=9.5,
        fill="EAF4EC",
        color="24523A",
    )
    merge_set(
        ws,
        "A13:H13",
        "本報價表僅適用本頁所列方案；其他專案或方案之費率不適用。",
        size=9.5,
        fill="FFF4D6",
        color="7A4E00",
    )
    for row_index in (10, 11, 12, 13):
        ws.row_dimensions[row_index].height = 28 if row_index != 12 else 42

    set_workbook_properties(
        wb,
        title="2026 年物流報價",
        subject=FIXTURE_LABEL,
        description="Synthetic 2026 air and sea logistics quotation for North Star Plan C.",
    )
    save_deterministic_xlsx(wb, "09_物流報價_2026.xlsx")


# ---------------------------------------------------------------------------
# PDF fixture
# ---------------------------------------------------------------------------


def build_change_notice_pdf() -> None:
    pdfmetrics.registerFont(
        TTFont("JhengHei", r"<WINDOWS_DIR>\Fonts\msjh.ttc", subfontIndex=0)
    )
    pdfmetrics.registerFont(
        TTFont("JhengHei-Bold", r"<WINDOWS_DIR>\Fonts\msjhbd.ttc", subfontIndex=0)
    )
    pdfmetrics.registerFontFamily(
        "JhengHei",
        normal="JhengHei",
        bold="JhengHei-Bold",
        italic="JhengHei",
        boldItalic="JhengHei-Bold",
    )

    label_style = ParagraphStyle(
        "FixtureLabel",
        fontName="JhengHei-Bold",
        fontSize=8.6,
        leading=12,
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=10,
    )
    title_style = ParagraphStyle(
        "Title",
        fontName="JhengHei-Bold",
        fontSize=22,
        leading=29,
        textColor=colors.HexColor("#1F4E79"),
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "Subtitle",
        fontName="JhengHei-Bold",
        fontSize=11.5,
        leading=17,
        textColor=colors.HexColor("#334E68"),
        spaceAfter=12,
    )
    heading_style = ParagraphStyle(
        "Heading",
        fontName="JhengHei-Bold",
        fontSize=12,
        leading=17,
        textColor=colors.HexColor("#1F4E79"),
        spaceBefore=10,
        spaceAfter=5,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "Body",
        fontName="JhengHei",
        fontSize=10.3,
        leading=16.5,
        textColor=colors.HexColor("#1F2937"),
        wordWrap="CJK",
        spaceAfter=5,
    )
    body_bold_style = ParagraphStyle(
        "BodyBold",
        parent=body_style,
        fontName="JhengHei-Bold",
        textColor=colors.HexColor("#7A1F1F"),
        backColor=colors.HexColor("#FCE8E6"),
        borderColor=colors.HexColor("#E8B4AE"),
        borderWidth=0.6,
        borderPadding=7,
        spaceBefore=3,
        spaceAfter=9,
    )
    cell_style = ParagraphStyle(
        "Cell",
        fontName="JhengHei",
        fontSize=9.6,
        leading=14,
        textColor=colors.HexColor("#1F2937"),
        wordWrap="CJK",
    )
    cell_bold_style = ParagraphStyle(
        "CellBold",
        parent=cell_style,
        fontName="JhengHei-Bold",
    )
    cell_header_style = ParagraphStyle(
        "CellHeader",
        parent=cell_style,
        fontName="JhengHei-Bold",
        textColor=colors.white,
        alignment=TA_CENTER,
    )
    signature_style = ParagraphStyle(
        "Signature",
        fontName="JhengHei",
        fontSize=10,
        leading=15,
        textColor=colors.HexColor("#1F2937"),
        spaceBefore=8,
    )

    def paragraph(text: str, style: ParagraphStyle = body_style) -> Paragraph:
        return Paragraph(html.escape(text).replace("\n", "<br/>"), style)

    def styled_table(
        rows: Sequence[Sequence[str]],
        widths: Sequence[float],
        *,
        header: bool = False,
        first_col_fill: bool = False,
    ) -> Table:
        data: list[list[Paragraph]] = []
        for row_index, row in enumerate(rows):
            rendered_row: list[Paragraph] = []
            for col_index, value in enumerate(row):
                if header and row_index == 0:
                    style = cell_header_style
                elif first_col_fill and col_index == 0:
                    style = cell_bold_style
                else:
                    style = cell_style
                rendered_row.append(paragraph(str(value), style))
            data.append(rendered_row)
        table = Table(data, colWidths=list(widths), repeatRows=1 if header else 0, hAlign="LEFT")
        commands: list[tuple[Any, ...]] = [
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#B8C7D3")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]
        if header:
            commands.extend(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#24445C")),
                    ("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#F5F8FA")],
                    ),
                ]
            )
        elif first_col_fill:
            commands.extend(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF1F6")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        table.setStyle(TableStyle(commands))
        return table

    def draw_footer(canvas: Any, doc: Any) -> None:
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#C6D4DF"))
        canvas.setLineWidth(0.5)
        canvas.line(1.8 * cm, 1.45 * cm, A4[0] - 1.8 * cm, 1.45 * cm)
        canvas.setFont("JhengHei", 8)
        canvas.setFillColor(colors.HexColor("#4B5563"))
        canvas.drawString(1.8 * cm, 1.02 * cm, FIXTURE_LABEL)
        canvas.drawRightString(A4[0] - 1.8 * cm, 1.02 * cm, f"第 {doc.page} 頁")
        canvas.restoreState()

    usable_width = 21.0 * cm - 3.6 * cm
    story: list[Any] = []
    story.append(paragraph(FIXTURE_LABEL, label_style))
    story.append(paragraph("晨星包材股份有限公司", subtitle_style))
    story.append(paragraph("規格變更通知", title_style))
    story.append(
        paragraph(
            "北極星生活用品社｜展示架方案 C 彩盒用紙變更",
            subtitle_style,
        )
    )

    meta_rows = [
        ["發出單位", "晨星包材股份有限公司（虛構供應商）"],
        ["通知編號", "MS-PCN-20261120-C"],
        ["發文日期", "2026-11-20"],
        ["生效日期", "2026-11-25"],
        ["適用專案", "北極星生活用品社 展示架方案 C"],
        ["文件狀態", "正式規格變更通知"],
    ]
    story.append(
        styled_table(
            meta_rows,
            [3.8 * cm, usable_width - 3.8 * cm],
            header=False,
            first_col_fill=True,
        )
    )
    story.append(Spacer(1, 8))

    story.append(paragraph("一、通知事由", heading_style))
    story.append(
        paragraph(
            "晨星包材股份有限公司受託供應北極星生活用品社展示架方案 C 之彩盒包材。依雙方包材確認結果，特此通知彩盒用紙規格變更如下，並自 2026-11-25 起生效。"
        )
    )
    story.append(
        styled_table(
            [
                ["變更項目", "變更前", "變更後"],
                ["方案 C 彩盒用紙", "350 gsm 白牛皮紙", "400 gsm 本色牛皮紙（uncoated kraft）"],
                ["適用範圍", "方案 C 彩盒", "方案 C 彩盒"],
                ["生效日", "不適用", "2026-11-25"],
            ],
            [3.6 * cm, 5.6 * cm, usable_width - 9.2 * cm],
            header=True,
        )
    )
    story.append(Spacer(1, 4))

    story.append(paragraph("二、效力與取代", heading_style))
    story.append(
        paragraph(
            "本通知自 2026-11-25 起生效。生效後，方案 C 彩盒用紙變更為 400 gsm 本色牛皮紙（uncoated kraft），並明示取代《方案 C 規格書 v3》條文 4.2 及附件 A 原記載之「350 gsm 白牛皮紙」。自生效日起，方案 C 彩盒不得再依 v3 原彩盒用紙條文辦理。",
            body_bold_style,
        )
    )

    story.append(paragraph("三、彩盒與外箱之區分", heading_style))
    story.append(
        paragraph(
            "本通知僅變更彩盒用紙。外箱維持 AB 五層瓦楞，不因本次彩盒變更而調整；彩盒為單件零售包裝，外箱為集合運輸包裝，兩者不得混淆。"
        )
    )

    story.append(paragraph("四、其他", heading_style))
    story.append(
        paragraph(
            "除本通知載明之彩盒用紙變更外，方案 C 其餘規格不因本通知調整；未盡事宜依現行有效文件辦理。"
        )
    )
    story.append(
        paragraph(
            "發出單位：晨星包材股份有限公司（虛構）\n聯絡窗口：吳佩澄／包材業務部（虛構）\n發文日期：2026-11-20",
            signature_style,
        )
    )

    doc = SimpleDocTemplate(
        str(CORPUS_DIR / "04_規格變更通知_2026-11-20.pdf"),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.45 * cm,
        bottomMargin=2.0 * cm,
        title="規格變更通知 2026-11-20｜方案 C 彩盒用紙",
        author="Synthetic Benchmark Fixture",
        subject=FIXTURE_LABEL,
        creator="Synthetic Benchmark Fixture",
        producer="Synthetic Benchmark Fixture",
        keywords=FIXTURE_LABEL,
        invariant=1,
        lang="zh-TW",
    )
    doc.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)


# ---------------------------------------------------------------------------
# Manifest and entry point
# ---------------------------------------------------------------------------


def collect_manifest() -> dict[str, Any]:
    files: list[dict[str, Any]] = []
    for path in sorted(
        (p for p in CORPUS_DIR.rglob("*") if p.is_file()),
        key=lambda p: p.relative_to(CORPUS_DIR).as_posix(),
    ):
        relative_path = path.relative_to(CORPUS_DIR).as_posix()
        if relative_path == MANIFEST_NAME:
            continue
        data = path.read_bytes()
        files.append(
            {
                "relative_path": relative_path,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
        )
    return {
        "synthetic": True,
        "fixture_label": FIXTURE_LABEL,
        "hash_algorithm": "SHA-256",
        "metadata_timestamp": FIXED_ISO,
        "files": files,
    }


def main() -> None:
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)

    build_markdown_and_csv_fixtures()
    build_docx_fixtures()
    build_xlsx_fixtures()
    build_change_notice_pdf()

    manifest = collect_manifest()
    manifest_bytes = (
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    manifest_path = CORPUS_DIR / MANIFEST_NAME
    manifest_path.write_bytes(manifest_bytes)

    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
    print(f"Generated {len(manifest['files'])} corpus files in {CORPUS_DIR}")
    for entry in manifest["files"]:
        print(f"  {entry['sha256']}  {entry['bytes']:>7}  {entry['relative_path']}")
    print(f"Manifest: {MANIFEST_NAME}")
    print(f"Manifest bytes: {len(manifest_bytes)}")
    print(f"Manifest SHA-256: {manifest_sha256}")


if __name__ == "__main__":
    main()
