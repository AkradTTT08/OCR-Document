"""The scan says what the site does and which protections it should have, without calling an unseen protection a vulnerability."""
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_qa_security_crawl as base  # noqa: E402
from test_qa_security_crawl import eng, links  # noqa: E402
import security_control_review as rv  # noqa: E402

JS = {"Content-Type": "text/javascript"}


class Review(base.Crawl):
    def review(self, pages, **kw):
        self.result = self.scan(pages, **kw)
        r = self.result["scan_meta"]["system_review"]
        self.controls = {(f["id"], c["name"]): c["status"] for f in r["features"] for c in f["controls"]}
        return r

    def status(self, feature, word):
        return next(v for (f, n), v in self.controls.items() if f == feature and word in n)

    def test_shop_without_gateway_or_2fa(self):
        page = links("/checkout", "/login", "/admin") + "<script src=/app.js></script>"
        r = self.review({"/": page, "/checkout": "x", "/login": "<form method=post><input type=password><input name=csrf></form>", "/admin": (403, "x"),
                         "/app.js": (200, "const p=()=>import('./chunks/pay-1.js')", JS), "/chunks/pay-1.js": (200, "f.append('slip',x);t('PromptPay')", JS)})
        self.assertEqual({"payment", "sign_in", "admin"} - {f["id"] for f in r["features"]}, set())
        self.assertEqual((self.status("payment", "Gateway"), self.status("payment", "สลิป"), self.status("sign_in", "2FA"), self.status("sign_in", "บอต"),
                          self.status("admin", "หลังบ้าน")), (rv.NOT_SEEN, rv.MANUAL, rv.NOT_SEEN, rv.NOT_SEEN, rv.FOUND))
        self.assertIn("ยังไม่พบ ต้องยืนยัน", self.result["report"])
        self.assertFalse([f for f in self.result["findings"] if "Payment" in f["category"] or "2FA" in f["title"]])

    def test_protections_that_are_there(self):
        self.review({"/": links("/checkout", "/login", "/privacy") + "<script src=/app.js></script>", "/checkout": "x", "/login": "x", "/privacy": "x",
                     "/app.js": (200, "import('./a.js');u='https://js.stripe.com/v3';post('/auth/verify-otp');s='https://challenges.cloudflare.com/turnstile/v0'", JS)})
        self.assertEqual((self.status("payment", "Gateway"), self.status("sign_in", "2FA"), self.status("sign_in", "บอต")), (rv.FOUND,) * 3)

    def test_open_admin_page_is_not_reported_as_protected(self):
        self.review({"/": links("/admin", "/admin/users"), "/admin": "x", "/admin/users": (403, "x")})
        self.assertEqual(self.status("admin", "หลังบ้าน"), rv.NOT_SEEN)

    def test_card_number_on_own_page_is_a_finding(self):
        card = "<form method=post><input name=cardnumber autocomplete=cc-number><input name=csrf></form>"
        self.review({"/": links("/pay"), "/pay": card})
        self.assertEqual([f["target"] for f in self.result["findings"] if f["category"] == "Payment Security"], [self.url + "/pay"])
        self.review({"/": links("/pay"), "/pay": card + "<script src='https://cdn.omise.co/omise.js'></script>"})
        self.assertFalse([f for f in self.result["findings"] if f["category"] == "Payment Security"])

    def test_plain_site_and_quick_scan_have_nothing_to_review(self):
        self.assertEqual(self.review({"/": links("/about"), "/about": "x"})["features"], [])
        r = self.scan({"/": links("/login")}, scan_profile="quick")
        self.assertIsNone(r["scan_meta"]["system_review"])

    def test_ordinary_code_is_not_a_trace(self):
        r = rv.SystemReview()
        r.read("https://a/x.js", "await Promise.all([]); striped:!0; 1x2fam3; `อย่าให้รหัสผ่าน OTP กับใคร`; inline-payload; bandwidth")
        r.read("https://a/assets/UIKitPage.js", "verifyOtp loadStripe grecaptcha")
        self.assertEqual((r.places, r.gateways), ({}, {}))

    def test_every_trace_passes_the_quick_word_check(self):
        for name, text in {"Stripe": "https://js.stripe.com/v3", "Opn Payments (Omise)": "OmiseCard.open()", "2C2P": "pgw.2c2p.com", "GB Prime Pay": "GBPrimePay",
                           "PayPal": "www.paypal.com/sdk/js", "KBank": "dev-kpaymentgateway.kasikornbank.com", "SCB": "api-sandbox.partners.scb/x", "Pay Solutions": "payso.asia",
                           "Beam Checkout": "beamcheckout.com", "Ksher": "api.ksher.com", "ChillPay": "chillpay.co", "Xendit": "js.xendit.co", "Adyen": "checkout.adyen.com",
                           "Braintree": "js.braintreegateway.com", "Google Pay": "pay.google.com/gp", "LINE Pay": "sandbox-web-pay.line.me", "TrueMoney": "api.truemoney.com"}.items():
            r = rv.SystemReview()
            r.read("https://a/x.js", f"u='https://{text}'")
            self.assertEqual(list(r.gateways), [name])
        for signal, texts in {"two_factor": ["Two-Factor", "enable2FA", "post('/auth/verify-otp')", "passkey", "<html><input autocomplete=one-time-code>"], "captcha": ["grecaptcha.execute"],
                              "slip": ["uploadSlip", "แนบสลิป"], "payment": ["PromptPay", "ชำระเงิน"], "consent": ["CookieConsent", "ยอมรับคุกกี้"], "reset": ["Forgot password"],
                              "verify_contact": ["verify-email"], "upload": ["multipart/form-data", "<input type=file>"]}.items():
            for text in texts:
                r = rv.SystemReview()
                r.read("https://a/x.js", text)
                self.assertIn(signal, r.places, text)
        r = rv.SystemReview()
        r.read("https://a/", '<a href="/cookies">นโยบายคุกกี้</a>')
        self.assertEqual(r.places, {})

    def test_text_about_a_protection_is_not_the_protection(self):
        self.review({"/": links("/login", "/checkout"), "/login": "x", "/checkout": "<html><p>รองรับ 2C2P</p><p>ระบบยืนยันตัวตน 2 ชั้น (2FA)</p></html>"})
        self.assertEqual((self.status("sign_in", "2FA"), self.status("payment", "Gateway")), (rv.NOT_SEEN, rv.NOT_SEEN))
        self.assertIn("เขียนถึง 2FA ไว้", self.result["report"])

    def test_exports(self):
        from openpyxl import load_workbook
        self.review({"/": links("/checkout"), "/checkout": "x"})
        wb = load_workbook(io.BytesIO(eng.generate_security_excel_bytes(self.result)))
        self.assertIn("Payment Gateway", str([c.value for row in wb["การป้องกันที่ควรมี"] for c in row]))
        self.assertIn("การป้องกันที่ระบบแบบนี้ควรมี", eng.generate_security_html_report(self.result))


# The crawl tests run in their own file
for name in [n for n in dir(base.Crawl) if n.startswith("test_")]:
    setattr(Review, name, None)

if __name__ == "__main__":
    unittest.main()
