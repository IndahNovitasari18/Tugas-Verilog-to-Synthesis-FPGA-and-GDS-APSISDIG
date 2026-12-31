#!/usr/bin/env python3
"""Generate Microsoft Word (.docx) report for Indah Novitasari Dwi Saputro
(NIM 101032430028, Kelas TK-48-05) matching the exact structure and typography
of Naila Az Zahra's reference PDF report.

Uses Python standard library (zipfile + xml.sax.saxutils) and Pillow (or PNG
header parsing) with zero extra package installations.
"""

from pathlib import Path
import struct
import zipfile
from xml.sax.saxutils import escape as xml_escape

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"


def png_dimensions(path: Path) -> tuple[int, int]:
    """Read (width, height) directly from PNG IHDR header."""
    with path.open("rb") as f:
        header = f.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Not a valid PNG: {path}")
    w, h = struct.unpack(">II", header[16:24])
    return w, h


class DocxBuilder:
    def __init__(self, title: str, subject: str, author: str):
        self.title = title
        self.subject = subject
        self.author = author
        self.body_parts: list[str] = []
        self.media: list[tuple[str, str, Path]] = []  # (rId, filename, path)
        self._pic_id = 1

    def add_image_rel(self, img_path: Path) -> tuple[str, int, int]:
        idx = len(self.media) + 1
        rid = f"rId{idx + 2}"  # rId1=styles, rId2=settings
        fname = f"image{idx}.png"
        self.media.append((rid, fname, img_path))
        w, h = png_dimensions(img_path)
        return rid, w, h

    def p(
        self,
        text: str = "",
        *,
        font: str = "Times New Roman",
        size_pt: float = 11.5,
        bold: bool = False,
        italic: bool = False,
        align: str = "both",  # left, center, right, both
        space_before: int = 0,
        space_after: int = 100,
        line_spacing: int = 276,  # 240 = 1.0, 276 = 1.15
        keep_next: bool = False,
        color: str = "111111",
        runs: list[tuple[str, dict]] | None = None,
    ):
        jc = f'<w:jc w:val="{align}"/>' if align else ""
        kn = "<w:keepNext/>" if keep_next else ""
        ppr = (
            f"<w:pPr>{kn}{jc}"
            f'<w:spacing w:before="{space_before}" w:after="{space_after}" '
            f'w:line="{line_spacing}" w:lineRule="auto"/>'
            f"</w:pPr>"
        )

        if runs is None:
            runs = [(text, {"font": font, "size_pt": size_pt, "bold": bold, "italic": italic, "color": color})]

        r_xml = []
        for r_text, opts in runs:
            rf = opts.get("font", font)
            rs = int(round(opts.get("size_pt", size_pt) * 2))
            rb = "<w:b/>" if opts.get("bold", bold) else ""
            ri = "<w:i/>" if opts.get("italic", italic) else ""
            rc = opts.get("color", color)
            rpr = (
                f"<w:rPr>"
                f'<w:rFonts w:ascii="{rf}" w:hAnsi="{rf}" w:cs="{rf}"/>'
                f"{rb}{ri}"
                f'<w:color w:val="{rc}"/>'
                f'<w:sz w:val="{rs}"/><w:szCs w:val="{rs}"/>'
                f"</w:rPr>"
            )
            lines = r_text.split("\n")
            inner = []
            for li, seg in enumerate(lines):
                if li > 0:
                    inner.append("<w:br/>")
                inner.append(f'<w:t xml:space="preserve">{xml_escape(seg)}</w:t>')
            r_xml.append(f"<w:r>{rpr}{''.join(inner)}</w:r>")

        self.body_parts.append(f"<w:p>{ppr}{''.join(r_xml)}</w:p>")

    def page_break(self):
        self.body_parts.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')

    def heading1(self, text: str, space_before: int = 180):
        self.p(
            text,
            size_pt=12.0,
            bold=True,
            align="left",
            space_before=space_before,
            space_after=80,
            keep_next=True,
        )

    def heading2(self, text: str, space_before: int = 140):
        self.p(
            text,
            size_pt=11.5,
            bold=True,
            align="left",
            space_before=space_before,
            space_after=60,
            keep_next=True,
        )

    def figure(self, img_path: Path, width_cm: float, caption: str | None = None, space_before: int = 80):
        rid, pw, ph = self.add_image_rel(img_path)
        cx = int(round(width_cm * 360000))
        cy = int(round(cx * (ph / pw)))
        pid = self._pic_id
        self._pic_id += 1
        drawing = (
            f'<w:p><w:pPr><w:jc w:val="center"/>'
            f'<w:spacing w:before="{space_before}" w:after="{60 if caption else 120}"/>'
            f"{'<w:keepNext/>' if caption else ''}</w:pPr>"
            f"<w:r><w:drawing>"
            f'<wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{pid}" name="Picture {pid}"/>'
            f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f"<pic:pic>"
            f'<pic:nvPicPr><pic:cNvPr id="{pid}" name="{xml_escape(img_path.name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f"<pic:spPr>"
            f'<a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f"</pic:spPr>"
            f"</pic:pic>"
            f"</a:graphicData></a:graphic>"
            f"</wp:inline></w:drawing></w:r></w:p>"
        )
        self.body_parts.append(drawing)
        if caption:
            self.p(
                caption,
                size_pt=10.5,
                italic=True,
                align="center",
                space_before=0,
                space_after=140,
            )

    def table(
        self,
        headers: list[str] | None,
        rows: list[list[str]],
        col_widths_dxa: list[int],
        *,
        border: bool = True,
        aligns: list[str] | None = None,
        font_size_pt: float = 10.5,
        header_shade: str = "F3F4F6",
        cell_pad_v: int = 70,
        after_space: int = 80,
    ):
        total_w = sum(col_widths_dxa)
        if border:
            bdr = (
                '<w:tblBorders>'
                '<w:top w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
                '<w:left w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
                '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
                '<w:right w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
                '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
                '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="888888"/>'
                '</w:tblBorders>'
            )
            mar = (
                '<w:tblCellMar>'
                f'<w:top w:w="{cell_pad_v}" w:type="dxa"/><w:left w:w="100" w:type="dxa"/>'
                f'<w:bottom w:w="{cell_pad_v}" w:type="dxa"/><w:right w:w="100" w:type="dxa"/>'
                '</w:tblCellMar>'
            )
        else:
            bdr = (
                '<w:tblBorders>'
                '<w:top w:val="none"/><w:left w:val="none"/>'
                '<w:bottom w:val="none"/><w:right w:val="none"/>'
                '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
                '</w:tblBorders>'
            )
            mar = (
                '<w:tblCellMar>'
                '<w:top w:w="30" w:type="dxa"/><w:left w:w="40" w:type="dxa"/>'
                '<w:bottom w:w="30" w:type="dxa"/><w:right w:w="40" w:type="dxa"/>'
                '</w:tblCellMar>'
            )

        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths_dxa)
        sz = int(round(font_size_pt * 2))
        trs = []

        if headers is not None:
            tcs = []
            for idx, h_txt in enumerate(headers):
                cw = col_widths_dxa[idx]
                shd = f'<w:shd w:val="clear" w:color="auto" w:fill="{header_shade}"/>' if header_shade else ""
                tcs.append(
                    f'<w:tc><w:tcPr><w:tcW w:w="{cw}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>'
                    f'<w:p><w:pPr><w:jc w:val="center"/><w:spacing w:before="20" w:after="20" w:line="240" w:lineRule="auto"/></w:pPr>'
                    f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
                    f'<w:b/><w:color w:val="111111"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
                    f'<w:t xml:space="preserve">{xml_escape(h_txt)}</w:t></w:r></w:p></w:tc>'
                )
            trs.append(f'<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>{"".join(tcs)}</w:tr>')

        for r in rows:
            tcs = []
            for idx, val in enumerate(r):
                cw = col_widths_dxa[idx]
                al = aligns[idx] if aligns and idx < len(aligns) else "left"
                lines = val.split("\n")
                r_inner = []
                for li, seg in enumerate(lines):
                    if li > 0:
                        r_inner.append("<w:br/>")
                    r_inner.append(f'<w:t xml:space="preserve">{xml_escape(seg)}</w:t>')
                tcs.append(
                    f'<w:tc><w:tcPr><w:tcW w:w="{cw}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
                    f'<w:p><w:pPr><w:jc w:val="{al}"/><w:spacing w:before="20" w:after="20" w:line="252" w:lineRule="auto"/></w:pPr>'
                    f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
                    f'<w:color w:val="111111"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'
                    f'{"".join(r_inner)}</w:r></w:p></w:tc>'
                )
            trs.append(f'<w:tr><w:trPr><w:cantSplit/></w:trPr>{"".join(tcs)}</w:tr>')

        tbl_xml = (
            f'<w:tbl>'
            f'<w:tblPr>'
            f'<w:tblW w:w="{total_w}" w:type="dxa"/>'
            f'<w:jc w:val="center"/>'
            f'{bdr}{mar}'
            f'</w:tblPr>'
            f'<w:tblGrid>{grid}</w:tblGrid>'
            f'{"".join(trs)}'
            f'</w:tbl>'
        )
        self.body_parts.append(tbl_xml)
        self.body_parts.append(f'<w:p><w:pPr><w:spacing w:before="0" w:after="{after_space}"/></w:pPr></w:p>')

    def callout(self, text: str):
        tbl_xml = (
            '<w:tbl><w:tblPr>'
            '<w:tblW w:w="9026" w:type="dxa"/><w:jc w:val="center"/>'
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
            '<w:left w:val="single" w:sz="24" w:space="0" w:color="4B5563"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="D1D5DB"/>'
            '</w:tblBorders>'
            '<w:tblCellMar>'
            '<w:top w:w="90" w:type="dxa"/><w:left w:w="150" w:type="dxa"/>'
            '<w:bottom w:w="90" w:type="dxa"/><w:right w:w="140" w:type="dxa"/>'
            '</w:tblCellMar>'
            '</w:tblPr>'
            '<w:tblGrid><w:gridCol w:w="9026"/></w:tblGrid>'
            '<w:tr><w:trPr><w:cantSplit/></w:trPr>'
            '<w:tc><w:tcPr><w:tcW w:w="9026" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="F3F4F6"/></w:tcPr>'
            '<w:p><w:pPr><w:jc w:val="both"/><w:spacing w:before="0" w:after="0" w:line="252" w:lineRule="auto"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>'
            '<w:color w:val="222222"/><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr>'
            f'<w:t xml:space="preserve">{xml_escape(text)}</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
        )
        self.body_parts.append(tbl_xml)
        self.body_parts.append('<w:p><w:pPr><w:spacing w:before="0" w:after="100"/></w:pPr></w:p>')

    def code_block(self, code: str):
        lines = code.strip("\n").split("\n")
        inner = []
        for i, line in enumerate(lines):
            if i > 0:
                inner.append("<w:br/>")
            inner.append(f'<w:t xml:space="preserve">{xml_escape(line)}</w:t>')
        tbl_xml = (
            '<w:tbl><w:tblPr>'
            '<w:tblW w:w="9026" w:type="dxa"/><w:jc w:val="center"/>'
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="4" w:space="0" w:color="D4D4D8"/>'
            '<w:left w:val="single" w:sz="4" w:space="0" w:color="D4D4D8"/>'
            '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D4D4D8"/>'
            '<w:right w:val="single" w:sz="4" w:space="0" w:color="D4D4D8"/>'
            '</w:tblBorders>'
            '<w:tblCellMar>'
            '<w:top w:w="90" w:type="dxa"/><w:left w:w="140" w:type="dxa"/>'
            '<w:bottom w:w="90" w:type="dxa"/><w:right w:w="140" w:type="dxa"/>'
            '</w:tblCellMar>'
            '</w:tblPr>'
            '<w:tblGrid><w:gridCol w:w="9026"/></w:tblGrid>'
            '<w:tr><w:trPr><w:cantSplit/></w:trPr>'
            '<w:tc><w:tcPr><w:tcW w:w="9026" w:type="dxa"/><w:shd w:val="clear" w:color="auto" w:fill="F5F5F5"/></w:tcPr>'
            '<w:p><w:pPr><w:jc w:val="left"/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/></w:pPr>'
            '<w:r><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/>'
            '<w:color w:val="111111"/><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr>'
            f'{"".join(inner)}</w:r></w:p></w:tc></w:tr></w:tbl>'
        )
        self.body_parts.append(tbl_xml)
        self.body_parts.append('<w:p><w:pPr><w:spacing w:before="0" w:after="100"/></w:pPr></w:p>')

    def save(self, out_path: Path):
        content_types = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Default Extension="png" ContentType="image/png"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
            '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
            '</Types>'
        )

        root_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
            '</Relationships>'
        )

        doc_rels_items = [
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>',
        ]
        for rid, fname, _ in self.media:
            doc_rels_items.append(
                f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{fname}"/>'
            )
        doc_rels = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(doc_rels_items)
            + "</Relationships>"
        )

        styles_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:styles xmlns:w="{W_NS}">'
            '<w:docDefaults>'
            '<w:rPrDefault><w:rPr>'
            '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
            '<w:sz w:val="23"/><w:szCs w:val="23"/>'
            '</w:rPr></w:rPrDefault>'
            '<w:pPrDefault><w:pPr><w:spacing w:after="100" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
            '</w:docDefaults>'
            '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
            '</w:styles>'
        )

        settings_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:settings xmlns:w="{W_NS}">'
            '<w:zoom w:percent="100"/>'
            '<w:defaultTabStop w:val="720"/>'
            '</w:settings>'
        )

        core_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{xml_escape(self.title)}</dc:title>'
            f'<dc:subject>{xml_escape(self.subject)}</dc:subject>'
            f'<dc:creator>{xml_escape(self.author)}</dc:creator>'
            '<cp:keywords>Verilog, SystemVerilog, FPGA, Quartus, LibreLane, SKY130, GDSII, maf_io</cp:keywords>'
            '<dcterms:created xsi:type="dcterms:W3CDTF">2026-12-31T06:30:00Z</dcterms:created>'
            '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-31T06:30:00Z</dcterms:modified>'
            '</cp:coreProperties>'
        )

        app_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
            '<Application>Microsoft Office Word</Application>'
            '</Properties>'
        )

        sect_pr = (
            '<w:sectPr>'
            '<w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="708" w:footer="708" w:gutter="0"/>'
            '</w:sectPr>'
        )

        document_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
            f'<w:body>{"".join(self.body_parts)}{sect_pr}</w:body>'
            '</w:document>'
        )

        with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types)
            zf.writestr("_rels/.rels", root_rels)
            zf.writestr("docProps/core.xml", core_xml)
            zf.writestr("docProps/app.xml", app_xml)
            zf.writestr("word/styles.xml", styles_xml)
            zf.writestr("word/settings.xml", settings_xml)
            zf.writestr("word/_rels/document.xml.rels", doc_rels)
            zf.writestr("word/document.xml", document_xml)
            for _, fname, path in self.media:
                zf.write(path, arcname=f"word/media/{fname}")


def build_report(root: Path):
    figs = root / "docs" / "figures"
    out_docx = root / "Tugas Verilog to Synthesis FPGA and GDS_IndahNovitasariDwiSaputro_101032430028_TK4805.docx"

    doc = DocxBuilder(
        title="Tugas Verilog to Synthesis FPGA and GDS",
        subject="ACK3DAB3 – Aplikasi Sistem Digital",
        author="Indah Novitasari Dwi Saputro",
    )

    # =========================================================================
    # PAGE 1: COVER PAGE (matching Naila Az Zahra's exact Telkom layout)
    # =========================================================================
    doc.p("LAPORAN PROYEK", size_pt=12.5, bold=True, align="center", space_before=120, space_after=240)
    doc.p("ANTARMUKA REGISTER MASUKAN/KELUARAN SINKRON (MAF_IO)", size_pt=12.5, bold=True, align="center", space_before=0, space_after=60)
    doc.p("Sub-Sistem Moving Average Filter 4-Tap untuk Penghalusan Data Sensor Digital", size_pt=12.0, bold=False, align="center", space_before=0, space_after=560)

    doc.figure(figs / "telkom_logo.png", width_cm=4.6, caption=None, space_before=180)
    doc.p("", space_before=360, space_after=120)

    # Identity block (centered via left-spacer column, colons aligned)
    doc.table(
        headers=None,
        rows=[
            ["", "Nama", ":", "Indah Novitasari Dwi Saputro"],
            ["", "Mata Kuliah", ":", "Aplikasi Sistem Digital"],
            ["", "Kelas", ":", "TK-48-05"],
            ["", "NIM", ":", "101032430028"],
        ],
        col_widths_dxa=[2100, 1650, 260, 5016],
        border=False,
        aligns=["left", "left", "center", "left"],
        font_size_pt=12.0,
    )

    doc.p("", space_before=1200, space_after=200)
    doc.p(
        "FAKULTAS TEKNIK ELEKTRO\nTELKOM UNIVERSITY\nBANDUNG\n2026",
        size_pt=12.0,
        bold=True,
        align="center",
        space_before=600,
        space_after=0,
        line_spacing=276,
    )
    doc.page_break()

    # =========================================================================
    # PAGE 2: RINGKASAN SINGKAT & BAB 1 (1.1, 1.2)
    # =========================================================================
    doc.heading1("Ringkasan Singkat", space_before=0)
    doc.p(
        "Laporan ini merangkum implementasi dan alur verifikasi desain individu maf_io "
        "(Synchronous Input/Output Register Interface) dari RTL SystemVerilog hingga realisasi "
        "fisik ASIC. Modul maf_io diekstraksi dari proyek grup Moving Average Filter "
        "(moving_average_core.sv) dengan mempertahankan seluruh lebar sinyal, perilaku reset "
        "sinkron aktif-rendah, serta pewaktuan aslinya. Simulasi RTL dengan Icarus Verilog 12.0 "
        "menyelesaikan 9.421 pemeriksaan (13 skenario protokol berisi 597 keluaran dan 4 suite "
        "uji unit termasuk sapuan menyeluruh 1.024 nilai sum[9:0]) tanpa error pada durasi "
        "180.501 ns, sedangkan lint Verilator 5.020 bersih dari error maupun warning. Berkas "
        "proyek FPGA Cyclone V 5CGXFC7D6F27C6 (fpga_top.sv, maf_io.sdc, maf_io_fpga.qpf/qsf) "
        "telah disiapkan dan lulus sintesis Cyclone V Yosys 0.72 + ABC9 (2 ALUT + 1 NOT, 19 "
        "register, 1 CLKBUF, 40 buffer I/O, 0 problem), namun Fitter ALM dan Fmax Quartus Prime "
        "belum dapat dieksekusi secara lokal karena compiler Quartus Prime tidak terpasang pada "
        "workstation ini. Alur LibreLane 3.1.1 "
        "untuk SkyWater SKY130A (sky130_fd_sc_hd) tuntas pada 81/81 tahap menghasilkan 71 sel "
        "sintesis (790,76 µm²) dan 239 sel standar pasca-PNR (1.283,73 µm² pada die "
        "110,0 × 110,0 µm); setup worst slack +30,065 ns, hold worst slack +0,117 ns, daya "
        "estimasi 47,00 µW pada nom_tt_025C_1v80, serta Magic DRC, KLayout DRC, routing DRC, "
        "Netgen LVS, KLayout XOR, dan antenna seluruhnya bernilai nol."
    )

    doc.heading1("1. Pendahuluan & Gambaran Desain")
    doc.heading2("1.1 Tujuan dan ruang lingkup")
    doc.p(
        "Tujuan tugas “Verilog to Synthesis FPGA and GDS” adalah mengikuti jalur implementasi "
        "sistem digital mulai dari perancangan RTL portabel, pemeriksaan sintaks/lint dan "
        "simulasi self-checking, penyiapan sintesis serta analisis timing FPGA, sampai "
        "place-and-route dan signoff RTL-to-GDSII. Tugas individu ini difokuskan secara "
        "eksklusif pada subsistem Synchronous Input/Output Register Interface (maf_io.sv) yang "
        "diekstraksi secara independen dari inti Moving Average Filter grup ke direktori "
        "Indah_Assignment tanpa mengubah proyek grup asli. Seluruh angka dan status pada "
        "laporan ini berasal langsung dari artefak eksekusi aktual."
    )

    doc.heading2("1.2 Fungsi sistem")
    doc.p(
        "Modul maf_io menangani empat fungsi sinkron utama pada Moving Average Filter 4-tap "
        "8-bit tak bertanda: (1) register sampel masukan pending_sample[7:0] yang menangkap "
        "sample_in[7:0] pada tepi naik clk hanya ketika handshake in_ready && in_valid bernilai "
        "tinggi serta menahannya saat siklus sibuk; (2) logika kombinasional pembagian empat "
        "div4_sample = sum[9:2] yang membuang dua bit terbawah sum[1:0] sehingga menghasilkan "
        "pembulatan ke bawah floor(sum / 4) tanpa pembagi perangkat keras; (3) register keluaran "
        "sample_out[7:0] yang menyimpan div4_sample ketika out_en aktif dan menahan nilai "
        "terakhir pada siklus lainnya; serta (4) sinyal out_valid satu siklus clock. Reset "
        "sinkron aktif-rendah (rst_n = 0) mengosongkan pending_sample, sample_out, dan out_valid "
        "ke nol dengan prioritas tertinggi."
    )
    doc.callout(
        "Batas ruang lingkup: maf_io mengimplementasikan antarmuka register I/O, pembagian "
        "empat sum[9:2], dan logika out_valid secara mandiri. Kontroler FSM 4-state (IDLE, "
        "SUB_OLD, ADD_NEW, OUTPUT) dan akumulator 10-bit diemulasikan oleh testbench tb_maf_io "
        "selama uji protokol 13 skenario. Dua bit LSB sum[1:0] sengaja dibuang untuk trunkasi "
        "pembagian empat."
    )

    # =========================================================================
    # SECTION 1.3: DIAGRAM BLOK DAN BERKAS RTL
    # =========================================================================
    doc.heading2("1.3 Diagram blok dan berkas RTL")
    doc.p(
        "Gambar berikut merangkum antarmuka masukan/keluaran sinkron, gerbang handshake, "
        "register sampel masukan, logika pembagian empat, register keluaran, dan pembangkit "
        "out_valid pada modul maf_io beserta hubungannya dengan datapath inti filter."
    )
    doc.figure(
        figs / "gambar1_blok_fungsi_maf_io.png",
        width_cm=15.0,
        caption="Gambar 1. Blok fungsi maf_io — Synchronous Input/Output Register Interface (diagram proyek).",
    )

    doc.p("Berkas RTL, wrapper, dan verifikasi di Indah_Assignment/", bold=False, space_before=40, space_after=60, keep_next=True)
    doc.table(
        headers=["Berkas", "Peran dalam desain"],
        rows=[
            ["src/maf_io.sv", "Core RTL portabel: register pending_sample[7:0], div-by-4 sum[9:2], register sample_out[7:0], dan out_valid 1 siklus (40 bit port, 17 FF)."],
            ["fpga/fpga_top.sv", "Wrapper FPGA Cyclone V dengan sinkronizer reset 2-FF (rst_sync[1:0]) pada CLOCK_25 yang menginstansiasi src/maf_io.sv tanpa modifikasi."],
            ["tb/tb_maf_io.sv", "Testbench self-checking: 13 skenario protokol filter + 4 uji unit langsung (termasuk sapuan 1.024 nilai sum[9:0])."],
            ["tb/golden_model_io.py", "Model acuan Python yang membangkitkan vektor uji tb/test_vectors_io.txt (input, sum 10-bit, dan output 8-bit)."],
            ["librelane/config.json", "Konfigurasi alur ASIC LibreLane untuk modul maf_io pada PDK SkyWater SKY130A dengan target clock 40,0 ns (25 MHz)."],
        ],
        col_widths_dxa=[2800, 6226],
        aligns=["left", "left"],
        font_size_pt=10.5,
    )
    doc.p(
        "Seluruh berkas RTL menggunakan SystemVerilog synthesizable murni tanpa primitif vendor "
        "maupun latch tak disengaja. Antarmuka port total berjumlah 40 bit (clk, rst_n, "
        "in_valid, in_ready, sample_in[7:0], pending_sample[7:0], out_en, sum[9:0], out_valid, "
        "dan sample_out[7:0])."
    )

    # =========================================================================
    # SECTION 2: VERIFIKASI SIMULASI RTL
    # =========================================================================
    doc.page_break()
    doc.heading1("2. Verifikasi Simulasi RTL", space_before=0)
    doc.p(
        "Verifikasi dijalankan dari root direktori Indah_Assignment melalui Makefile atau skrip "
        "tb/run.sh. Target make lint menjalankan Verilator 5.020 (--lint-only -Wall) terhadap "
        "src/maf_io.sv. Target make sim membangkitkan vektor acuan Python, mengompilasi RTL dan "
        "tb/tb_maf_io.sv dengan Icarus Verilog 12.0 (-g2012 -Wall), lalu memeriksa seluruh "
        "skenario protokol (warm-start, konstan 0/255, step, impulse, alternating, batas "
        "aritmetika, aliran acak seed 0xA5D16 sebanyak 512 sampel, back-to-back, idle gaps, "
        "serta reset pada fase SUB_OLD, ADD_NEW, dan OUTPUT) ditambah 4 uji unit langsung."
    )
    doc.table(
        headers=["Pemeriksaan", "Tool / perintah", "Hasil terakhir"],
        rows=[
            ["Lint RTL", "Verilator 5.020 · make lint", "Bersih, 0 error, 0 warning"],
            ["Simulasi testbench", "Icarus Verilog 12.0 · make sim", "checks=9421; errors=0; RESULT: PASS"],
            ["Cakupan pengujian", "tb/tb_maf_io.sv + golden_model_io.py", "13 skenario (597 output, 1.740 siklus busy, 3 reset) + 4 uji unit (1.024 nilai sum)"],
            ["Durasi simulasi", "tb/tb_maf_io.sv (clock 25 MHz / 40 ns)", "180.501 ns"],
            ["Sintesis generik", "Yosys 0.33 · make synth (-noabc)", "18 sel generik (17 FF + 1 AND); check -assert: 0 problem"],
            ["Gelombang", "tb/waveform_maf_io.vcd · make wave", "VCD 780 KB tersimpan; preset tb/maf_io_view.gtkw"],
        ],
        col_widths_dxa=[2200, 3100, 3726],
        aligns=["left", "left", "left"],
        font_size_pt=10.5,
    )

    doc.p(
        "Pada skenario pembuka reset_warm_start, urutan sampel masukan [4, 8, 12, 16, 20] "
        "ditangkap oleh register pending_sample saat in_ready && in_valid aktif, lalu "
        "menghasilkan akumulasi sum = [4, 12, 24, 40, 56] dan keluaran ter-registrasi "
        "sample_out = sum[9:2] = [1, 3, 6, 10, 14] tepat tiga siklus clock setelah setiap "
        "handshake diterima, diiringi pulsa out_valid selama satu siklus clock. Gambar 2 "
        "menampilkan ekstraksi sinyal aktual dari tb/waveform_maf_io.vcd (skala waktu 1 ps), "
        "sedangkan Gambar 3 memperlihatkan tampilan gelombang simulasi pada GTKWave."
    )
    doc.figure(
        figs / "gambar2_respons_vcd_maf_io.png",
        width_cm=15.0,
        caption="Gambar 2. Respons penangkapan sampel dan keluaran pembagian empat maf_io dari ekstraksi VCD.",
    )
    doc.figure(
        figs / "gambar3_gtkwave_waveform.png",
        width_cm=15.4,
        caption="Gambar 3. Waveform simulasi tb_maf_io pada GTKWave (skenario reset_warm_start, 0–1120 ns).",
    )

    # =========================================================================
    # SECTION 3: SINTESIS DAN IMPLEMENTASI FPGA (QUARTUS PRIME & YOSYS CYCLONE V)
    # =========================================================================
    doc.page_break()
    doc.heading1("3. Sintesis dan Implementasi FPGA (Quartus Prime & Yosys Cyclone V)", space_before=0)
    doc.p(
        "Wrapper khusus papan FPGA berada di fpga/fpga_top.sv. Wrapper menghubungkan clock "
        "CLOCK_25, reset aktif-rendah KEY0_RST_N melalui sinkronizer reset 2-FF (rst_sync[1:0]), "
        "serta seluruh port antarmuka maf_io; core src/maf_io.sv tidak diubah. Constraint "
        "fpga/maf_io.sdc menetapkan CLOCK_25 pada 25,0 MHz (periode 40,000 ns). Berkas proyek "
        "Quartus (fpga/maf_io_fpga.qpf dan fpga/maf_io_fpga.qsf) menargetkan Intel/Altera "
        "Cyclone V 5CGXFC7D6F27C6 dengan top-level fpga_top.",
        size_pt=11.0,
        space_after=60,
        line_spacing=252,
    )
    doc.p(
        "Tool yang dieksekusi secara lokal: Verilator 5.020 (lint) dan Yosys 0.72 + ABC9 "
        "(synth_intel_alm -family cyclonev -top fpga_top). Compiler Quartus Prime (quartus_sh/"
        "quartus_fit/quartus_sta) tidak terpasang pada workstation ini (C:\\altera\\25.1std hanya "
        "memuat Questa Starter Edition 25.1std), sehingga penempatan Fitter ALM dan Fmax "
        "TimeQuest Slow 1100mV 85C belum dieksekusi dan tidak direkayasa.",
        size_pt=10.5,
        space_after=60,
        line_spacing=252,
    )

    doc.table(
        headers=["Metrik implementasi FPGA", "Hasil Aktual (Yosys 0.72 Cyclone V & Status Quartus)"],
        rows=[
            ["Synthesis Status (Yosys 0.72 + ABC9)", "Successful — 0 error, 0 warning (yosys072_cyclonev_alm_synth.log)"],
            ["Combinational ALUTs (Cyclone V)", "2 ALUT (1 MISTRAL_ALUT2 + 1 MISTRAL_ALUT3) + 1 MISTRAL_NOT (< 1% dari 56.480 ALM)"],
            ["Register (MISTRAL_FF)", "19 total (17 core maf_io + 2 sinkronizer rst_sync); 1 MISTRAL_CLKBUF"],
            ["Pin I/O (MISTRAL_IB / MISTRAL_OB)", "40 / 378 (11%) — 23 masukan, 17 keluaran"],
            ["Block memory / DSP / PLL / DLL", "0 / 0 / 0 / 0"],
            ["Fitter ALM & Fmax Slow 1100mV 85C", "Belum dieksekusi secara lokal — Quartus Prime compiler tidak terpasang (maf_io_fpga.qpf siap pakai)"],
        ],
        col_widths_dxa=[3400, 5626],
        aligns=["left", "left"],
        font_size_pt=9.5,
        cell_pad_v=40,
        after_space=40,
    )

    doc.p("Bukti ringkasan sintesis FPGA", bold=True, align="center", space_before=20, space_after=30, keep_next=True)
    doc.figure(
        figs / "gambar4_fpga_flow_summary.png",
        width_cm=15.0,
        caption="Gambar 4. Ringkasan sintesis Cyclone V (Yosys 0.72 + ABC9) dan status jujur Fitter/STA Quartus.",
        space_before=20,
    )

    # Page 7: Timing status & Synthesized RTL Netlist Viewer (matching Naila Page 7)
    doc.page_break()
    doc.p("Bukti tambahan constraint timing & skematik RTL FPGA", bold=True, align="center", space_before=0, space_after=60, keep_next=True)
    doc.figure(
        figs / "gambar5_fpga_timing_summary.png",
        width_cm=15.2,
        caption="Gambar 5. Ringkasan constraint clock CLOCK_25 (25 MHz / 40,0 ns) dan status Slow 1100mV 85C STA.",
        space_before=20,
    )
    doc.p(
        "Skematik RTL hasil sintesis Yosys 0.72 pada top wrapper fpga_top (Gambar 6) "
        "memperlihatkan instansiasi blok inti maf_io:u_core yang tidak dimodifikasi, "
        "sinkronizer reset 2-FF rst_sync ($adff dengan sinyal ARST dari KEY0_RST_N dan CLK "
        "dari CLOCK_25 yang menghasilkan sys_rst_n ke port rst_n inti), serta seluruh jalur "
        "masukan (in_ready, in_valid, out_en, sample_in, sum) dan keluaran (out_valid, "
        "pending_sample, sample_out). Struktur internal register dan pemotongan bit sum[9:2] "
        "berada di dalam blok maf_io:u_core.",
        size_pt=11.0,
        space_after=80,
        line_spacing=260,
    )
    doc.figure(
        figs / "gambar6_fpga_rtl_viewer.png",
        width_cm=15.4,
        caption="Gambar 6. Skematik RTL hasil sintesis top wrapper fpga_top (Yosys 0.72 + Graphviz) menampilkan rst_sync dan maf_io:u_core.",
        space_before=40,
    )
    doc.callout(
        "Catatan kejujuran implementasi FPGA: Gambar 4–6 berasal langsung dari eksekusi aktual "
        "Yosys 0.72 + ABC9 dan Graphviz terhadap fpga/fpga_top.sv + src/maf_io.sv, bukan "
        "tangkapan GUI Quartus Prime. Jalankan 'quartus_sh -t compile_quartus.tcl' atau buka "
        "fpga/maf_io_fpga.qpf di Quartus Prime Lite (Cyclone V) untuk memperoleh laporan Fitter "
        "(.fit.rpt) dan TimeQuest Slow 1100mV 85C Fmax (.sta.rpt)."
    )

    # =========================================================================
    # SECTION 4: REALISASI ASIC RTL-TO-GDSII (LIBRELANE)
    # =========================================================================
    doc.page_break()
    doc.heading1("4. Realisasi ASIC RTL-to-GDSII (LibreLane)", space_before=0)
    doc.p(
        "Alur fisik ASIC dijalankan dengan LibreLane 3.1.1 (Docker container "
        "ghcr.io/librelane/librelane:3.1.1) menggunakan PDK SkyWater SKY130 (sky130A revisi "
        "18519922fbe66f4bb44388c662ab9bb1daa19f53), pustaka sel standar sky130_fd_sc_hd, "
        "konfigurasi librelane/config.json, dan hasil run RUN_2026-12-31_06-09-01 yang tuntas "
        "pada seluruh 81/81 tahap Classic flow. Port clock clk dikonstraint 40,0 ns (25 MHz). "
        "Karena maf_io memiliki 40 pin I/O dengan hanya 17 flip-flop, floorplan ditetapkan "
        "dengan FP_SIZING = absolute, DIE_AREA = [0, 0, 110, 110] µm, serta pitch PDN "
        "PDN_VPITCH = PDN_HPITCH = 30 µm (VWIDTH = HWIDTH = 2 µm, VOFFSET = HOFFSET = 5 µm, "
        "PDN_SKIPTRIM = true) agar seluruh pin perimeter dan jalur daya terpasang bersih tanpa "
        "kongesti."
    )

    doc.p("Hasil metrik dan signoff", bold=True, align="center", space_before=30, space_after=40, keep_next=True)
    doc.table(
        headers=["Metrik", "Nilai dari final/metrics.json / laporan run"],
        rows=[
            ["Sel standar (Yosys pre-PNR)", "71 sel (790,76 µm²), terdiri atas 17 DFF sky130_fd_sc_hd__dfxtp_1 (340,33 µm² / 43,04%) dan 54 sel kombinasional/buffer"],
            ["Sel standar (post-PNR)", "239 sel standar seluas 1.283,73 µm² (total 993 instans termasuk 754 filler/decap; 119 tap cell; 4 clock buffer; 45 timing repair buffer)"],
            ["Core / die", "Core 8.608,26 µm² (98,90 × 87,04 µm); die 110,0 × 110,0 µm (12.100,0 µm²)"],
            ["Utilisasi sel standar", "14,91% (area dibatasi oleh perimeter 40 pin I/O dan grid daya PDN)"],
            ["Setup WS (target 40,0 ns)", "Worst +30,065 ns (max_ss_100C_1v60); nominal +30,849 ns (nom_tt_025C_1v80)"],
            ["Hold WS", "Worst +0,117 ns (min_ff_n40C_1v95); nominal +0,341 ns (nom_tt_025C_1v80)"],
            ["WNS / TNS (9 corner PVT)", "0 / 0 (0 pelanggaran setup maupun hold)"],
            ["Estimasi Fmax OpenSTA", "370,79 MHz (max_ss_100C_1v60, worst corner); 682,70 MHz (nom_tt_025C_1v80); 957,72 MHz (min_ff_n40C_1v95)"],
            ["Jalur kritis Setup (max_ss)", "_118_ (dfxtp_1) -> output23 (buf_2) -> port pending_sample[1]; arrival 1,685 ns vs required 31,750 ns"],
            ["Daya total (25 MHz)", "47,00 µW pada nom_tt_025C_1v80 (internal 35,065 µW; switching 11,932 µW; leakage 2,584 nW; clock 42,6%, seq 39,0%, comb 18,4%); agregat worst-corner metrics.json 54,77 µW"],
            ["DRC / LVS / XOR / Antenna", "Magic DRC 0; KLayout DRC 0; routing DRC 0; Netgen LVS 0; KLayout XOR 0; antenna 0"],
            ["Wirelength & Worst IR drop", "Panjang rute total 2.305 µm (maks net 194,02 µm); worst IR drop 0,014 mV (VPWR)"],
        ],
        col_widths_dxa=[2650, 6376],
        aligns=["left", "left"],
        font_size_pt=9.5,
        cell_pad_v=40,
        after_space=40,
    )

    doc.p(
        "Seluruh sembilan corner PVT (nom/min/max × tt/ss/ff) menunjukkan WNS/TNS = 0 dengan "
        "margin setup lebih dari 30 ns terhadap target 40 ns, serta tidak ada pelanggaran DRV "
        "(max slew = 0, max cap = 0, max fanout = 0).",
        size_pt=10.5,
        space_after=60,
        line_spacing=252,
    )
    doc.callout(
        "Catatan DRV & pin antenna: seluruh 9 corner mencatat 0 pelanggaran max slew, max cap, "
        "dan max fanout. Pemeriksa Odb.CheckDesignAntennaProperties mencatat 2 pin masukan tanpa "
        "beban gate (sum[0] dan sum[1]), yang memang sengaja dibuang oleh logika pembagian empat "
        "sum[9:2]; jumlah pelanggaran antenna akhir tetap 0."
    )

    # =========================================================================
    # SECTION 4.1: KELUARAN LAYOUT DAN PEMERIKSAAN FISIK
    # =========================================================================
    doc.page_break()
    doc.heading2("4.1 Keluaran layout dan pemeriksaan fisik", space_before=0)
    doc.p(
        "Streamout layout ASIC tersedia di librelane/runs/RUN_2026-12-31_06-09-01/final/gds/"
        "maf_io.gds (tersalin juga di librelane/gds/maf_io.gds, 474 KB). Salinan streamout "
        "KLayout berada di final/klayout_gds/maf_io.klayout.gds (265 KB). Gambar 7 merupakan "
        "tampilan GDS desain maf_io yang dibuka langsung di KLayout dengan berkas layer "
        "properties sky130A.lyp, memperlihatkan barisan sel standar, strap daya vertikal/horizontal "
        "met4/met5, jalur routing, dan pin perimeter pada die 110 × 110 µm."
    )
    doc.figure(
        figs / "gambar7_klayout_gds_window.png",
        width_cm=15.6,
        caption="Gambar 7. Overview GDS maf_io pada teknologi SkyWater SKY130A di KLayout (die 110 × 110 µm).",
    )

    doc.p("Ringkasan signoff fisik", bold=True, align="center", space_before=40, space_after=60, keep_next=True)
    doc.table(
        headers=["Pemeriksaan", "Hasil"],
        rows=[
            ["Magic DRC", "0 error"],
            ["KLayout DRC", "0 error"],
            ["Detailed routing DRC", "0 error pada iterasi akhir (iterasi 3)"],
            ["LVS (Netgen)", "0 error / perbedaan perangkat, net, dan pin"],
            ["XOR streamout", "0 perbedaan"],
            ["Antenna", "0 net / 0 pin melanggar"],
            ["IR drop terburuk", "0,014 mV (VPWR) / 0,014 mV (VGND)"],
        ],
        col_widths_dxa=[3800, 5226],
        aligns=["left", "left"],
        font_size_pt=10.5,
    )
    doc.p(
        "Artefak final pada folder run juga menyertakan gate-level netlist (nl dan pnl), LEF, "
        "DEF, SPEF, SDF untuk 9 corner, serta GDSII. Keberadaan berkas SDF tidak berarti "
        "simulasi gate-level SDF sudah dijalankan; simulasi pasca-layout tersebut dapat "
        "dilakukan sebagai langkah verifikasi lanjutan."
    )

    # =========================================================================
    # SECTION 5: PERBANDINGAN FPGA VS ASIC DAN KESIMPULAN
    # =========================================================================
    doc.page_break()
    doc.heading1("5. Perbandingan FPGA vs ASIC dan Kesimpulan", space_before=0)
    doc.table(
        headers=["Aspek", "FPGA Cyclone V (fpga_top)", "ASIC SkyWater SKY130A (maf_io)"],
        rows=[
            ["Target clock", "25,0 MHz (40,0 ns pada maf_io.sdc); Fmax Quartus belum dieksekusi secara lokal (compiler Quartus Prime absen).", "25,0 MHz (40,0 ns); setup WS +30,065 ns (max_ss) dan +30,849 ns (nom_tt); estimasi Fmax 370,79 MHz worst corner."],
            ["Area / resource", "Quartus Fitter ALM belum dieksekusi. Sintesis Yosys 0.72 + ABC9 (Cyclone V): 2 ALUT + 1 NOT, 19 FF (17 core + 2 rst_sync), 1 CLKBUF, 40 I/O buffer, 0 DSP/BRAM/PLL.", "Yosys: 71 sel (790,76 µm², 17 FF). Post-PNR: 239 sel standar (1.283,73 µm²), die 110 × 110 µm, utilisasi 14,91%."],
            ["Daya", "Belum diukur dengan Quartus Power Analyzer pada mesin ini.", "Estimasi 47,00 µW pada nom_tt_025C_1v80 (clock 42,6%, sequential 39,0%, combinational 18,4%); worst-corner 54,77 µW."],
            ["Signoff fisik", "Berkas .qpf/.qsf/.sdc siap pakai; bitstream .sof menunggu Quartus Prime Lite.", "81/81 tahap tuntas: Magic DRC 0, KLayout DRC 0, routing DRC 0, LVS 0, XOR 0, antenna 0, WNS/TNS 0."],
            ["Fleksibilitas", "Dapat dikonfigurasi ulang; cocok untuk prototipe dan integrasi modul Moving Average Filter di papan.", "Layout fisik spesifik proses SKY130; perubahan desain memerlukan pengulangan alur LibreLane."],
        ],
        col_widths_dxa=[1750, 3538, 3738],
        aligns=["left", "left", "left"],
        font_size_pt=9.5,
        cell_pad_v=40,
        after_space=40,
    )

    doc.heading2("Kesimpulan", space_before=60)
    for item in [
        "a) Modul maf_io berhasil diekstraksi secara mandiri dari moving_average_core.sv dengan mempertahankan lebar sinyal (40 bit port, 17 flip-flop), reset sinkron aktif-rendah, pembagian empat sum[9:2], retensi sample_out, dan pulsa out_valid satu siklus; lint Verilator 5.020 bersih (0 error/warning) dan simulasi Icarus Verilog 12.0 lulus 9.421 pemeriksaan (0 error, RESULT: PASS).",
        "b) Berkas implementasi FPGA Cyclone V 5CGXFC7D6F27C6 (fpga_top.sv, maf_io.sdc, maf_io_fpga.qpf/qsf) lulus lint Verilator dan sintesis penuh Cyclone V Yosys 0.72 + ABC9 (2 ALUT + 1 NOT, 19 FF, 1 CLKBUF, 40 I/O buffer, 0 problem), namun Fitter ALM dan Fmax Quartus belum dijalankan karena compiler Quartus Prime tidak terpasang pada workstation ini.",
        "c) Alur ASIC LibreLane 3.1.1 pada PDK SkyWater SKY130A tuntas pada seluruh 81/81 tahap menghasilkan GDSII maf_io.gds dengan setup/hold slack positif pada 9 corner (WNS/TNS = 0), daya 47,00 µW (nom_tt_025C_1v80), serta 0 pelanggaran pada DRC, LVS, XOR, dan antenna.",
        "d) Langkah lanjut yang disarankan: jalankan kompilasi Quartus Prime Lite pada maf_io_fpga.qpf untuk memperoleh .fit.rpt, .sta.rpt, dan tangkapan RTL Viewer/Flow Summary, integrasikan maf_io kembali bersama modul FSM dan akumulator anggota kelompok lain, serta jalankan simulasi gate-level SDF.",
    ]:
        doc.p(item, size_pt=10.0, align="both", space_before=0, space_after=40, line_spacing=245)

    doc.heading2("Daftar perintah reproduksi", space_before=60)
    doc.p(
        "Jalankan dari direktori Indah_Assignment/. Tool simulasi dan sintesis generik tersedia "
        "pada .tools/ubuntu-noble-amd64, sedangkan LibreLane 3.1.1 berjalan via .venv-librelane "
        "dan Docker (PDK sky130A diunduh oleh Ciel).",
        size_pt=9.5,
        space_after=40,
        line_spacing=240,
    )
    doc.code_block(
        "make lint\n"
        "make sim\n"
        "make synth\n"
        "make wave\n"
        "make fpga\n"
        "make asic"
    )

    doc.heading2("Sumber artefak utama", space_before=40)
    doc.p(
        "RTL dan testbench: Indah_Assignment/src/maf_io.sv, tb/tb_maf_io.sv, tb/golden_model_io.py, "
        "tb/lint.log, tb/simulation.log, tb/synthesis.log, dan tb/waveform_maf_io.vcd. "
        "FPGA: fpga/fpga_top.sv, fpga/maf_io.sdc, fpga/maf_io_fpga.qpf, fpga/maf_io_fpga.qsf, "
        "fpga/reports/yosys072_cyclonev_alm_synth.log, fpga/reports/fpga_top_rtl.dot, dan fpga/reports/quartus_compile_attempt.log. "
        "ASIC: librelane/config.json, librelane/metrics_summary.json, librelane/gds/maf_io.gds, "
        "dan librelane/runs/RUN_2026-12-31_06-09-01/final/.",
        size_pt=9.5,
        align="left",
        space_after=0,
        line_spacing=240,
    )

    doc.save(out_docx)
    print(f"Saved Word document: {out_docx} ({out_docx.stat().st_size} bytes)")


if __name__ == "__main__":
    build_report(Path(__file__).resolve().parent.parent)
