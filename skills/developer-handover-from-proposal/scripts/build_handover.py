#!/usr/bin/env python3
"""Build a developer handover .docx from pandoc markdown. Standard library plus pandoc only.

Usage: python3 scripts/build_handover.py handover.md out.docx

The markdown starts with front matter holding client, phase, project and month
(see references/skeleton.md). The script writes the title block, builds a styled
pandoc reference document (fonts, headings, table style, callout box, header,
footer with page number), runs pandoc, and prints the page count when soffice
and pdfinfo are installed.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape

NAVY, BLUE, GREY, TINT, TINT2, LINE = "17365D", "1F4E79", "646E78", "EAF1F8", "F2F6FA", "C9D3DD"
FONT = "Aptos"
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
REQUIRED = ("client", "phase", "project", "month")

LUA_FILTER = """
-- Bold the first cell of every body row, so row labels stand out.
local function bold_first(row)
  local cell = row.cells[1]
  if cell then
    for _, block in ipairs(cell.contents) do
      if block.t == "Plain" or block.t == "Para" then
        block.content = { pandoc.Strong(block.content) }
      end
    end
  end
end
function Table(tbl)
  for _, body in ipairs(tbl.bodies) do
    for _, row in ipairs(body.body) do bold_first(row) end
  end
  return tbl
end
"""


def rpr(size, bold=False, color=None):
    out = '<w:rFonts w:ascii="%s" w:hAnsi="%s" w:eastAsia="%s" w:cs="%s"/>' % ((FONT,) * 4)
    if bold:
        out += "<w:b/>"
    if color:
        out += '<w:color w:val="%s"/>' % color
    return "<w:rPr>%s<w:sz w:val=\"%d\"/><w:szCs w:val=\"%d\"/></w:rPr>" % (out, size, size)


def para_style(sid, name, size, bold=False, color=None, before=0, after=0, based="Normal", ppr_extra=""):
    return (
        '<w:style w:type="paragraph" w:customStyle="1" w:styleId="%s"><w:name w:val="%s"/><w:basedOn w:val="%s"/>'
        '<w:qFormat/><w:pPr>%s<w:spacing w:before="%d" w:after="%d" w:line="259" w:lineRule="auto"/></w:pPr>%s</w:style>'
        % (sid, name, based, ppr_extra, before * 20, after * 20, rpr(size * 2 if size == int(size) else int(size * 2), bold, color))
    )


def border(side, sz, color, space=4):
    return '<w:%s w:val="single" w:sz="%d" w:space="%d" w:color="%s"/>' % (side, sz, space, color)


def style_block():
    heading = lambda sid, name, size, color, before, after, bdr: (
        '<w:style w:type="paragraph" w:styleId="%s"><w:name w:val="%s"/><w:basedOn w:val="Normal"/><w:next w:val="BodyText"/>'
        '<w:uiPriority w:val="9"/><w:qFormat/><w:pPr><w:keepNext/><w:keepLines/>%s'
        '<w:spacing w:before="%d" w:after="%d"/><w:outlineLvl w:val="%d"/></w:pPr>%s</w:style>'
        % (sid, name, bdr, before * 20, after * 20, int(sid[-1]) - 1, rpr(int(size * 2), True, color))
    )
    table_style = (
        '<w:style w:type="table" w:customStyle="1" w:styleId="Table"><w:name w:val="Table"/><w:basedOn w:val="TableNormal"/>'
        '<w:uiPriority w:val="59"/><w:qFormat/><w:tblPr><w:tblStyleRowBandSize w:val="1"/><w:tblBorders>%s</w:tblBorders>'
        '<w:tblCellMar><w:top w:w="40" w:type="dxa"/><w:left w:w="80" w:type="dxa"/><w:bottom w:w="40" w:type="dxa"/>'
        '<w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/><w:color w:val="FFFFFF"/></w:rPr>'
        '<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="%s"/></w:tcPr></w:tblStylePr>'
        '<w:tblStylePr w:type="band2Horz"><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="%s"/></w:tcPr></w:tblStylePr></w:style>'
        % ("".join(border(s, 4, LINE, 0) for s in ("top", "left", "bottom", "right", "insideH", "insideV")), NAVY, TINT2)
    )
    callout_ppr = "<w:pBdr>%s</w:pBdr><w:shd w:val=\"clear\" w:color=\"auto\" w:fill=\"%s\"/><w:ind w:left=\"120\" w:right=\"120\"/>" % (border("left", 24, BLUE), TINT)
    parts = [
        para_style("Normal", "Normal", 9.5, after=3).replace(' w:customStyle="1"', ' w:default="1"'),
        para_style("BodyText", "Body Text", 9.5, after=3),
        para_style("FirstParagraph", "First Paragraph", 9.5, after=3),
        para_style("Compact", "Compact", 8.5, after=1),
        heading("Heading1", "heading 1", 13, BLUE, 8, 3, "<w:pBdr>%s</w:pBdr>" % border("bottom", 6, BLUE)),
        heading("Heading2", "heading 2", 10.5, NAVY, 5, 2, ""),
        para_style("Client", "Client", 20, True, NAVY),
        para_style("ProjectTitle", "ProjectTitle", 14, True, BLUE, after=1),
        para_style("DocSubtitle", "DocSubtitle", 9, False, GREY, after=4),
        para_style("Callout", "Callout", 9.5, False, NAVY, after=4, ppr_extra=callout_ppr),
        table_style,
    ]
    return parts


def part_xml(kind, inner):
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:%s %s>%s</w:%s>' % (kind, W, inner, kind)


def run(text, size=16, bold=False):
    return '<w:r><w:rPr><w:b w:val="%d"/><w:color w:val="%s"/><w:sz w:val="%d"/></w:rPr><w:t xml:space="preserve">%s</w:t></w:r>' % (
        1 if bold else 0, GREY, size, escape(text))


def build_reference(path, meta):
    data = subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"], capture_output=True, check=True).stdout
    with open(path, "wb") as fh:
        fh.write(data)
    zin = zipfile.ZipFile(path)
    files = {n: zin.read(n) for n in zin.namelist()}
    zin.close()

    styles = files["word/styles.xml"].decode("utf-8")
    for sid in ("Normal", "BodyText", "FirstParagraph", "Compact", "Heading1", "Heading2", "Table"):
        styles = re.sub(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % sid, "", styles, flags=re.S)
    styles = styles.replace("</w:styles>", "".join(style_block()) + "</w:styles>")
    files["word/styles.xml"] = styles.encode("utf-8")

    footer_text = "%s %s: %s | Internal implementation guide | Page " % (meta["client"], meta["phase"], meta["project"])
    files["word/header1.xml"] = part_xml("hdr", '<w:p><w:pPr><w:jc w:val="right"/></w:pPr>%s</w:p>' % run("DEVELOPER HANDOVER", 16, True)).encode()
    page = ('<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r>')
    files["word/footer1.xml"] = part_xml("ftr", "<w:p>%s%s</w:p>" % (run(footer_text), page)).encode()

    rels = files["word/_rels/document.xml.rels"].decode("utf-8")
    base = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
    rels = rels.replace("</Relationships>",
                        '<Relationship Id="rIdHdr1" Type="%sheader" Target="header1.xml"/>'
                        '<Relationship Id="rIdFtr1" Type="%sfooter" Target="footer1.xml"/></Relationships>' % (base, base))
    files["word/_rels/document.xml.rels"] = rels.encode("utf-8")
    ctypes = files["[Content_Types].xml"].decode("utf-8")
    ctypes = ctypes.replace("</Types>",
                            '<Override PartName="/word/header1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.header+xml"/>'
                            '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
    files["[Content_Types].xml"] = ctypes.encode("utf-8")

    sect = ('<w:sectPr><w:headerReference w:type="default" r:id="rIdHdr1"/><w:footerReference w:type="default" r:id="rIdFtr1"/>'
            '<w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="790" w:right="979" w:bottom="790" w:left="979" w:header="360" w:footer="360" w:gutter="0"/></w:sectPr>')
    doc = files["word/document.xml"].decode("utf-8")
    doc = re.sub(r"<w:sectPr\s*/>|<w:sectPr[ >].*?</w:sectPr>", "", doc, flags=re.S)
    doc = doc.replace("</w:body>", sect + "</w:body>")
    files["word/document.xml"] = doc.encode("utf-8")

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
        zout.writestr("[Content_Types].xml", files.pop("[Content_Types].xml"))
        for name, blob in files.items():
            zout.writestr(name, blob)


def read_front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        sys.exit("Missing front matter. Start the file with --- and client, phase, project, month.")
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        if k.strip():
            meta[k.strip()] = v.strip().strip("\"'")
    for key in REQUIRED:
        if not meta.get(key):
            sys.exit("Front matter key missing: %s" % key)
    return meta, m.group(2)


def drop_empty_duplicates(docx):
    """Pandoc appends an empty copy of each custom style, which overrides ours. Remove the copies."""
    with zipfile.ZipFile(docx) as zin:
        files = [(i, zin.read(i.filename)) for i in zin.infolist()]
    with zipfile.ZipFile(docx, "w", zipfile.ZIP_DEFLATED) as zout:
        for info, blob in files:
            if info.filename == "word/styles.xml":
                text = blob.decode("utf-8")
                for sid in ("Client", "ProjectTitle", "DocSubtitle", "Callout"):
                    text = re.sub(r'<w:style [^>]*w:styleId="%s"[^>]*><w:name w:val="%s" ?/><w:basedOn w:val="BodyText" ?/><w:qFormat ?/></w:style>' % (sid, sid), "", text)
                blob = text.encode("utf-8")
            zout.writestr(info, blob)


def page_count(docx, outdir):
    if not (shutil.which("soffice") and shutil.which("pdfinfo")):
        return None
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", outdir, docx], capture_output=True, timeout=180)
    pdf = os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + ".pdf")
    out = subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    found = re.search(r"Pages:\s+(\d+)", out)
    return (int(found.group(1)), pdf) if found else None


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    if not shutil.which("pandoc"):
        print("pandoc is not installed. See https://pandoc.org/installing.html", file=sys.stderr)
        return 1
    src, out = argv
    with open(src, encoding="utf-8") as fh:
        meta, body = read_front_matter(fh.read())
    if re.search("[—–]", body):
        print("WARNING: em or en dash found in the markdown. Remove it.", file=sys.stderr)
    title = (
        '::: {custom-style="Client"}\n%s\n:::\n\n'
        '::: {custom-style="ProjectTitle"}\n%s: %s\n:::\n\n'
        '::: {custom-style="DocSubtitle"}\nDeveloper Handover & Implementation Guide | %s\n:::\n\n'
        % (meta["client"].upper(), meta["phase"], meta["project"], meta["month"])
    )
    tmp = tempfile.mkdtemp()
    ref, md, lua = (os.path.join(tmp, n) for n in ("reference.docx", "in.md", "first-col.lua"))
    build_reference(ref, meta)
    with open(md, "w", encoding="utf-8") as fh:
        fh.write(title + body)
    with open(lua, "w", encoding="utf-8") as fh:
        fh.write(LUA_FILTER)
    subprocess.run(["pandoc", md, "-f", "markdown+pipe_tables+fenced_divs", "-t", "docx", "--reference-doc", ref,
                    "--lua-filter", lua, "--columns=60", "-o", out], check=True)
    drop_empty_duplicates(out)
    pages = page_count(out, tmp)
    if pages:
        print("Built %s: %d pages (target 3). PDF preview: %s" % (out, pages[0], pages[1]))
    else:
        print("Built %s. Install soffice and pdfinfo to get a page count." % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
