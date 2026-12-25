"""Layout measured in a PDF, how exit criteria use it, and Thai text of Word PDFs."""
import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'backend'))
os.environ.setdefault('SPECTRA_SKIP_STARTUP_DDL', 'true')

import document_layout as dl  # noqa: E402
import ocr_engine  # noqa: E402
from core.qa_helpers import classify_document_page_role  # noqa: E402
from routes import exit_criteria as ec  # noqa: E402


def line(y, text, x0=100, bold=False, size=16.0, font='THSarabunNew', x1=None):
    step = 6
    chars = [(x0 + i * step, x0 + i * step + step, c, font, bold, size, False) for i, c in enumerate(text)]
    return {'y': y, 'chars': chars, 'x0': x0, 'x1': x1 or x0 + len(text) * step, 'text': text,
            'bold': 1.0 if bold else 0.0, 'font': font, 'size': size, 'table': None}


def table(y, first_column, x1=500, header_bold=1.0):
    return {'top': y, 'bottom': y + 60, 'x0': 100, 'x1': x1, 'cols': [100, 200, x1], 'row_edges': [y, y + 20, y + 40],
            'first_column': first_column, 'header_bold': header_bold, 'rects': []}


def page(number, lines, tables=()):
    for l in lines:
        l['page'] = number
    for t in tables:
        t['page'] = number
    return {'number': number, 'width': 595, 'height': 842, 'tables': list(tables),
            'lines': [line(50, str(number), 510), *lines]}


def chapter(number, no, body_x=130, bold=True, **kw):
    prose = 'ย่อหน้าเนื้อหาที่ยาวพอสำหรับการวัดระยะและขนาดของข้อความ'
    return page(number, [line(120, f'{no}. บททดสอบ', bold=True, size=18.0), line(150, f'{no}.1 หัวข้อย่อย', bold=bold),
                         line(172, prose, body_x, **kw), line(194, prose), line(216, prose), line(238, prose)])


def clean(n=6):
    return [chapter(i, i) for i in range(1, n + 1)]


def keys(result):
    return {f['layout_check'] for f in result['findings']}


class Measurements(unittest.TestCase):
    def test_tidy_document_has_no_findings(self):
        result = dl.check_pages(clean())
        self.assertEqual(result['findings'], [])
        self.assertTrue(all(c['ok'] for c in result['checks'].values()))

    def test_plain_heading_among_bold_ones(self):
        pages = clean()
        pages[3] = chapter(4, 4, bold=False)
        found = [f for f in dl.check_pages(pages)['findings'] if f['layout_check'] == 'bold']
        self.assertEqual([f['layout_pages'] for f in found], [[4]])

    def test_other_font_and_size(self):
        pages = clean()
        pages[1] = chapter(2, 2, font='THSarabunPSK')
        pages[4] = chapter(5, 5, size=14.0)
        found = [f['layout_pages'] for f in dl.check_pages(pages)['findings'] if f['layout_check'] == 'fonts']
        self.assertEqual(found, [[2], [5]])

    def test_paragraph_indent(self):
        pages = clean()
        pages[2] = chapter(3, 3, body_x=112)
        found = [f for f in dl.check_pages(pages)['findings'] if f['layout_check'] == 'indent']
        self.assertEqual([f['layout_pages'] for f in found], [[3]])

    def test_skipped_chapter_and_table_number(self):
        pages = clean()
        del pages[3]
        for p, no in zip(pages[:3], (1, 2, 4)):
            extra = line(300, f'ตาราง {no} ชื่อ{no}')
            extra['page'] = p['number']
            p['lines'].append(extra)
        text = ' '.join(f['issue'] for f in dl.check_pages(pages)['findings'])
        self.assertIn('ไม่พบหัวข้อ 4', text)
        self.assertIn('ไม่พบตาราง 3', text)

    def test_contents_errors(self):
        toc = page(1, [line(100, 'สารบัญ จะ update ทีหลัง'), *[line(120 + 20 * i, f'{i}. บททดสอบ........{i + 1}') for i in range(1, 5)],
                       line(260, '5. บทที่ลบไปแล้ว....Error! Bookmark not defined.')])
        pages = [toc, *[chapter(i + 1, i) for i in range(1, 5)]]
        pages[4]['number'] = 9  # chapter 4 is really on page 9
        for l in pages[4]['lines']:
            l['page'] = 9
        text = ' '.join(f['issue'] + f['found_incorrect'] for f in dl.check_pages(pages)['findings'])
        for part in ('Error! Bookmark', 'บทที่ลบไปแล้ว', 'สารบัญ 5 จริง 9', 'ข้อความร่าง'):
            self.assertIn(part, text)

    def test_blank_to_sign_is_not_a_contents_line(self):
        history = page(1, [line(100, 'ประวัติการแก้ไขเอกสาร'), line(200, '86 การ์ด; ปิด OI-A02 และเพิ่ม OI-A25 ถึง OI-A33'),
                           line(220, 'ผู้มีส่วนเกี่ยวข้องกับเอกสาร'), line(380, 'Key User (ลูกค้า) _____________________ ทบทวนและอนุมัติ')])
        result = dl.check_pages([history, *[chapter(i + 1, i) for i in range(1, 5)]])
        self.assertNotIn('toc', result['checks'])
        self.assertEqual(keys(result), set())

    def test_contents_page_without_entries(self):
        note = line(140, 'หมายเหตุ: คลิกขวาที่สารบัญแล้วเลือก Update Field เพื่อแสดงเลขหน้า')
        for below in ([note], []):
            result = dl.check_pages([page(1, [line(66, 'สารบัญ'), *below]), *[chapter(i + 1, i) for i in range(1, 5)]])
            self.assertEqual([(f['layout_check'], f['page_number']) for f in result['findings']], [('toc', 1)])
            for question in ('จะต้องมีสารบัญหรือ Table of contents', 'สารบัญต้องตรงกับเนื้อหา'):
                verdict = dl.criterion_verdict(question, result)
                self.assertEqual((verdict['status'], verdict['page_numbers']), ('FAIL', [1]))
            self.assertIsNone(dl.criterion_verdict('เอกสารต้องมีสารบัญตาราง', result))
        # Entries without dots are entries; a title at the foot of a page may have them overleaf
        for lines in ([line(66, 'สารบัญ'), line(120, '1. บททดสอบ 2')], [line(100, 'คำนำของเอกสาร'), line(700, 'สารบัญ')]):
            self.assertNotIn('toc', dl.check_pages([page(1, lines), *[chapter(i + 1, i) for i in range(1, 5)]])['checks'])

    def test_marks_that_come_before_the_line(self):
        # "ั 1.3 นยาม คำศพท์": the mark was drawn on the last word but comes first in the PDF
        body = [(100 + i * 6, 105 + i * 6, c, 'F', True, 12, False) for i, c in enumerate('1.3 คำศพท')]
        spot = body[[c[2] for c in body].index('ศ')]
        mark = (spot[1] + 1, spot[1], '\u0e31', 'F', True, 12, False)
        chars = dl._marks_in_place([mark, (mark[0], mark[0], ' ', 'F', True, 12, False), *body])
        self.assertEqual(dl._line_text(chars), '1.3 คำศัพท')
        self.assertEqual(dl._marks_in_place(body), body)

    def test_chapter_at_the_top_of_a_page(self):
        def at_top(number):
            p = chapter(number, number)
            p['lines'][1]['y'] = 62  # as high as a page header
            return p
        self.assertEqual(keys(dl.check_pages([at_top(i) if i in (2, 4) else chapter(i, i) for i in range(1, 6)])), set())
        # A header on many pages is still a header
        pages = clean()
        for p in pages:
            p['lines'].append({**line(40, '9. ชื่อโครงการ', bold=True), 'page': p['number']})
        self.assertEqual(keys(dl.check_pages(pages)), set())

    def test_same_heading_with_marks_in_another_order(self):
        self.assertTrue(dl._same_heading('2.2 ผูใ้ชง้านและบทบาท', '2.2 ผู้ใช้งานและบทบาท'))
        self.assertFalse(dl._same_heading('2.2 ผู้ใช้งาน', '2.3 ผู้ใช้งาน'))
        self.assertFalse(dl._same_heading('2.2 ผู้ใช้งาน', '2.2 ข้อจำกัด'))

    def test_todo_is_a_card_status(self):
        for text, found in (('สถานะการ์ด Todo – ยังไม่พัฒนา', set()), ('TODO: เพิ่มภาพ', {'draft'})):
            self.assertEqual(keys(dl.check_pages([page(1, [line(300, text)]), *[chapter(i + 1, i) for i in range(1, 5)]])), found)

    def test_a_code_does_not_go_over_two_cells(self):
        def cells(first, second):
            grid = {'cols': [100, 200, 300, 400]}
            lines = [line(100, first[1], first[0]), line(112, second[1], second[0])]
            for l in lines:
                l['table'] = grid
            return dl._text_with_whole_codes({'lines': lines})
        self.assertIn('BR-43', cells((210, 'ใช้ BR-'), (210, '43) ระบุ')))
        self.assertNotIn('BR-43', cells((310, 'ใช้ BR-'), (210, '43) ระบุ')))

    def test_codes_repeated_and_never_defined(self):
        pages = clean()
        pages[0]['tables'] = [{**table(300, ['รหัส', 'FR-USR-01', 'FR-USR-02', 'VAL-AB-01']), 'page': 1}]
        pages[1]['tables'] = [{**table(300, ['รหัส', 'FR-PAY-01', 'FR-PAY-02', 'VAL-AB-01']), 'page': 2}]
        ref = line(400, 'ดู FR-USR-01 และ FR-CFG-01')
        ref['page'] = 3
        pages[2]['lines'].append(ref)
        found = {f['severity']: f['found_incorrect'] for f in dl.check_pages(pages)['findings'] if f['layout_check'] == 'codes'}
        self.assertIn('VAL-AB-01', found['Medium'])
        self.assertIn('FR-CFG-01', found['High'])
        self.assertNotIn('FR-USR-01', found['High'])

    def test_wide_table_and_plain_header(self):
        pages = [chapter(i, i) for i in range(1, 9)]
        for p in pages:
            for l in p['lines'][3:]:
                l['x1'] = 500
            cap = line(280, f"ตาราง {p['number']} ชื่อ{p['number']}")
            cap['page'] = p['number']
            p['lines'].append(cap)
            p['tables'] = [{**table(300, ['ก', 'ข']), 'page': p['number']}]
        pages[4]['tables'][0].update(x1=560, header_bold=0.0)
        found = {f['layout_check']: f['layout_pages'] for f in dl.check_pages(pages)['findings']}
        self.assertEqual(found, {'tables': [5], 'bold': [5]})

    def test_unreadable_pdf_is_not_measured(self):
        with self.assertLogs(dl.logger, 'WARNING'):
            self.assertIsNone(dl.check_pdf_layout(b'not a pdf'))


ITEMS = [
    {'item_code': '3.3', 'category': 'Format & Consistency', 'question_text': 'ตัวหนาและตัวบางใช้สม่ำเสมอ', 'severity': 'Minor', 'is_mandatory': False},
    {'item_code': '2.2', 'category': 'Content', 'question_text': 'เอกสารต้องมีสารบัญ', 'severity': 'Major', 'is_mandatory': True},
]


class Criteria(unittest.TestCase):
    def run_eval(self, layout):
        answers = [{'item_code': i['item_code'], 'status': 'PASS', 'remarks': 'AI', 'evidence_text': ''} for i in ITEMS]
        with mock.patch('db_ingestion.get_db_connection', side_effect=AssertionError('no database')), \
                mock.patch('requirement_check.has_reference', return_value=True):
            res = ec.evaluate_document_exit_criteria('เนื้อหา', 'SRS', None, [], ITEMS, True, ai_items=answers, layout=layout)
        return res, {i['item_code']: i for i in res['items']}

    def test_measurement_beats_the_ai(self):
        res, items = self.run_eval({'checks': {'bold': {'ok': False, 'evidence': 'หัวข้อ 6.9 ตัวบาง', 'pages': [55]}}})
        self.assertEqual((items['3.3']['status'], items['3.3']['location']), ('FAIL', 'หน้า 55'))
        self.assertIn('6.9', items['3.3']['evidence_text'])
        self.assertEqual(items['2.2']['status'], 'PASS')
        self.assertNotEqual(res['status'], 'PASSED')

    def test_clean_measurement_passes(self):
        res, items = self.run_eval({'checks': {'bold': {'ok': True, 'evidence': 'ไม่พบปัญหา', 'pages': []}}})
        self.assertEqual(items['3.3']['status'], 'PASS')
        self.assertEqual(res['status'], 'PASSED')

    def test_bold_is_never_guessed_from_text(self):
        res, items = self.run_eval(None)
        self.assertEqual(items['3.3']['status'], 'UNKNOWN')
        self.assertEqual(res['status'], 'INCOMPLETE')

    def test_criterion_matching(self):
        self.assertIsNone(dl.criterion_verdict('ใช้ Markdown (Bold text)', None))
        self.assertIsNone(dl.criterion_verdict('เอกสารต้องมีสารบัญ', {'checks': {'toc': {'ok': False, 'evidence': '', 'pages': []}}}))
        bad = {'checks': {'toc': {'ok': False, 'evidence': 'เสีย', 'pages': [5]}}}
        self.assertEqual(dl.criterion_verdict('สารบัญต้องตรงกับเนื้อหา', bad)['status'], 'FAIL')


class Threads(unittest.TestCase):
    def test_pdfium_is_used_by_one_thread_at_a_time(self):
        import io
        from concurrent.futures import ThreadPoolExecutor
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument.new()
        for _ in range(40):
            pdf.new_page(595, 842)
        out = io.BytesIO()
        pdf.save(out)
        pdf.close()
        data = out.getvalue()
        with ThreadPoolExecutor(8) as pool:
            slices = list(pool.map(lambda i: ocr_engine._slice_pdf_pages_bytes(data, [i % 40, (i * 7) % 40]), range(120)))
        self.assertTrue(all(slices))


class ThaiText(unittest.TestCase):
    def test_shifted_tone_marks_of_word_pdfs(self):
        fix = ocr_engine._normalize_thai_pdf_text
        self.assertEqual(fix('ข\uf70bอกําหนดความต\uf70bองการ'), 'ข้อกำหนดความต้องการ')
        self.assertEqual(fix('วัตถุประสงค\uf70e'), 'วัตถุประสงค์')
        self.assertEqual(fix('FR-USR\ufffe01'), 'FR-USR-01')

    def test_split_words_lose_to_whole_ones(self):
        score = ocr_engine._thai_split_score
        self.assertLess(score('ค่าธรรมเนียมจากผู้ซื้อ/ผู้ขาย'), score('ค่า ธรรมเนยี มจากผซู้ อื้ /ผขู้ าย'))

    def test_page_roles(self):
        names = 'Product Owner Business Analyst System Analyst Project Manager'
        self.assertEqual(classify_document_page_role(f'1.1 วัตถุประสงค์\n1.2 ขอบเขต\n{names}', 11, 193)['page_role'], 'content')
        self.assertEqual(classify_document_page_role(f'ชื่อเอกสาร SRS\nผู้จัดทำ ก\nผู้อนุมัติ ข\n{names}', 1, 193)['page_role'], 'cover')
        self.assertEqual(classify_document_page_role(f'การอนุมัติเอกสาร\nลายเซ็น\n{names}', 3, 193)['page_role'], 'approval')


if __name__ == '__main__':
    unittest.main()
