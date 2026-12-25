"""Measures how a PDF looks and is numbered: fonts, bold, indents, table margins, table of contents,
heading/table numbers, requirement codes and leftover draft text.

QA Consult's AI reads plain text, in which bold, fonts and positions do not exist. Everything here comes
from the PDF itself (PDFium), so each finding names the page and the measured value, and no AI is used.
"""
import ctypes
import logging
import re
from collections import Counter, defaultdict

logger = logging.getLogger(__name__)

MM = 72 / 25.4  # points per millimetre
_HEADING_RE = re.compile(r'^(\d{1,2}(?:\.\d{1,2}){0,3})(\.?)\s+(?=[^\d\s])')
_CAPTION_RE = re.compile(r'^(ตาราง(?:ที่)?|รูป(?:ภาพ)?(?:ที่)?|ภาพ(?:ที่)?|Table|Figure)\s*(\d{1,3})\b[.:]?\s*(.*)$', re.I)
_LEADER_RE = re.compile(r'(?:\.{4,}|…{2,}|_{4,})\s*(.*)$')
_CONTENTS_TITLE_RE = re.compile(r'^(?:\d{1,2}\.?\s+)?(?:สารบัญ|table\s+of\s+contents|contents)\s*(?:\(.*\))?$', re.I)
# What Word leaves in a table of contents that was never filled in
_CONTENTS_NOTE_RE = re.compile(r'update\s*field|อัปเดตฟิลด์|no table of contents entries|ไม่พบรายการสารบัญ', re.I)
_CODE_RE = re.compile(r'\b([A-Z]{2,6}(?:-[A-Z]{2,6}){0,2})-(\d{2,3}[A-Z]?)(?![\dA-Z])')
_DRAFT_RES = (
    re.compile(r'(?:จะ\s*)?(?:update|อัปเดต|อัพเดต|แก้(?:ไข)?|เพิ่ม(?:เติม)?|ใส่)\s*(?:ที\s*หลัง|ภายหลัง)', re.I),
    re.compile(r'\b(?:TODO|FIXME)\b'),  # "Todo" is the status of a task card
    re.compile(r'\blorem ipsum\b', re.I),
    re.compile(r'\[\s*(?:รอ|ใส่|ระบุ|กรอก|insert|to be|TBD)[^\]]{0,60}\]', re.I),
)

# key -> (what it is about, words by which an exit criterion asks for it)
CHECKS = {
    'fonts': ('ฟอนต์และขนาดตัวอักษร', r'ฟอนต์|font|ขนาดตัวอักษร'),
    'bold': ('ตัวหนา/ตัวบาง', r'ตัวหนา|ตัวบาง|\bbold\b'),
    'indent': ('ย่อหน้า', r'ย่อหน้า|indent'),
    'tables': ('ขอบตาราง', r'ตกขอบ|ล้นขอบ|ระยะขอบ|เกินขอบ'),
    'page_numbers': ('เลขหน้า', r'(?<!ตาม)เลขหน้า(?!ใน)'),
    'toc': ('สารบัญ', r'สารบัญ.*(?:ตรงกับ|ถูกต้อง|bookmark)'),
    'numbering': ('เลขหัวข้อและเลขตาราง', r'เลขหัวข้อ|เลขตาราง|ลำดับเลข'),
    'codes': ('รหัสข้อกำหนด', r'รหัส.*(?:ไม่ซ้ำ|ซ้ำกัน|ถูกนิยาม)'),
    'trace': ('Traceability Matrix', r'traceability.*(?:ครอบคลุม|ช่วงรหัส)'),
    'draft': ('ข้อความร่าง', r'ฉบับสะอาด|ข้อความร่าง|clean version|draft comment'),
}
# Things the AI cannot see in plain text: only a measurement may decide them
LAYOUT_ONLY = ('fonts', 'bold', 'indent', 'tables', 'page_numbers')


def _pages(nums, limit=12):
    nums = sorted(set(nums))
    return ', '.join(map(str, nums[:limit])) + (f' และอีก {len(nums) - limit} หน้า' if len(nums) > limit else '')


def _squash(text):
    return re.sub(r'[\s.…]+', '', text or '').lower()


def _family(font):
    return re.sub(r'[-,]?(?:SemiBold|Semibold|Black|Light|Medium|Bold|Italic|Oblique|Regular|MT)+$', '', font.split('+')[-1]) or font


def _is_mark(char):
    """A Thai vowel or tone mark that stands above or below a consonant."""
    return char == '\u0e31' or '\u0e34' <= char <= '\u0e3a' or '\u0e47' <= char <= '\u0e4e'


def _marks_in_place(chars):
    """Some PDFs give a mark before the line it belongs to: "ั 1.3 นิยาม" for "1.3 นิยาม...ศัพท์". The number of the
    heading is then not at the start. Such marks go back behind the consonant they were drawn on."""
    n = 0
    while n < len(chars) and (_is_mark(chars[n][2]) or not chars[n][2].strip()):
        n += 1
    marks, rest = [c for c in chars[:n] if c[2].strip()], list(chars[n:])
    if not marks or not rest:
        return chars
    for mark in marks:
        spot = max((i for i, c in enumerate(rest) if '\u0e01' <= c[2] <= '\u0e2e' and c[1] <= mark[0] + 0.5),
                   key=lambda i: rest[i][1], default=None)
        if spot is None:
            continue
        while spot + 1 < len(rest) and _is_mark(rest[spot + 1][2]):
            spot += 1
        rest.insert(spot + 1, mark)
    return rest


def _column(line, char):
    """Which table cell of its line a character is in; None outside tables."""
    if not line['table']:
        return None
    return id(line['table']), sum(edge <= char[0] + 1 for edge in line['table']['cols'])


def _text_with_whole_codes(page):
    """The text of a page with codes that wrapped after a hyphen put together, but never over two table cells:
    "BR-" at the end of one column and "43)" at the start of another are not BR-43."""
    out, last = '', None
    for line in page['lines']:
        seen = [c for c in line['chars'] if c[2].strip()]
        if not seen:
            continue
        same_cell = iter([_column(line, a) == _column(line, b) for a, b in zip(seen, seen[1:]) if a[2] in '-\ufffe' and b[2].isdigit()])
        text = re.sub(r'-(\s*)(?=\d)', lambda m: '-' if next(same_cell, False) else m.group(0), line['text'])
        wrapped = out.endswith('-') and re.match(r'\d{2,3}\b', text) and last == _column(line, seen[0])
        out += ('' if wrapped or not out else '\n') + text
        last = _column(line, seen[-1])
    return out


def _column_texts(page):
    """The text of each table column from top to bottom, so that a code wrapped inside a cell is whole."""
    columns = defaultdict(list)
    for line in page['lines']:
        if line['table']:
            cells = defaultdict(list)
            for char in line['chars']:
                cells[_column(line, char)].append(char)
            for key, chars in cells.items():
                columns[key].append(_line_text(chars).strip())
    return [re.sub(r'-\n(?=[A-Z\d])', '-', '\n'.join(t for t in texts if t)) for texts in columns.values()]


def _line_text(chars):
    """The characters of one line; cells of a table row touch in the text, so a gap on the page becomes a space."""
    out, end = [], None
    for x, right, char, *_ in chars:
        if end is not None and char.strip() and out[-1].strip() and (x - end > 4 or end - x > 40):
            out.append(' ')
        out.append(char)
        if char.strip():
            end = right
    return re.sub(r' {2,}', ' ', ''.join(out))


def _read_page(page, number, normalize):
    """One page as lines (text, position in points from the top left, bold share, font, size) and tables."""
    import pypdfium2.raw as raw
    width, height = page.get_size()
    text = page.get_textpage()
    rows = {}
    try:
        ox, oy, font_size = ctypes.c_double(), ctypes.c_double(), 0
        box = [ctypes.c_double() for _ in range(4)]
        name, flags, matrix = ctypes.create_string_buffer(128), ctypes.c_int(), raw.FS_MATRIX()
        for i in range(text.count_chars()):
            code = raw.FPDFText_GetUnicode(text, i)
            if code == 2:  # PDFium's sign for a hyphen that ends a line
                code = 45
            if code < 32:
                continue
            raw.FPDFText_GetCharOrigin(text, i, ox, oy)
            raw.FPDFText_GetCharBox(text, i, *box)
            name.value = b''
            raw.FPDFText_GetFontInfo(text, i, name, 128, flags)
            font_size = raw.FPDFText_GetFontSize(text, i)
            if raw.FPDFText_GetMatrix(text, i, matrix):
                font_size *= abs(matrix.d) or 1
            font = name.value.decode('utf-8', 'replace')
            bold = 'bold' in font.lower() or raw.FPDFText_GetFontWeight(text, i) >= 700
            rows.setdefault(round(height - oy.value), []).append(
                (ox.value, box[1].value, chr(code) if code < 0x110000 else '', _family(font), bold, round(font_size * 2) / 2, 'italic' in font.lower()))
    finally:
        text.close()

    lines = []
    for y, chars in sorted(rows.items()):
        if lines and y - lines[-1]['y'] <= 1:  # the same line, rounded to two values
            chars = lines.pop()['chars'] + chars
        chars = _marks_in_place(chars)
        seen = [c for c in chars if c[2].strip()]
        if not seen:
            continue
        lines.append({
            'page': number, 'y': y, 'chars': chars,
            'x0': min(c[0] for c in seen), 'x1': max(c[1] for c in seen),
            'text': normalize(_line_text(chars)).strip(),
            'bold': sum(c[4] for c in seen) / len(seen),
            'font': Counter(c[3] for c in seen).most_common(1)[0][0],
            'size': Counter(c[5] for c in seen).most_common(1)[0][0],
        })

    rects = []
    for obj in page.get_objects(filter=[raw.FPDF_PAGEOBJ_PATH]):
        left, bottom, right, top = obj.get_bounds()
        rects.append((height - top, height - bottom, left, right))
    tables = []
    for top, bottom, left, right in sorted(rects):
        if tables and top <= tables[-1]['bottom'] + 3:
            tab = tables[-1]
            tab['bottom'], tab['x0'], tab['x1'] = max(tab['bottom'], bottom), min(tab['x0'], left), max(tab['x1'], right)
        else:
            tab = {'page': number, 'top': top, 'bottom': bottom, 'x0': left, 'x1': right, 'rects': []}
            tables.append(tab)
        tab['rects'].append((top, bottom, left, right))
    tables = [t for t in tables if _set_grid(t)]
    for line in lines:
        line['table'] = next((t for t in tables if t['top'] <= line['y'] <= t['bottom'] + 2), None)
    return {'number': number, 'width': width, 'height': height, 'lines': lines, 'tables': tables}


def _merge(values, gap):
    out = []
    for v in sorted(values):
        if not out or v - out[-1] > gap:
            out.append(v)
    return out


def _set_grid(table):
    """Column edges and the row edges that cross the first column. False when it is not a table."""
    edges = _merge([r[2] for r in table['rects'] if r[3] - r[2] < 3 and r[1] - r[0] > 5], 4)
    if len(edges) < 3:
        return False
    first = [r for r in table['rects'] if r[1] - r[0] < 3 and r[2] <= edges[0] + 6 and r[3] >= edges[1] - 6]
    table['cols'], table['row_edges'] = edges, _merge([r[0] for r in first], 4)
    return len(table['row_edges']) >= 2


def _first_column(page, table, normalize):
    """[(text of the first cell)] row by row, wrapped lines joined."""
    left, right = table['cols'][0] - 2, table['cols'][1]
    edges, cells = table['row_edges'], []
    for top, bottom in zip(edges, edges[1:] + [table['bottom']]):
        if bottom - top < 6:
            continue
        parts = []
        for line in page['lines']:
            if top - 1 <= line['y'] <= bottom + 1:
                parts.append(''.join(c[2] for c in line['chars'] if left <= c[0] < right).strip())
        cells.append(re.sub(r'\s+', ' ', normalize(''.join(parts))).strip())
    return cells


def _header_line(page, table):
    top, bottom = table['row_edges'][0], table['row_edges'][1]
    chars = [c for l in page['lines'] if top - 1 <= l['y'] <= bottom + 1 for c in l['chars'] if c[2].strip()]
    return (sum(c[4] for c in chars) / len(chars)) if len(chars) >= 4 else None


def read_pdf_layout(pdf_bytes):
    """The measured pages of a PDF (list), text included."""
    import pypdfium2 as pdfium
    from ocr_engine import PDFIUM_LOCK, _normalize_thai_pdf_text as normalize
    with PDFIUM_LOCK:
        pdf = pdfium.PdfDocument(pdf_bytes)
        try:
            pages = []
            for i in range(len(pdf)):
                page = pdf[i]
                try:
                    pages.append(_read_page(page, i + 1, normalize))
                finally:
                    page.close()
            for page in pages:
                for table in page['tables']:
                    table['first_column'] = _first_column(page, table, normalize)
                    table['header_bold'] = _header_line(page, table)
            return pages
        finally:
            pdf.close()


def _toc(pages):
    """(entries, broken lines, pages of the table of contents). Entry: number, title, page or None."""
    entries, broken, toc_pages = [], [], []
    for page in pages:
        if page['number'] > max(15, len(pages) * 0.2):
            break
        leaders = [l for l in page['lines'] if _LEADER_RE.search(l['text'])]
        # A blank to sign or fill in ("ผู้อนุมัติ ______") looks like a leader but leads to no page number
        if not any('Error!' in l['text'] or re.match(r'\d{1,3}$', _LEADER_RE.search(l['text']).group(1).strip()) for l in leaders):
            continue
        if len(leaders) >= 4:
            toc_pages.append(page['number'])
        pending = ''
        for line in page['lines']:
            text = line['text']
            if re.match(r'(?:Bookmark not defined|defined)\.?$', text):
                continue  # the rest of an error message that wrapped
            hit = _LEADER_RE.search(text)
            if 'Error!' in text:
                title = re.split(r'\.{2,}|\s*\.?\s*Error!', f'{pending} {text}'.strip())[0].strip()
                broken.append((page['number'], title))
                entries.append({'title': title, 'target': None, 'page': page['number']})
                pending = ''
                continue
            if not hit:
                pending = f'{pending} {text}'.strip() if (pending or _HEADING_RE.match(text) or _CAPTION_RE.match(text)) else ''
                continue
            title = f'{pending} {text[:hit.start()]}'.strip()
            pending = ''
            number = re.match(r'\d{1,3}$', hit.group(1).strip())
            entries.append({'title': title, 'target': int(number.group()) if number else None, 'page': page['number']})
    return entries, broken, toc_pages


def _empty_toc(pages):
    """Pages with the title of the contents and no entries below it, only the note to update the field."""
    empty = []
    for page in pages:
        if page['number'] > max(15, len(pages) * 0.2):
            break
        lines = [l for l in page['lines'] if page['height'] * 0.06 < l['y'] < page['height'] * 0.94]
        title = next((l for l in lines if _CONTENTS_TITLE_RE.match(l['text'].strip())), None)
        if not title:
            continue
        below = [l for l in lines if l['y'] > title['y'] + 1]
        # A title low on the page may have its entries on the next one
        if all(_CONTENTS_NOTE_RE.search(l['text']) for l in below) and (below or title['y'] < page['height'] * 0.5):
            empty.append(page['number'])
    return empty


def _same_heading(one, other):
    """The same number and the same letters: vowels and tone marks of one of them may have come out in another order."""
    a, b = _HEADING_RE.match(one), _HEADING_RE.match(other)
    if not a or not b or a.group(1) != b.group(1):
        return False
    a, b = Counter(_squash(one)), Counter(_squash(other))
    return sum(((a - b) + (b - a)).values()) <= 1


def _majority(values, share=0.6, least=4):
    """The usual value, or None when the document has no clear habit."""
    if len(values) < least:
        return None
    value, count = Counter(values).most_common(1)[0]
    return value if count / len(values) >= share else None


def _check_traceability(body_pages, headings, defined, add, checks, before):
    """Compares the codes and ranges ("FR-PAY-01–11") of the traceability matrix with the codes defined."""
    chapters = sorted((h['page'], h['y'], h['text']) for h in headings if len(h['no']) == 1)
    for i, (start, _, title) in enumerate(chapters):
        if re.search(r'traceability|ตารางสอบกลับ|การตรวจสอบย้อนกลับ', title, re.I):
            end = chapters[i + 1][0] if i + 1 < len(chapters) else body_pages[-1]['number']
            break
    else:
        return
    wanted = {k for k in defined if re.match(r'(?:FR|REQ|UR|SR|UC)-', k)}
    by_heading = not wanted
    if by_heading:  # each requirement under its own heading, "FR-VS-01 ...", instead of in one table
        starts = [_CODE_RE.match(l['text']) for p in body_pages if p['number'] < start for l in p['lines'] if not l['table'] and l['bold'] > 0.5]
        wanted = {m.group() for m in starts if m and re.match(r'(?:FR|REQ|UR|SR|UC)-', m.group())}
    covered, beyond, nums = set(), {}, []
    last = defaultdict(int)
    for k in wanted:
        group, number = k.rsplit('-', 1)
        last[group] = max(last[group], int(re.sub(r'\D', '', number)))
    for page in body_pages:
        if not start <= page['number'] <= end:
            continue
        text = '\n'.join([l['text'] for l in page['lines']] + [c for t in page['tables'] for c in t['first_column']] + _column_texts(page))
        # "FR-AM-01, 02, 13 ถึง 15": the numbers after the first belong to the same group
        for hit in re.finditer(r'\b((?:FR|REQ|UR|SR|UC)(?:-[A-Z]{2,6}){0,2})-(\d{2,3})((?:\s*(?:,|/|และ|ถึง)\s*\d{2,3}(?![\d-]))+)', text):
            before_it = int(hit.group(2))
            for sign, number in re.findall(r'(,|/|และ|ถึง)\s*(\d{2,3})', hit.group(3)):
                covered |= {(hit.group(1), n) for n in range(before_it if sign == 'ถึง' else int(number), int(number) + 1)}
                before_it = int(number)
        for hit in re.finditer(r'\b((?:FR|REQ|UR|SR|UC)(?:-[A-Z]{2,6}){0,2})-(\d{2,3})(?:\s*[–—-]\s*(\d{2,3})(?!\d))?', text):
            group, first, final = hit.group(1), int(hit.group(2)), int(hit.group(3) or hit.group(2))
            nums.append(page['number'])
            covered |= {(group, n) for n in range(first, final + 1)}
            if hit.group(3) and group in last and final > last[group]:
                beyond[group] = (hit.group(0), last[group])
    if not wanted or not covered:
        return
    missing = defaultdict(list)
    for k in sorted(wanted):
        group, number = k.rsplit('-', 1)
        if (group, int(re.sub(r'\D', '', number))) not in covered:
            missing[group].append(number)
    if missing and by_heading:
        return  # the matrix may write these codes in a short form ("CL-17" for FR-CL-17), so this proves nothing
    if missing:
        add('trace', 'High', f'Traceability Matrix ไม่ครอบคลุม {sum(map(len, missing.values()))} จาก {len(wanted)} ข้อกำหนด',
            ', '.join(f'{g}-{v[0]}' + (f' ถึง {v[-1]}' if len(v) > 1 else '') for g, v in missing.items()), 'เพิ่มข้อกำหนดที่ขาดลงใน Traceability Matrix และแก้ช่วงรหัสให้ตรง', nums)
    if beyond:
        add('trace', 'Medium', f'Traceability Matrix ระบุช่วงรหัสเกินจากที่มีในเล่ม {len(beyond)} กลุ่ม',
            ', '.join(f'{t} (มีถึง {n:02d})' for t, n in beyond.values()), 'แก้ช่วงรหัส หรือเพิ่มรายละเอียดข้อกำหนดที่ขาด', nums)
    checks['trace'] = before


def check_pages(pages):
    """{'checks': {key: {'ok', 'evidence', 'pages'}}, 'findings': [...]} of measured pages."""
    findings = []
    checks = {}

    def add(key, severity, issue, found, fix, nums):
        nums = sorted(set(nums))
        findings.append({
            'severity': severity, 'check_type': f'Document Layout: {CHECKS[key][0]}', 'issue': issue,
            'found_incorrect': found, 'recommendation': fix, 'page_number': nums[0] if nums else None,
            'page_label': f'หน้า {nums[0]}' if nums else 'ภาพรวมทั้งเอกสาร',
            'document_page': f'หน้า {_pages(nums)}' if nums else 'ภาพรวมทั้งเอกสาร',
            'layout_check': key, 'layout_pages': nums,
        })

    entries, broken, toc_pages = _toc(pages)
    empty_toc = [] if entries else _empty_toc(pages)
    # Numbered body text starts after the contents; a last contents line may share a page with chapter 1
    toc_end = toc_pages[-1] if toc_pages else 0
    body = []
    tops = Counter(l['text'] for p in pages for l in p['lines'] if l['y'] < p['height'] * 0.08)
    for page in pages:
        if page['number'] <= toc_end:
            continue
        for line in page['lines']:
            in_margin = line['y'] < page['height'] * 0.08 or line['y'] > page['height'] * 0.94
            # A chapter that starts a page can stand as high as a page header, but a header is on many pages
            if line['y'] < page['height'] * 0.08 and line['bold'] > 0.5 and tops[line['text']] == 1 and _HEADING_RE.match(line['text']):
                in_margin = False
            line['body'] = not in_margin and not line['table'] and not _LEADER_RE.search(line['text'])
            if line['body']:
                body.append(line)
    if len(body) < 10:
        return {'checks': {}, 'findings': []}
    body_pages = [p for p in pages if p['number'] > toc_end]

    headings, captions = [], []
    for line in body:
        cap, head = _CAPTION_RE.match(line['text']), _HEADING_RE.match(line['text'])
        if cap and len(line['text']) < 160:
            captions.append({**line, 'kind': cap.group(1), 'no': int(cap.group(2)), 'title': cap.group(3).strip()})
        elif head:
            parts = head.group(1).split('.')
            headings.append({**line, 'no': tuple(map(int, parts)), 'dot': bool(head.group(2)), 'title': line['text'][head.end():]})
    # "1. text" is a list item unless it is bold; "1.2 text" is a heading as it stands
    headings = [h for h in headings if h['bold'] > 0.5 or len(h['no']) > 1]
    is_heading = {(h['page'], h['y']) for h in headings} | {(c['page'], c['y']) for c in captions}

    # ── Fonts ──
    before = len(findings)
    # Thai and Latin letters apart: a font without Thai letters makes the program borrow another font for them
    used = {'ไทย': defaultdict(Counter), 'อังกฤษ': defaultdict(Counter)}
    for page in body_pages:
        for line in page['lines']:
            for c in line['chars']:
                script = 'ไทย' if '\u0e01' <= c[2] <= '\u0e5b' else 'อังกฤษ' if c[2].isascii() and c[2].isalpha() else None
                if script:
                    used[script][c[3]][page['number']] += 1
    main_font = Counter(l['font'] for l in body).most_common(1)[0][0]
    strays = defaultdict(dict)  # (font, main font) -> {page: letters}
    for script, fonts in used.items():
        usual = max(fonts, key=lambda f: sum(fonts[f].values()), default=None)
        for font, on_pages in fonts.items():
            for number, count in on_pages.items():
                if font != usual and count >= 20 and not re.search(r'Consolas|Courier|Mono', font):
                    strays[font, usual][number] = strays[font, usual].get(number, 0) + count
    for (font, usual), nums in strays.items():
        add('fonts', 'Low', f'ใช้ฟอนต์ {font} ปนกับฟอนต์หลักของเล่ม ({usual}) ในหน้า {_pages(nums)}',
            f'{font} {sum(nums.values()):,} ตัวอักษร', f'เปลี่ยนข้อความในหน้าดังกล่าวเป็นฟอนต์ {usual} ให้เหมือนทั้งเล่ม', nums)
    prose = [l for l in body if (l['page'], l['y']) not in is_heading and l['font'] == main_font and l['bold'] < 0.5]
    main_size = _majority([l['size'] for l in prose])
    if main_size:
        odd = [l for l in prose if abs(l['size'] - main_size) >= 1 and len(l['text']) > 15]
        if odd:
            add('fonts', 'Low', f'ขนาดตัวอักษรของเนื้อหาไม่เท่ากัน: ปกติ {main_size:g} pt แต่พบ '
                f"{', '.join(f'{s:g}' for s in sorted({l['size'] for l in odd}))} pt ในหน้า {_pages([l['page'] for l in odd])}",
                odd[0]['text'][:120], f'ปรับเนื้อหาให้เป็น {main_size:g} pt เท่ากัน', [l['page'] for l in odd])
    for level in (1, 2, 3):
        group = [h for h in headings if len(h['no']) == level]
        size = _majority([h['size'] for h in group])
        odd = [h for h in group if size and abs(h['size'] - size) >= 1]
        if odd:
            add('fonts', 'Low', f'หัวข้อระดับ {level} ขนาดตัวอักษรไม่เท่ากัน: ส่วนใหญ่ {size:g} pt แต่ {len(odd)} หัวข้อเป็น {", ".join(f"{s:g}" for s in sorted({h["size"] for h in odd}))} pt (หน้า {_pages([h["page"] for h in odd])})',
                odd[0]['text'][:120], f'ปรับหัวข้อระดับ {level} เป็น {size:g} pt ทุกหัวข้อ', [h['page'] for h in odd])
    mixed = {}
    for page in body_pages:
        for table in page['tables']:
            if len(table['row_edges']) < 3:
                continue
            sizes = Counter(c[5] for l in page['lines'] if l['table'] is table and l['y'] > table['row_edges'][1] + 1 for c in l['chars'] if c[2].strip())
            total = sum(sizes.values())
            used = sorted(k for k, v in sizes.items() if v >= total * 0.12)
            if total >= 80 and used and used[-1] - used[0] >= 1:
                mixed[page['number']] = used
    if mixed:
        worst = max(mixed, key=lambda n: len(mixed[n]))
        add('fonts', 'Low', f'ตัวอักษรในตารางเดียวกันขนาดไม่เท่ากันในหน้า {_pages(mixed)}',
            f'หน้า {worst} ใช้ {", ".join(f"{s:g}" for s in mixed[worst])} pt ปนกัน', 'ปรับข้อความในตารางให้ขนาดเดียวกัน', list(mixed))
    checks['fonts'] = before

    # ── Bold ──
    before = len(findings)

    def weight(l):
        return 'หนา' if l['bold'] > 0.85 else ('บาง' if l['bold'] < 0.15 else 'หนาบางส่วน')

    for level in (1, 2, 3):
        group = [h for h in headings if len(h['no']) == level]
        usual = _majority([weight(h) for h in group])
        odd = [h for h in group if usual and weight(h) != usual]
        if odd:
            add('bold', 'Low', f'หัวข้อระดับ {level} ใช้ตัวหนา/ตัวบางไม่เหมือนกัน: ส่วนใหญ่เป็นตัว{usual} แต่ {len(odd)} หัวข้อต่างออกไป (หน้า {_pages([h["page"] for h in odd])})',
                ' / '.join(f'หน้า {h["page"]}: {h["text"][:60]} (ตัว{weight(h)})' for h in odd[:5]),
                f'ปรับหัวข้อระดับ {level} ให้เป็นตัว{usual}ทั้งหมด', [h['page'] for h in odd])
        elif len(group) >= 4 and not usual:
            count = Counter(weight(h) for h in group)
            add('bold', 'Low', f'หัวข้อระดับ {level} ใช้ตัวหนา/ตัวบางปนกันโดยไม่มีรูปแบบหลัก: ' + ', '.join(f'ตัว{k} {v} หัวข้อ' for k, v in count.most_common()),
                ' / '.join(h['text'][:50] for h in group[:4]), f'กำหนดรูปแบบเดียวให้หัวข้อระดับ {level}', [h['page'] for h in group])
    headers = [(p['number'], t['header_bold'], t['first_column'][:1]) for p in body_pages for t in p['tables'] if t['header_bold'] is not None]
    if _majority([b > 0.85 for _, b, _ in headers]):
        # A table that goes on from the page before may start with a plain row
        odd = [(n, cell) for (n, b, cell), t in zip(headers, [t for p in body_pages for t in p['tables'] if t['header_bold'] is not None])
               if b < 0.15 and any(c['page'] == n and 0 < t['top'] - c['y'] < 45 for c in captions)]
        if odd:
            add('bold', 'Low', f'หัวตารางในหน้า {_pages([n for n, _ in odd])} เป็นตัวบาง ขณะที่หัวตารางส่วนใหญ่ของเล่มเป็นตัวหนา',
                ' / '.join(f'หน้า {n}: {"".join(c)[:50]}' for n, c in odd[:5]), 'ทำหัวตารางเป็นตัวหนาให้เหมือนทุกตาราง', [n for n, _ in odd])
    # Only the word "ตาราง"/"Figure" itself: Word may set Thai and Latin letters of one style differently
    styles = []
    for c in captions:
        word = [x for x in c['chars'] if x[2].strip()][:len(c['kind'])]
        styles.append((sum(x[4] for x in word) > len(word) / 2, sum(x[6] for x in word) > len(word) / 2))
    usual = _majority(styles)
    odd = [c for c, s in zip(captions, styles) if usual and s != usual]
    if odd:
        add('bold', 'Low', f'ชื่อตาราง/รูปในหน้า {_pages([c["page"] for c in odd])} ใช้ตัวอักษรต่างจากชื่อตารางส่วนใหญ่',
            ' / '.join(c['text'][:50] for c in odd[:4]), 'ใช้รูปแบบ Caption เดียวกันทุกตาราง', [c['page'] for c in odd])
    checks['bold'] = before

    # ── Indents ──
    before = len(findings)

    def by_indent(label, group, fix, key='x0'):
        """A finding when lines of one kind start at different distances from the left edge."""
        if len(group) < 4:
            return
        spots = [round(l[key] / 6) for l in group]
        common = Counter(spots).most_common()
        base = next(l[key] for l, s in zip(group, spots) if s == common[0][0])
        odd = [l for l in group if abs(l[key] - base) > 4]
        if odd:
            add('indent', 'Low', f'{label}เยื้องจากขอบซ้ายไม่เท่ากัน: ส่วนใหญ่ ({len(group) - len(odd)} จาก {len(group)} จุด) เริ่มที่ {base / MM:.0f} มม. '
                f'แต่ {len(odd)} จุดเริ่มที่ {", ".join(f"{v} มม." for v in sorted({round(l[key] / MM) for l in odd}))} (หน้า {_pages([l["page"] for l in odd])})',
                ' / '.join(f'หน้า {l["page"]}: {l["text"][:50]}' for l in odd[:4]), fix, [l['page'] for l in odd])

    for level in (1, 2, 3):
        by_indent(f'หัวข้อระดับ {level} ', [h for h in headings if len(h['no']) == level], f'ตั้ง Indent ของหัวข้อระดับ {level} ใน Style ให้เท่ากัน')
    after_heading, hanging, hung = [], [], []
    previous = None
    for line in body:
        spot = (line['page'], line['y'])
        numbered = re.match(r'^(?:\d{1,2}(?:\.\d{1,2}){0,3}\.?|[-–•◦▪●]|[a-zก-ฮ][.)])\s', line['text'])
        if spot in is_heading:
            previous = ('heading' if _HEADING_RE.match(line['text']) and line['bold'] > 0.5 else 'item', line)
            continue
        if previous and previous[1]['page'] == line['page'] and line['y'] - previous[1]['y'] < 32:
            if previous[0] == 'heading' and not numbered and len(line['text']) > 25 and line['bold'] < 0.5:
                after_heading.append(line)
            elif previous[0] == 'item' and not numbered and previous[1]['x1'] > line['x0'] + 250:
                if line['x0'] < previous[1]['x0'] - 4:
                    hanging.append(line)
                elif line['x0'] > previous[1]['x0'] + 4:
                    hung.append(line)
        previous = ('item' if numbered else 'text', line)
    by_indent('บรรทัดแรกของย่อหน้าใต้หัวข้อ', after_heading, 'ตั้ง First Line Indent ของย่อหน้าเนื้อหาให้เท่ากันทั้งเล่ม')
    if len(hanging) > 1 and len(hung) > 1:
        few, how = (hanging, 'ชิดซ้ายกว่าเลขข้อ') if len(hanging) <= len(hung) else (hung, 'เยื้องเข้าใต้ข้อความ')
        add('indent', 'Low', f'บรรทัดที่ 2 ของข้อย่อยจัดไม่เหมือนกัน: {len(hung)} จุดเยื้องเข้าใต้ข้อความ แต่ {len(hanging)} จุดชิดซ้ายกว่าเลขข้อ (จุดที่{how}อยู่หน้า {_pages([l["page"] for l in few])})',
            ' / '.join(f'หน้า {l["page"]}: {l["text"][:50]}' for l in few[:4]), 'ตั้ง Hanging Indent ของข้อย่อยให้เหมือนกันทั้งเล่ม', [l['page'] for l in few])
    checks['indent'] = before

    # ── Tables against the text margin ──
    before = len(findings)
    ends = sorted(l['x1'] for l in body if len(l['text']) > 30)
    all_tables = [t for p in body_pages for t in p['tables']]
    if ends and all_tables:
        margin = ends[int(len(ends) * 0.97)]
        left = Counter(round(h['x0']) for h in headings).most_common(1)[0][0] if headings else min(l['x0'] for l in body)
        over = [t for t in all_tables if t['x1'] > margin + 4 * MM]
        if over and len(ends) >= 20:  # a few short lines do not show where the margin is
            worst = max(over, key=lambda t: t['x1'])
            add('tables', 'Medium', f'ตารางล้นขอบขวาของเนื้อหา {len(over)} จาก {len(all_tables)} ส่วนของตาราง ใน {len({t["page"] for t in over})} หน้า '
                f'มากสุดที่หน้า {worst["page"]} ล้น {(worst["x1"] - margin) / MM:.0f} มม.', f'หน้า {_pages([t["page"] for t in over])}',
                'ตั้งความกว้างตารางเป็น 100% ของพื้นที่เนื้อหา (AutoFit to Window) หรือจัดหน้านั้นเป็นแนวนอน', [t['page'] for t in over])
        out = [t for t in all_tables if t['x0'] < left - 4 * MM]
        if out and len(headings) >= 3:
            add('tables', 'Low', f'ตารางยื่นออกนอกขอบซ้ายของเนื้อหาในหน้า {_pages([t["page"] for t in out])}',
                f'ยื่นมากสุด {(left - min(t["x0"] for t in out)) / MM:.0f} มม.', 'จัดขอบซ้ายของตารางให้ตรงกับเนื้อหา', [t['page'] for t in out])
        checks['tables'] = before

    # ── Page numbers ──
    before = len(findings)
    missing = []
    for page in body_pages:
        edge = [l['text'] for l in page['lines'] if l['y'] < page['height'] * 0.1 or l['y'] > page['height'] * 0.9]
        if not any(re.search(r'(?<!\d)\d{1,4}(?!\d)', t) for t in edge):
            missing.append(page['number'])
    if missing:
        add('page_numbers', 'Low', f'ไม่พบเลขหน้าที่หัวหรือท้ายกระดาษในหน้า {_pages(missing)}', f'{len(missing)} หน้า', 'ใส่เลขหน้าให้ครบทุกหน้า', missing)
    checks['page_numbers'] = before

    # ── Table of contents ──
    chapter_head = [h for h in headings if h['bold'] > 0.5 or len(h['no']) == 2]
    if entries:
        before = len(findings)
        if broken:
            add('toc', 'Medium', f'สารบัญมีรายการเสีย "Error! Bookmark not defined." {len(broken)} รายการ (หน้า {_pages([n for n, _ in broken])})',
                ' / '.join(t for _, t in broken[:20]), 'ลบรายการที่ไม่มีในเล่มแล้ว จากนั้นกด Update Field ทั้งสารบัญหัวข้อและสารบัญตาราง', [n for n, _ in broken])
        real = {_squash(h['text']): h for h in chapter_head}
        listed, wrong_page, not_found = set(), [], []
        cap_titles = defaultdict(list)
        for c in captions:
            cap_titles[_squash(c['title'])].append(c)
        renumbered = []
        for e in entries:
            cap = _CAPTION_RE.match(e['title'])
            if cap:
                same = cap_titles.get(_squash(cap.group(3)), [])
                on_page = [c for c in same if c['page'] == e['target']]
                if on_page and int(cap.group(2)) not in [c['no'] for c in on_page]:
                    renumbered.append((e, on_page[0]))
                elif same and e['target'] and not on_page:
                    wrong_page.append((e, same[0]['page']))
                continue
            head = _HEADING_RE.match(e['title'])
            if not head:
                continue
            key = _squash(e['title'])
            hit = (real.get(key) or next((h for k, h in real.items() if len(k) > 12 and (key.startswith(k) or k.startswith(key))), None)
                   or next((h for h in chapter_head if _same_heading(e['title'], h['text'])), None))
            if hit:
                listed.add((hit['page'], hit['y']))
                if e['target'] and e['target'] != hit['page']:
                    wrong_page.append((e, hit['page']))
            else:
                not_found.append(e)
        if wrong_page:
            add('toc', 'Medium', f'เลขหน้าในสารบัญไม่ตรงกับหน้าจริง {len(wrong_page)} รายการ',
                ' / '.join(f'{e["title"][:50]} (สารบัญ {e["target"]} จริง {n})' for e, n in wrong_page[:6]), 'Update Field สารบัญทั้งหมด', [e['page'] for e, _ in wrong_page])
        if not_found:
            add('toc', 'Medium', f'สารบัญมีหัวข้อที่ไม่พบในเนื้อหา {len(not_found)} หัวข้อ', ' / '.join(e['title'][:70] for e in not_found[:8]),
                'ลบหัวข้อออกจากสารบัญ หรือเพิ่มเนื้อหาที่ขาดกลับเข้าเล่ม', [e['page'] for e in not_found])
        if renumbered:
            e, c = renumbered[0]
            add('toc', 'Medium', f'เลขตารางในสารบัญไม่ตรงกับเลขตารางในเนื้อหา {len(renumbered)} รายการ เช่น สารบัญเขียนว่า {e["title"][:45]} แต่หน้า {c["page"]} เป็น {c["kind"]} {c["no"]}',
                ' / '.join(f'{e["title"][:40]} → {c["kind"]} {c["no"]}' for e, c in renumbered[:6]), 'Update Field สารบัญตารางใหม่ทั้งหมด', [e['page'] for e, _ in renumbered])
        depth = max((len(_HEADING_RE.match(e['title']).group(1).split('.')) for e in entries if _HEADING_RE.match(e['title'])), default=0)
        first_chapters = {_HEADING_RE.match(e['title']).group(1) for e in entries if _HEADING_RE.match(e['title'])}
        unlisted = [h for h in headings if len(h['no']) == 1 and depth and '.'.join(map(str, h['no'])) not in first_chapters]
        if unlisted:
            add('toc', 'Medium', f'บทในเนื้อหาที่ไม่มีในสารบัญ {len(unlisted)} บท', ' / '.join(h['text'][:70] for h in unlisted[:8]),
                'Update Field สารบัญ และตรวจว่าหัวข้อใช้ Style Heading', [h['page'] for h in unlisted])
        checks['toc'] = before
    elif empty_toc:
        add('toc', 'Medium', 'หน้าสารบัญว่าง มีแต่ชื่อหัวข้อ ไม่มีรายการหัวข้อและเลขหน้า', 'สารบัญ',
            'เปิดไฟล์ใน Word คลิกขวาที่สารบัญแล้วเลือก Update Field > Update entire table จากนั้น Export เป็น PDF ใหม่', empty_toc)
        checks['toc'] = len(findings) - 1

    # ── Numbering ──
    before = len(findings)
    siblings = defaultdict(list)
    for h in headings:
        siblings[h['no'][:-1]].append(h)
    gaps, repeats = [], []
    for parent, group in sorted(siblings.items()):
        seen = Counter(h['no'][-1] for h in group)
        lost = [n for n in range(1, max(seen)) if n not in seen]
        if len(lost) <= len(seen):  # more missing than found: these numbers are not a series of headings
            gaps += [('.'.join(map(str, (*parent, n))), group[0]['page']) for n in lost]
        repeats += [('.'.join(map(str, (*parent, n))), [h['page'] for h in group if h['no'][-1] == n]) for n, k in seen.items() if k > 1]
    if gaps:
        add('numbering', 'Medium', f'เลขหัวข้อข้ามลำดับ ไม่พบหัวข้อ {", ".join(n for n, _ in gaps[:12])}', f'หายไป {len(gaps)} เลข',
            'เพิ่มหัวข้อที่ขาด หรือเรียงเลขหัวข้อใหม่และแก้จุดที่อ้างอิงเลขเดิม', [p for _, p in gaps if p])
    if repeats:
        add('numbering', 'Medium', f'เลขหัวข้อซ้ำ {len(repeats)} เลข: ' + ', '.join(f'{n} (หน้า {_pages(p)})' for n, p in repeats[:8]),
            ', '.join(n for n, _ in repeats[:8]), 'เรียงเลขหัวข้อใหม่ไม่ให้ซ้ำ', [x for _, p in repeats for x in p])
    for level in (1, 2, 3):
        group = [h for h in headings if len(h['no']) == level]
        dotted = [h for h in group if h['dot']]
        few, many = sorted((dotted, [h for h in group if not h['dot']]), key=len)
        if few and len(group) >= 4:
            add('numbering', 'Low', f'รูปแบบเลขหัวข้อระดับ {level} ไม่เหมือนกัน: มีจุดท้ายเลข {len(dotted)} หัวข้อ ไม่มีจุด {len(group) - len(dotted)} หัวข้อ',
                f'{few[0]["text"][:45]} (หน้า {few[0]["page"]}) / {many[0]["text"][:45]} (หน้า {many[0]["page"]})', 'เลือกรูปแบบเดียวให้หัวข้อระดับเดียวกัน', [h['page'] for h in few])
    for kind in sorted({c['kind'] for c in captions}):
        group = [c for c in captions if c['kind'] == kind]
        seen = Counter(c['no'] for c in group)
        lost, twice = [n for n in range(1, max(seen)) if n not in seen], [n for n, k in seen.items() if k > 1]
        if lost and len(group) >= 3:
            add('numbering', 'Medium', f'เลข{kind}ข้ามลำดับ ไม่พบ{kind} {", ".join(map(str, lost[:12]))}', f'หายไป {len(lost)} เลข', f'Update Field เลข{kind}ใหม่', [])
        if twice:
            add('numbering', 'Medium', f'เลข{kind}ซ้ำ: {", ".join(map(str, sorted(twice)[:12]))}', f'ซ้ำ {len(twice)} เลข', f'Update Field เลข{kind}ใหม่', [c['page'] for c in group if c['no'] in twice])
        names = defaultdict(list)
        for c in group:
            if c['title']:
                names[_squash(c['title'])].append(c)
        same = [v for v in names.values() if len(v) > 1]
        if same:
            add('numbering', 'Low', f'ชื่อ{kind}ซ้ำกันจนแยกไม่ออก {len(same)} ชื่อ รวม {sum(map(len, same))} {kind}',
                ' / '.join(f'"{v[0]["title"][:55]}" ใช้กับ{kind} {", ".join(str(c["no"]) for c in v)}' for v in same[:6]),
                f'ตั้งชื่อ{kind}ให้บอกหน้าจอหรือเรื่องของแต่ละ{kind}', [c['page'] for v in same for c in v])
    checks['numbering'] = before

    # ── Requirement codes: defined where they stand alone in the first column under a "code" header ──
    defined, header = defaultdict(list), ''
    mentions = defaultdict(set)
    for page in body_pages:
        for table in page['tables']:
            cells = table['first_column']
            if cells and not _CODE_RE.search(cells[0]):
                header = cells[0]
            if not re.match(r'(?:รหัส|req|requirement|id\b|เลขที่)', header, re.I):
                continue
            for cell in cells:
                hit = _CODE_RE.fullmatch(cell.replace(' ', ''))
                if hit and not hit.group().endswith('-00') and (not defined[hit.group()] or defined[hit.group()][-1] != page['number']):
                    defined[hit.group()].append(page['number'])
        joined = _text_with_whole_codes(page)
        for hit in _CODE_RE.finditer(joined):
            if not hit.group().endswith('-00'):
                mentions[hit.group()].add(page['number'])
    defined = {k: v for k, v in defined.items() if v}
    if len(defined) >= 5:
        before = len(findings)
        twice = {k: v for k, v in defined.items() if len(v) > 1}
        if twice:
            add('codes', 'Medium', f'รหัสซ้ำ ใช้รหัสเดียวกันกำหนดคนละเรื่อง {len(twice)} รหัส',
                ', '.join(f'{k} (หน้า {_pages(v)})' for k, v in list(twice.items())[:10]), 'ตั้งรหัสใหม่ให้ไม่ซ้ำ และแก้จุดที่อ้างถึง', [n for v in twice.values() for n in v])
        groups = defaultdict(set)
        for k in defined:
            groups[k.rsplit('-', 1)[0]].add(int(re.sub(r'\D', '', k.rsplit('-', 1)[1])))
        lost = [f'{g}-{n:02d}' for g, nums in sorted(groups.items()) for n in range(1, max(nums)) if n not in nums]
        if lost:
            add('codes', 'Low', f'รหัสข้ามลำดับ ไม่พบการกำหนด {", ".join(lost[:12])}', f'หายไป {len(lost)} รหัส', 'ยืนยันว่ายกเลิกรหัสนั้นแล้ว หรือเพิ่มรายละเอียดที่ขาด', [])
        # Only codes of requirement families: the document defines other codes of the same first part (FR-, VAL-)
        roots = {g.split('-')[0] for g in groups}
        unknown = sorted(k for k in mentions if k not in defined and k.split('-')[0] in roots)
        if unknown:
            add('codes', 'High', f'อ้างถึงรหัสที่ไม่มีการกำหนดรายละเอียดในเล่ม {len(unknown)} รหัส', ', '.join(f'{k} (หน้า {_pages(mentions[k], 4)})' for k in unknown[:20]),
                'เพิ่มรายละเอียดของรหัสเหล่านี้ หรือแก้/ลบการอ้างอิง', [n for k in unknown for n in mentions[k]])
        checks['codes'] = before
        _check_traceability(body_pages, headings, defined, add, checks, len(findings))

    # ── Draft leftovers ──
    before = len(findings)
    drafts = [(p['number'], l['text']) for p in pages for l in p['lines'] if any(r.search(l['text']) for r in _DRAFT_RES)]
    if drafts:
        add('draft', 'Medium', f'มีข้อความร่างค้างในเอกสาร {len(drafts)} จุด', ' / '.join(f'หน้า {n}: {t[:80]}' for n, t in drafts[:6]),
            'ลบข้อความร่างก่อนส่งตรวจหรือส่งอนุมัติ', [n for n, _ in drafts])
    checks['draft'] = before

    result = {}
    for key in checks:
        own = [f for f in findings if f['layout_check'] == key]
        result[key] = {
            'ok': not own,
            'evidence': ' | '.join(f['issue'] for f in own) or f'วัดจากไฟล์ PDF แล้วไม่พบปัญหาเรื่อง{CHECKS[key][0]}',
            'pages': sorted({n for f in own for n in f['layout_pages']}),
        }
    if empty_toc and 'toc' in result:
        result['toc']['empty'] = True
    return {'checks': result, 'findings': findings}


def check_pdf_layout(pdf_bytes):
    """check_pages() of a PDF, or None when it could not be measured (scanned or unreadable)."""
    try:
        result = check_pages(read_pdf_layout(pdf_bytes))
        return result if result['checks'] else None
    except Exception as e:
        logger.warning(f'Layout check failed: {e}', exc_info=True)
        return None


def criterion_verdict(question, layout):
    """What the measurements say about one exit criterion:
    None (not about layout, the AI decides) or {'status', 'remarks', 'evidence_text', 'page_numbers', 'location'}."""
    text = question or ''
    if re.search(r'markdown', text, re.I):
        return None
    asked = [k for k, (_, words) in CHECKS.items() if re.search(words, text, re.I | re.S)]
    measured = (layout or {}).get('checks') or {}
    # "There must be a table of contents": a title without entries is not one
    if (measured.get('toc') or {}).get('empty') and 'toc' not in asked and re.search(
            r'(?:มี|have|has|include|contain).*(?:สารบัญ(?!\s*(?:ตาราง|ภาพ|รูป))|table\s+of\s+contents)', text, re.I | re.S):
        asked.append('toc')
    if not asked:
        return None
    bad = [k for k in asked if k in measured and not measured[k]['ok']]
    if bad:
        pages = sorted({n for k in bad for n in measured[k]['pages']})
        return {'status': 'FAIL', 'remarks': 'วัดจากไฟล์ PDF โดยตรง พบปัญหาเรื่อง' + ', '.join(CHECKS[k][0] for k in bad),
                'evidence_text': '\n'.join(measured[k]['evidence'] for k in bad), 'page_numbers': pages,
                'location': f'หน้า {_pages(pages)}' if pages else 'ภาพรวมทั้งเอกสาร'}
    unseen = [k for k in asked if k in LAYOUT_ONLY and k not in measured]
    if unseen:
        return {'status': 'UNKNOWN', 'remarks': f'ตรวจเรื่อง{", ".join(CHECKS[k][0] for k in unseen)}ไม่ได้ เพราะต้องวัดจากไฟล์ PDF ที่มีข้อความจริง ให้อัปโหลดเป็น PDF ที่ Export จาก Word',
                'evidence_text': '', 'page_numbers': [], 'location': 'ภาพรวมทั้งเอกสาร'}
    if all(k in LAYOUT_ONLY or (k == 'trace' and k in measured) for k in asked):
        return {'status': 'PASS', 'remarks': 'วัดจากไฟล์ PDF โดยตรง ไม่พบปัญหา', 'evidence_text': '\n'.join(measured[k]['evidence'] for k in asked),
                'page_numbers': [], 'location': 'ภาพรวมทั้งเอกสาร'}
    return None


def layout_report(layout):
    """The measured findings as a section of the audit report."""
    rows = [f"- **[{f['document_page']}]** [{f['severity']}] {f['issue']} — แก้ไข: {f['recommendation']}" for f in layout['findings']]
    passed = [CHECKS[k][0] for k, v in layout['checks'].items() if v['ok']]
    return ('## ผลตรวจรูปแบบเอกสาร (วัดจากไฟล์ PDF โดยตรง ไม่ใช้ AI)\n\n' + ('\n'.join(rows) or '- ไม่พบปัญหา')
            + (f"\n\nตรวจแล้วไม่พบปัญหา: {', '.join(passed)}" if passed and rows else ''))
