"""An SRS is compared with the stored requirements one by one; without them it cannot pass. No AI, no database."""
import os
import re
import sys
import unittest
from datetime import date
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'backend'))
os.environ.setdefault('SPECTRA_SKIP_STARTUP_DDL', 'true')

import requirement_check as rc  # noqa: E402
from routes import exit_criteria as ec  # noqa: E402

DOC = ("--- [หน้า 1] ---\nSoftware Requirements Specification\n"
       "--- [หน้า 2] ---\nFR-AUC-01 ผู้ซื้อเสนอราคาเพิ่มได้ขั้นต่ำครั้งละ 100 บาท\nFR-AUC-02 ระบบแจ้งเตือนเมื่อถูกแซงราคา\n"
       "--- [หน้า 3] ---\nระบบขนส่งพัสดุจะพัฒนาในเฟสถัดไป\n")


def req(n, title, source='2569-07-09_POMR_1.pdf'):
    return {'id': f'R{n}', 'code': f'REQ-00{n}', 'title': title, 'description': title, 'conditions': '', 'steps': '',
            'expected': '', 'source': source, 'date': rc.source_date(source)}


def reference(*items, unread=(), older=()):
    names = sorted({i['source'] for i in items})
    return {'items': list(items), 'sources': [{'name': n, 'count': 1, 'date': ''} for n in names], 'unread': list(unread), 'older_srs': list(older)}


def check(ref, *rounds, sourced=True, split=None, unsupported=()):
    """rounds: {id: [result of each condition]} the first and the second time a requirement is asked."""
    asked = {}

    def ask(prompt, max_tokens=0):
        if '"code": "FR-XXX-01"' in prompt:
            return [{'code': c, 'ids': ['R1'] if sourced else []} for c in ('FR-AUC-01', 'FR-AUC-02')]
        if '"question"' in prompt:
            return [{'question': 'ขั้นต่ำ 100 บาทใช่หรือไม่', 'page': 2, 'quote': 'ขั้นต่ำครั้งละ 100 บาท'},
                    {'question': 'แต่งขึ้น', 'page': 2, 'quote': 'ข้อความที่ไม่มีอยู่ในเอกสารเลย'}]
        if '"kind": "SYSTEM"' in prompt:
            return [{'id': r['id'], 'kind': 'SYSTEM', 'conditions': ['เงื่อนไขหนึ่ง'], 'terms': ['ราคา'], **((split or {}).get(r['id']) or {})} for r in ref['items']]
        if '"supports": true' in prompt:
            return [{'n': int(n), 'supports': not any(u in text for u in unsupported)}
                    for n, text in re.findall(r'(?m)^(\d+)\. เงื่อนไข: (.*)', prompt)]
        out = []
        for rid in re.findall(r'(?m)^(R\d+) .*ที่มา', prompt.split('=== เงื่อนไขที่ต้องตรวจ ===')[1]):
            turn = asked[rid] = asked.get(rid, -1) + 1
            answer = rounds[min(turn, len(rounds) - 1)].get(rid)
            if answer:
                conditions = answer if isinstance(answer, list) else [answer]
                out.append({'id': rid, 'conditions': [{'n': n, **c} for n, c in enumerate(conditions, 1)],
                            **{k: v for c in conditions for k, v in c.items() if k in ('srs_codes', 'replaced_by', 'out_of_scope')}})
        return out

    with mock.patch.object(rc, '_ask_json', ask):
        return rc.check_requirements(DOC, 'p', reference=ref)


MATCH = {'result': 'YES', 'page': 2, 'quote': 'ระบบแจ้งเตือนเมื่อถูกแซงราคา', 'srs_codes': ['FR-AUC-02', 'FR-NOT-REAL-1']}
DIFF = {'result': 'CONTRADICT', 'page': 2, 'quote': 'ขั้นต่ำครั้งละ 100 บาท', 'difference': 'Requirement 50 บาท แต่ SRS 100 บาท'}
MISSING = {'result': 'NO'}
TWO = {'R1': {'conditions': ['เงื่อนไขหนึ่ง', 'เงื่อนไขสอง']}}
Q = 'เนื้อหาจะต้องครบถ้วนตาม Requirement ทุกข้อที่ระบุ'


class Compare(unittest.TestCase):
    def status(self, *rounds, **kw):
        return check(reference(req(1, 'แจ้งเตือน')), *[{'R1': r} for r in rounds], **kw)['items'][0]

    def test_match_needs_a_quote_that_is_in_the_document(self):
        row = self.status(MATCH)
        self.assertEqual((row['status'], row['page'], row['srs_codes']), ('MATCH', 2, ['FR-AUC-02']))
        self.assertEqual(self.status({**MATCH, 'quote': 'ข้อความที่ AI แต่งขึ้นเอง'})['status'], 'UNVERIFIED')

    def test_wrong_page_is_corrected_from_the_quote(self):
        self.assertEqual(self.status({**MATCH, 'page': 99})['page'], 2)

    def test_reported_problems_are_asked_twice(self):
        self.assertEqual(self.status(DIFF)['status'], 'DIFFERENT')
        self.assertEqual(self.status(MISSING)['status'], 'MISSING')
        self.assertEqual(self.status(MISSING, MATCH)['status'], 'MATCH')
        self.assertEqual(self.status(DIFF, MATCH)['status'], 'UNVERIFIED')
        self.assertEqual(self.status(MISSING, MISSING, MATCH)['status'], 'MATCH')
        self.assertEqual(self.status(MATCH, DIFF, unsupported=('เงื่อนไขหนึ่ง',))['status'], 'DIFFERENT')
        self.assertEqual(self.status(DIFF, MISSING, MISSING)['status'], 'UNVERIFIED')

    def test_contents_and_headings_prove_nothing(self):
        doc = DOC + '--- [หน้า 4] ---\n16. ข้อกำหนดหน้าจอศูนย์ช่วยเหลือ (Help Center Screen Specification)\n'
        with mock.patch.dict(globals(), DOC=doc):
            self.assertEqual(self.status({**MATCH, 'page': 4, 'quote': '16. ข้อกำหนดหน้าจอศูนย์ช่วยเหลือ (Help Center Screen Specification)'})['status'], 'UNVERIFIED')
        toc = '--- [หน้า 1] ---\nสารบัญ\n' + ''.join(f'{n}. หัวข้อที่ {n} ........ {n}\n' for n in range(1, 30)) + '--- [หน้า 2] ---\nเนื้อหา\n'
        self.assertEqual([n for n, _ in rc._pages_of(toc)[1]], [2])

    def test_every_condition_counts(self):
        self.assertEqual(self.status([MATCH, MISSING], split=TWO)['status'], 'PARTIAL')
        self.assertIn('เงื่อนไขสอง', self.status([MATCH, MISSING], split=TWO)['note'])
        self.assertEqual(self.status([MATCH, DIFF], split=TWO)['status'], 'DIFFERENT')
        self.assertEqual(self.status([MATCH], split=TWO)['status'], 'UNVERIFIED')  # the second was not answered

    def test_a_real_quote_about_something_else_is_not_proof(self):
        row = self.status(MATCH, unsupported=('เงื่อนไขหนึ่ง',))
        self.assertEqual(row['status'], 'UNVERIFIED')
        self.assertIn('ข้อความใกล้เคียงหน้า 2', row['note'])

    def test_what_must_not_be_there_is_left_to_a_person(self):
        self.assertEqual(self.status(MISSING, split={'R1': {'conditions': ['ลบ Table View ออก']}})['status'], 'UNVERIFIED')

    def test_not_for_an_srs(self):
        kinds = lambda reason: {'R1': {'kind': 'NOT_SRS', 'reason': reason}}
        self.assertEqual(self.status(MISSING, split=kinds('ทำ Mockup ใน Figma'))['status'], 'NOT_SRS')
        self.assertEqual(self.status(MISSING, split=kinds('เป็นการปรับปรุง UI'))['status'], 'MISSING')

    def test_an_incomplete_answer_is_asked_again(self):
        calls = []

        def ask(group):
            calls.append(list(group))
            return [{'id': x['id']} for x in group[:2]]
        pairs = rc._ask_each(ask, [[{'id': 'R1'}, {'id': 'R2'}, {'id': 'R3'}]], rc._has_id)
        self.assertEqual([[x['id'] for x in c] for c in calls], [['R1', 'R2', 'R3'], ['R3']])
        self.assertEqual([a['id'] for _, answers in pairs for a in answers], ['R1', 'R2', 'R3'])

    def test_out_of_scope_needs_its_text(self):
        self.assertEqual(self.status({**MISSING, 'out_of_scope': 'ระบบขนส่งพัสดุจะพัฒนาในเฟสถัดไป'})['status'], 'OUT_OF_SCOPE')
        self.assertEqual(self.status({**MISSING, 'out_of_scope': 'ข้อความที่ไม่มีในเอกสาร'})['status'], 'MISSING')

    def test_unanswered_is_not_a_match(self):
        self.assertEqual(self.status(None)['status'], 'UNVERIFIED')

    def test_replaced_only_by_a_later_source(self):
        new, old = req(2, 'ราคาใหม่', '2569-08-05_POMR_5.pdf'), req(1, 'ราคาเดิม')
        by = lambda i: {**DIFF, 'replaced_by': i}
        ok = check(reference(old, new), {'R1': by('R2'), 'R2': MATCH})['items']
        self.assertEqual(ok[0]['status'], 'SUPERSEDED')
        self.assertIn('2569-08-05', ok[0]['note'])
        self.assertEqual(check(reference(old, new), {'R1': MATCH, 'R2': by('R1')})['items'][1]['status'], 'DIFFERENT')

    def test_every_requirement_is_asked(self):
        items = [req(n, f'เรื่อง {n}') for n in range(1, 180)]
        res = check(reference(*items), {r['id']: MATCH for r in items})
        self.assertEqual((res['total'], res['counts']['MATCH']), (179, 179))

    def test_srs_codes_without_a_source(self):
        self.assertEqual([u['code'] for u in check(reference(req(1, 'x')), {'R1': MISSING}, sourced=False)['unsourced']], ['FR-AUC-01', 'FR-AUC-02'])

    def test_no_reference(self):
        res = check(reference())
        self.assertEqual(res['status'], rc.NO_REFERENCE)
        self.assertEqual([q['page'] for q in res['questions']], [2])
        self.assertIn('คำถามให้ PO', rc.requirement_report(res))

    def test_a_broken_check_is_not_a_pass(self):
        with mock.patch.object(rc, 'load_requirements', side_effect=RuntimeError('db')):
            res = rc.check_requirements(DOC, 'p')
        self.assertEqual(rc.requirement_verdict(Q, res)['status'], 'UNKNOWN')
        self.assertTrue(res['gaps'])

    def test_report_and_findings(self):
        items = [req(1, 'แจ้งเตือน'), req(2, 'ขั้นต่ำ 50 บาท'), req(3, 'ค้นหาด้วยรูปภาพ')]
        res = check(reference(*items, older=['Old SRS.pdf']), {'R1': MATCH, 'R2': DIFF, 'R3': MISSING})
        text = rc.requirement_report(res)
        for part in ('**ไม่ตรง 1**', '### ไม่พบใน SRS (1)', '### ตรง (1)', 'ขั้นต่ำครั้งละ 100 บาท', 'POMR_1.pdf', 'Old SRS.pdf'):
            self.assertIn(part, text)
        found = rc.requirement_findings(res)
        self.assertEqual([(f['requirement_check'], f['page_number']) for f in found], [('DIFFERENT', 2), ('MISSING', None)])
        self.assertEqual(rc.requirement_verdict(Q, rc.stored_part(res)), rc.requirement_verdict(Q, res))

    def test_verdicts(self):
        ref = reference(req(1, 'แจ้งเตือน'))
        for answer, verdict in ((MATCH, 'PASS'), (DIFF, 'FAIL'), (MISSING, 'FAIL'), (None, 'UNKNOWN')):
            self.assertEqual(rc.requirement_verdict(Q, check(ref, {'R1': answer}))['status'], verdict)

    def test_which_criteria_it_decides(self):
        self.assertTrue(rc.asks_for_requirements(Q))
        self.assertTrue(rc.asks_for_requirements('มีเนื้อหาครบถ้วนตาม Scope, Objective และ Requirement ที่ตกลงไว้'))
        for other in ('Traceability Matrix ต้องครอบคลุมทุก Functional Requirement', 'เอกสารจะต้องระบุ Req No. อย่างชัดเจน',
                      'Non-Functional Requirement ทุกข้อต้องมีค่าที่วัดได้'):
            self.assertFalse(rc.asks_for_requirements(other), other)


class Sources(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(rc.source_date('2569-07-9_POMR_1_V1.0.4.pdf'), date(2026, 7, 9))
        self.assertEqual(rc.source_date('69-02-13_69A_MOM.pdf'), date(2026, 2, 13))
        self.assertIsNone(rc.source_date('69D_PP_KOF.pdf'))

    def load(self, docs, rows, filename=None, chosen=None):
        cur = mock.Mock()
        cur.fetchall.side_effect = [docs, rows]
        with mock.patch('db_ingestion.get_db_connection', return_value=mock.Mock(cursor=lambda: cur)):
            return rc.load_requirements('p', filename, chosen)

    def test_what_counts_as_a_source(self):
        docs = [('a', '2569-08-05_B.pdf', 'Requirements', None), ('b', '2569-07-09_A.pdf', 'Requirements', None),
                ('c', 'My SRS.pdf', 'SRS', None), ('d', 'Tests.md', 'TestCase', None), ('e', 'New TOR.pdf', 'TOR/SOW', None), ('f', 'Old SRS.pdf', 'SRS', None)]
        rows = [(1, d, 'REQ-001', f'from {d}', '', '', [], [], 'Pending') for d in 'abcd'] + [(2, 'a', 'REQ-002', 'dropped', '', '', [], [], 'Cancelled')]
        ref = self.load(docs, rows, 'My SRS (2).pdf')
        self.assertEqual([r['title'] for r in ref['items']], ['from b', 'from a'])  # oldest first, not itself, no test cases
        self.assertEqual((ref['unread'], ref['older_srs']), (['New TOR.pdf'], ['Old SRS.pdf']))

    def test_srs_of_other_modules_are_left_out(self):
        names = ['SRS_e-Manifest_AirManifest_v1.0_Internal_Signed.pdf', 'SRS_e-Manifest_CarManifest_v2_Internal_Signed.pdf',
                 'SRS_e-Manifest_Sea-Manifest_Sprint69-39-45_v2.0.pdf', '69-02-13_MOM.pdf']
        docs = [(str(i), n, 'Requirements' if 'MOM' in n else 'SRS', None) for i, n in enumerate(names)]
        rows = [(1, str(i), 'REQ-001', n, '', '', [], [], '') for i, n in enumerate(names)]

        def used(filename, chosen=None, docs=docs, rows=rows):
            ref = self.load(docs, rows, filename, chosen)
            kept = {r['source'] for r in ref['items']}
            self.assertEqual(kept, {s['name'] for s in ref['sources']})
            self.assertEqual(kept, {s['name'] for s in ref['choices'] if s['used']})
            self.assertEqual(kept | set(ref['left_out']), {n for n in names if any(d[1] == n for d in docs)})
            return sorted(names.index(n) for n in kept)

        self.assertEqual(used('SRS_e-Manifest_AirManifest_v2.0.pdf'), [0, 3])  # notes are about every module
        self.assertEqual(used('SRS_e-Manifest_Sea-Manifest_Sprint69-39-49_v3.0.pdf'), [2, 3])
        # No earlier SRS of the module, or a name that says nothing: everything is compared
        for filename in ('SRS_e-Manifest_Warehouse_v1.pdf', '69D-REQ-SRS_69-12-15_V1.0.0.pdf', 'SRS_v2.pdf', None):
            self.assertEqual(used(filename), [0, 1, 2, 3], filename)
        self.assertEqual(used('SRS_e-Manifest_AirManifest_v2.0.pdf', docs=docs[1:], rows=rows[1:]), [1, 2, 3])
        # A person's choice wins; names that are not there choose nothing
        self.assertEqual(used('SRS_e-Manifest_AirManifest_v2.0.pdf', [names[1]]), [1])
        self.assertEqual(used('SRS_e-Manifest_AirManifest_v2.0.pdf', ['x.pdf']), [0, 3])

    def test_what_was_left_out_is_said(self):
        res = check({**reference(req(1, 'x')), 'left_out': ['Car.pdf']}, {'R1': MATCH})
        self.assertEqual((rc.requirement_verdict(Q, res)['status'], res['gaps']), ('PASS', []))
        self.assertIn('อีก 1 ฉบับ', rc.requirement_verdict(Q, rc.stored_part(res))['remarks'])
        self.assertIn('Car.pdf', rc.requirement_report(res))

    def test_context_has_all_with_source(self):
        items = [req(n, f'เรื่องที่ {n}', f'2569-07-{n % 9 + 1}_P.pdf') for n in range(1, 180)]
        text = rc.baseline_context(reference(*sorted(items, key=lambda r: r['source'])))
        self.assertEqual(len(re.findall(r'(?m)^- \[', text)), 179)
        self.assertEqual(text.count('[ที่มา:'), 9)
        self.assertLess(len(text), 46000)


class Gate(unittest.TestCase):
    ITEMS = [{'item_code': '1.2', 'category': 'Content', 'question_text': Q, 'severity': 'Critical', 'is_mandatory': True},
             {'item_code': '2.2', 'category': 'Content', 'question_text': 'มีสารบัญ', 'severity': 'Major', 'is_mandatory': True}]

    def gate(self, doc_type='SRS', refs=True, compared=None, **kw):
        answers = [{'item_code': c, 'status': 'PASS', 'remarks': 'ok', 'evidence_text': 'x'} for c in ('1.2', '2.2')]
        reply = mock.Mock(text=__import__('json').dumps(answers))
        with mock.patch('gemini_utils.generate_content_with_rotation', return_value=(reply, 'm')), \
                mock.patch('gemini_utils._safe_extract_response_text', side_effect=lambda r: r.text), \
                mock.patch.object(rc, 'has_reference', return_value=refs):
            return ec.evaluate_document_exit_criteria(DOC, doc_type, None, [], self.ITEMS, True, requirement_check=compared, **kw)

    def test_no_reference_is_never_a_full_pass(self):
        for kw in ({}, {'ai_items': [{'item_code': c, 'status': 'PASS'} for c in ('1.2', '2.2')]}):
            res = self.gate(refs=False, **kw)
            self.assertEqual((res['status'], res['items'][0]['status']), ('INCOMPLETE', 'UNKNOWN'), kw)
            self.assertTrue(any('ไม่มี Requirement' in g for g in res['coverage_gaps']))

    def test_the_comparison_beats_the_ai(self):
        self.assertEqual(self.gate(compared=check(reference(req(1, 'x')), {'R1': DIFF}))['items'][0]['status'], 'FAIL')
        self.assertEqual(self.gate(compared=check(reference(req(1, 'x')), {'R1': MATCH}))['status'], 'PASSED')

    def test_stored_result_judges_the_same_and_replaces_old_gaps(self):
        first = self.gate(compared=check(reference(req(1, 'x')), {'R1': DIFF}))
        again = self.gate(compared=first['requirement_check'], coverage_gaps=[rc.no_reference_gap()])
        self.assertEqual(again['items'][0]['status'], 'FAIL')
        self.assertEqual(again['coverage_gaps'], [])

    def test_other_documents_are_left_alone(self):
        self.assertEqual(self.gate('Project Plan', refs=False)['status'], 'PASSED')


if __name__ == '__main__':
    unittest.main()
