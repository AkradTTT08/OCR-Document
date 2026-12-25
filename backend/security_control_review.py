"""What the scanned system does (sign-in, payments, uploads, ...), and which protections such a system should have.

A scan from outside can show that a protection exists, but not that it is missing: the server may do it unseen. So a
protection without a trace is reported as "not seen, ask the team", never as a vulnerability, and it does not change the score.
"""
import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlparse

FOUND, NOT_SEEN, MANUAL = "found", "not_seen", "manual"
STATUS_TH = {FOUND: "พบแล้ว", NOT_SEEN: "ยังไม่พบ ต้องยืนยัน", MANUAL: "ต้องทดสอบเอง"}
MAX_PLACES = 3
_CODE_IN_PAGE = re.compile(r"<script\b[^>]*>.*?</script>|<[^>]+>", re.I | re.S)

# Files that show every component of a design system say nothing about what the product does
_SHOWCASE = re.compile(r"ui-?kit|storybook|styleguide|playground", re.I)

_GATEWAYS = (
    ("Stripe", r"js\.stripe\.com|checkout\.stripe\.com|\bloadStripe\b"),
    ("Opn Payments (Omise)", r"cdn\.omise\.co|api\.omise\.co|vault\.omise\.co|\bOmiseCard\b|cdn\.opn\.ooo"),
    ("2C2P", r"\b2c2p\b"),
    ("GB Prime Pay", r"gbprimepay|globalprimepay"),
    ("PayPal", r"paypal\.com/sdk|paypalobjects\.com|www\.paypal\.com/"),
    ("KBank", r"kpaymentgateway|kasikornbank\.com/.{0,40}(?:payment|kinlinev)"),
    ("SCB", r"api[\w.\-]*\.scb/|partners\.scb"),
    ("Pay Solutions", r"paysolutions\.asia|payso\.asia"),
    ("Beam Checkout", r"beamcheckout"),
    ("Ksher", r"\bksher\b"),
    ("ChillPay", r"chillpay"),
    ("Xendit", r"xendit"),
    ("Adyen", r"\badyen\b"),
    ("Braintree", r"braintree(?:gateway|-web|-api)"),
    ("Google Pay", r"pay\.google\.com"),
    ("LINE Pay", r"\blinepay|pay\.line\.me"),
    ("TrueMoney", r"truemoney\.com|truemoney[-_]?(?:pay|charge|api|checkout)"),
)
# Plain words that a match must contain. Looking for them first is far quicker on large pages.
_GATEWAY_WORDS = {
    "Stripe": ("stripe.com", "loadstripe"), "Opn Payments (Omise)": ("omise.co", "omisecard", "opn.ooo"), "GB Prime Pay": ("primepay",),
    "PayPal": ("paypal",), "KBank": ("kpaymentgateway", "kasikornbank"), "SCB": (".scb",), "Pay Solutions": ("paysolutions", "payso.asia"),
    "Google Pay": ("pay.google.com",), "LINE Pay": ("linepay", "pay.line.me"),
}
_GATEWAY = [(name, _GATEWAY_WORDS.get(name, (name.split()[0].lower(),)), re.compile(p, re.I)) for name, p in _GATEWAYS]

_SIGNAL_WORDS = {
    "sign_in": ("password", "login", "sign"),
    "two_factor": ("factor", "2fa", "mfa", "otp", "webauthn", "passkey", "navigator.credentials", "one-time-code"),
    "two_factor_text": ("factor", "2fa", "mfa", "ยืนยันตัวตน"),
    "captcha": ("captcha", "turnstile", "geetest"),
    "reset": ("password", "ลืมรหัสผ่าน"),
    "verify_contact": ("verif", "ยืนยันอีเมล"),
    "payment": ("prompt", "slip", "พร้อมเพย์", "สลิป", "ชำระเงิน", "บัตรเครดิต"),
    "slip": ("slip", "สลิป", "หลักฐานการ"),
    "card_field": ("cc-", "card", "cvv", "cvc"),
    "upload": ("file", "multipart"),
    "consent": ("cookie", "onetrust", "คุกกี้"),
}

# What to look for in pages and scripts. A name like "otp" alone also stands in help texts, so it is not enough.
_SIGNALS = {k: re.compile(p, re.I) for k, p in {
    "sign_in": r"""<input[^>]+type=["']?password|["'`/]auth/(?:login|sign-?in)\b|["'`]/(?:api/)?(?:v\d/)?(?:login|sign-?in)["'`]""",
    # Code only: the word "2FA" in a help text does not mean that the system has it (two_factor_text)
    "two_factor": r"\btwo[-_]?factor|(?:enable|verify|setup|require|disable|use|confirm)[-_]?(?:2fa|mfa|totp)\b|[-_/](?:2fa|mfa|totp)\b|"
                  r"(?:verify|send|request|resend|confirm)[-_/]?otp\b|\botp[-_/](?:verify|send|request|confirm|login)|one-time-code|"
                  r"webauthn|\bpasskeys?\b|navigator\.credentials\.(?:get|create)",
    "two_factor_text": r"\b2fa\b|\bmfa\b|two[- ]factor|ยืนยันตัวตน(?:แบบ)?\s*(?:สอง|2)\s*(?:ขั้น|ชั้น)",
    "captcha": r"google\.com/recaptcha|recaptcha\.net|\bgrecaptcha\b|challenges\.cloudflare\.com/turnstile|hcaptcha\.com|geetest",
    "reset": r"(?:forgot|reset)[-_/ ]?password|ลืมรหัสผ่าน",
    "verify_contact": r"verify[-_/]?(?:email|phone|mobile)|(?:email|phone)[-_/]?verif|ยืนยันอีเมล",
    "payment": r"prompt-?pay|พร้อมเพย์|(?:upload|payment|transfer)[-_ ]?slip|(?:แนบ|อัปโหลด)สลิป|ชำระเงิน|บัตรเครดิต",
    "slip": r"(?:upload|payment|transfer)[-_ ]?slip|append\(.slip.|(?:แนบ|อัปโหลด)สลิป|หลักฐานการ(?:โอน|ชำระ)",
    "card_field": r"""<input[^>]+(?:autocomplete=["']?cc-(?:number|csc)|name=["']?(?:card[-_]?(?:number|no)|cvv|cvc)\b)""",
    "upload": r"""<input[^>]+type=["']?file|type:\s*["'`]file["'`]|multipart/form-data""",
    "consent": r"cookie[-_ ]?(?:consent|banner)|cookieyes|onetrust|cookiebot|ยอมรับคุกกี้|ตั้งค่าคุกกี้",
}.items()}

_PATHS = {k: re.compile(rf"(?:^|/)(?:{p})(?:$|[/_\-.])", re.I) for k, p in {
    "sign_in": r"log-?in|sign-?in|signon",
    "register": r"register|sign-?up|onboarding",
    "payment": r"checkout|payments?|cart|billing|invoices?|top-?up|credits|donations?",
    "money_out": r"wallet|withdraw(?:al)?s?|payouts?|bank[-_]?(?:card|account)s?|refunds?",
    "admin": r"admin|backoffice|back-office|manage|system[-_]?config|audit[-_]?logs?|all[-_]?users",
    "own_data": r"orders?|order[-_]?history|profile|account|address(?:es)?|invoices?|my[-_]\w+|claims?|receipts?",
    "content": r"chat|messages?|reviews?|comments?|posts?|board|sell[-_]?product",
    "privacy": r"privacy(?:[-_]policy)?|pdpa",
}.items()}


class SystemReview:
    """Collects traces while the scan reads pages and scripts. result() says what the system should have."""

    def __init__(self):
        self.places: Dict[str, List[str]] = {}
        self.gateways: Dict[str, str] = {}
        self.missed_scripts = 0

    def _note(self, signal: str, place: str) -> None:
        places = self.places.setdefault(signal, [])
        if place not in places and len(places) < MAX_PLACES:
            places.append(place)

    def read(self, place: str, text: str) -> None:
        """A page's HTML or a script."""
        if _SHOWCASE.search(urlparse(place).path):
            return
        lower = text.lower()
        # What a page only writes about is not what the site uses: look in its tags and its own scripts
        code = " ".join(_CODE_IN_PAGE.findall(text)) if "<html" in lower[:2000] or "<body" in lower else text
        for name, words, pattern in _GATEWAY:
            if name not in self.gateways and any(w in lower for w in words) and pattern.search(code):
                self.gateways[name] = place
        for signal, pattern in _SIGNALS.items():
            if len(self.places.get(signal, ())) < MAX_PLACES and any(w in lower for w in _SIGNAL_WORDS[signal]) and pattern.search(code if signal == "two_factor" else text):
                self._note(signal, place)

    def read_addresses(self, addresses: Iterable[str]) -> None:
        for url in addresses:
            path = urlparse(url).path
            for kind, pattern in _PATHS.items():
                if pattern.search(path) and not _SHOWCASE.search(path):
                    self._note("path_" + kind, url)

    @property
    def card_field_without_gateway(self) -> Optional[str]:
        """The page that asks for a card number itself, when no payment provider was seen."""
        return self.places["card_field"][0] if self.places.get("card_field") and not self.gateways else None

    def result(self, open_pages: Iterable[str], guarded_pages: Iterable[str]) -> Dict[str, Any]:
        """open_pages: pages that opened. guarded_pages: pages that asked for a sign-in."""
        p = self.places

        def seen(*signals: str) -> List[str]:
            return list(dict.fromkeys(x for s in signals for x in p.get(s, [])))[:MAX_PLACES]

        def control(name: str, why: str, how: str, signal: Any = None, found: str = "") -> Dict[str, Any]:
            """signal: None = nobody can see it from outside, else the places where it was seen."""
            status = MANUAL if signal is None else FOUND if signal else NOT_SEEN
            return {"name": name, "status": status, "why": why, "how": how, "evidence": found if status == FOUND and found else "",
                    "places": list(signal or [])}

        guarded = [u for u in guarded_pages if _PATHS["admin"].search(urlparse(u).path)]
        open_admin = [u for u in open_pages if _PATHS["admin"].search(urlparse(u).path)]
        mentioned = " หน้าเว็บเขียนถึง 2FA ไว้ แต่ไม่พบการทำงานจริงในโค้ดหน้าเว็บ" if p.get("two_factor_text") and not p.get("two_factor") else ""
        two_factor = lambda why: control("ยืนยันตัวตนสองขั้น (2FA)", why + mentioned, "เพิ่ม OTP, แอป Authenticator หรือ Passkey และบังคับใช้กับบัญชีผู้ดูแลระบบ", seen("two_factor"))
        features: List[Dict[str, Any]] = []

        def feature(fid: str, name: str, where: List[str], controls: List[Dict[str, Any]], tests: List[str]) -> None:
            if where:
                features.append({"id": fid, "name": name, "places": where, "controls": controls, "tests": tests})

        feature("payment", "รับชำระเงิน", seen("path_payment", "payment", "slip", "card_field") or list(self.gateways.values())[:MAX_PLACES], [
            control("Payment Gateway ที่ได้มาตรฐาน", "ผู้ให้บริการช่วยยืนยันยอดเงิน และทำให้เว็บไม่ต้องเก็บข้อมูลบัตรเอง",
                    "ใช้ผู้ให้บริการที่ผ่าน PCI DSS เช่น Opn Payments, 2C2P, Stripe, GB Prime Pay หรือ Payment API ของธนาคาร",
                    list(self.gateways.values())[:MAX_PLACES], "พบ " + ", ".join(self.gateways)),
            *([control("ตรวจสลิปกับธนาคารอัตโนมัติ", "เว็บให้ผู้ใช้แนบสลิปเอง ซึ่งปลอมหรือใช้ซ้ำได้",
                       "ตรวจ QR บนสลิปกับธนาคารหรือผู้ให้บริการตรวจสลิป และกันเลขรายการซ้ำ")] if p.get("slip") else []),
            control("คำนวณยอดเงินที่ Server", "ถ้าเชื่อราคาที่ส่งมาจากหน้าเว็บ ผู้ใช้แก้ราคาเองได้",
                    "ให้ Server คำนวณราคา ส่วนลด และค่าส่งใหม่ทุกครั้ง และตรวจลายเซ็นของผลชำระเงินที่ผู้ให้บริการส่งกลับมา"),
        ], [
            "แก้ราคา จำนวน หรือส่วนลดในคำขอก่อนส่ง แล้วดูว่า Server ยอมรับหรือไม่ (ลองค่าติดลบและ 0 ด้วย)",
            "ส่งคำขอชำระเงินเดิมซ้ำหลายครั้งพร้อมกัน แล้วดูว่าได้สินค้าหรือเครดิตเกินหรือไม่",
            *(["แนบสลิปเดิมกับคำสั่งซื้อใหม่ และแนบสลิปที่ยอดไม่ตรง แล้วดูว่าระบบอนุมัติหรือไม่"] if p.get("slip") else []),
            "เปิดหน้าชำระเงินสำเร็จโดยตรงโดยไม่จ่ายเงิน แล้วดูว่าสถานะเปลี่ยนหรือไม่",
        ])
        feature("money_out", "กระเป๋าเงิน / ถอนเงิน / บัญชีธนาคาร", seen("path_money_out"), [
            two_factor("ถ้าบัญชีถูกขโมย ผู้โจมตีจะถอนเงินออกได้ทันที"),
            control("ยืนยันซ้ำก่อนถอนหรือเปลี่ยนบัญชีรับเงิน", "กันคนที่ใช้เครื่องหรือ Session ของผู้อื่นย้ายเงินออก",
                    "ถามรหัสผ่านหรือ OTP อีกครั้ง แจ้งเตือนเจ้าของบัญชี และหน่วงเวลาหลังเปลี่ยนบัญชีธนาคาร"),
        ], [
            "ถอนเงินเกินยอด หรือส่งคำขอถอนพร้อมกันหลายครั้ง แล้วดูว่ายอดติดลบหรือไม่",
            "เปลี่ยนรหัสกระเป๋าเงินหรือบัญชีธนาคารในคำขอเป็นของผู้ใช้อื่น แล้วดูว่าถูกปฏิเสธหรือไม่",
        ])
        feature("sign_in", "เข้าสู่ระบบ / สมัครสมาชิก", seen("sign_in", "path_sign_in", "path_register"), [
            two_factor("รหัสผ่านอย่างเดียวถูกเดาหรือหลุดจากเว็บอื่นได้"),
            control("กันบอตและการเดารหัสผ่าน", "ผู้โจมตีลองรหัสผ่านที่หลุดมาจำนวนมากได้อัตโนมัติ",
                    "จำกัดจำนวนครั้งที่กรอกผิด และเพิ่ม CAPTCHA เช่น Turnstile หรือ reCAPTCHA", seen("captcha")),
            control("กู้คืนรหัสผ่าน", "ถ้าไม่มี ผู้ใช้มักใช้รหัสผ่านง่ายหรือขอให้เจ้าหน้าที่เปลี่ยนให้", "ส่งลิงก์ที่ใช้ได้ครั้งเดียวและหมดอายุเร็ว", seen("reset")),
            control("ยืนยันอีเมลหรือเบอร์โทร", "กันบัญชีปลอมและการสมัครด้วยข้อมูลของผู้อื่น", "ส่งลิงก์หรือรหัสยืนยันก่อนเปิดใช้บัญชี", seen("verify_contact")),
        ], [
            "กรอกรหัสผ่านผิด 10 ครั้งกับบัญชีทดสอบ แล้วดูว่าระบบหน่วงเวลาหรือล็อกหรือไม่",
            "เทียบข้อความเมื่อกรอกอีเมลที่มีและไม่มีในระบบ ต้องไม่บอกว่าอีเมลไหนมีบัญชี",
            "ออกจากระบบแล้วใช้ Token หรือ Cookie เดิมเรียก API ต้องถูกปฏิเสธ",
            "ใช้ลิงก์ตั้งรหัสผ่านใหม่ซ้ำครั้งที่สอง ต้องใช้ไม่ได้",
        ])
        feature("admin", "หลังบ้าน / ผู้ดูแลระบบ", seen("path_admin"), [
            control("หน้าหลังบ้านต้องเข้าสู่ระบบก่อน", "หน้าที่เปิดได้เลยอาจเปิดเผยข้อมูลหรือให้คนนอกสั่งงานระบบ",
                    "ตรวจสิทธิ์ที่ Server ทั้งหน้าและ API ไม่ใช่แค่ซ่อนเมนู", [] if open_admin else guarded[:MAX_PLACES],
                    f"หน้าหลังบ้าน {len(guarded)} หน้าไม่เปิดให้คนที่ไม่ได้เข้าสู่ระบบ"),
            two_factor("บัญชีผู้ดูแลเข้าถึงข้อมูลได้ทั้งระบบ"),
        ], [
            "ใช้บัญชีผู้ใช้ทั่วไปเรียก API ของผู้ดูแล ต้องได้ 403 (ใช้โหมด AI Agent > 2. Auth Matrix)",
            "เปลี่ยนค่า role หรือ is_admin ในคำขอแก้โปรไฟล์ แล้วดูว่าสิทธิ์เปลี่ยนหรือไม่",
        ])
        feature("own_data", "ข้อมูลส่วนตัวและรายการของผู้ใช้", seen("path_own_data", "path_register"), [
            control("นโยบายความเป็นส่วนตัว (PDPA)", "กฎหมายกำหนดให้แจ้งว่าเก็บและใช้ข้อมูลอะไร", "มีหน้านโยบายความเป็นส่วนตัวและช่องทางขอลบข้อมูล", seen("path_privacy")),
            control("แจ้งและขอความยินยอมเรื่องคุกกี้", "จำเป็นเมื่อใช้คุกกี้วิเคราะห์หรือโฆษณา", "แสดงแบนเนอร์ให้เลือก และไม่โหลดตัวติดตามก่อนผู้ใช้ยอมรับ", seen("consent")),
            control("เห็นได้เฉพาะข้อมูลของตัวเอง", "เปลี่ยนรหัสในที่อยู่เว็บหรือ API แล้วอาจเห็นข้อมูลคนอื่น (IDOR)", "ตรวจความเป็นเจ้าของที่ Server ทุกครั้งที่รับรหัสข้อมูล"),
        ], ["ใช้บัญชีทดสอบ 2 บัญชี เปิดรายการของบัญชี A ด้วยบัญชี B ต้องถูกปฏิเสธ (ใช้โหมด AI Agent > 2. Auth Matrix)"])
        feature("upload", "อัปโหลดไฟล์", seen("upload"), [
            control("ตรวจชนิดและขนาดไฟล์ที่ Server", "ไฟล์อันตรายอาจถูกรันบน Server หรือในเบราว์เซอร์ของผู้อื่น",
                    "ตรวจเนื้อไฟล์จริง จำกัดขนาด ตั้งชื่อไฟล์ใหม่ เก็บนอกโฟลเดอร์เว็บ และสแกนไวรัส"),
        ], ["อัปโหลดไฟล์ .html หรือ .svg ที่เปลี่ยนนามสกุลเป็น .jpg บนระบบทดสอบ แล้วดูว่าถูกปฏิเสธหรือไม่"])
        feature("content", "แชต รีวิว หรือเนื้อหาจากผู้ใช้", seen("path_content"), [
            control("แปลงข้อความผู้ใช้ก่อนแสดง", "สคริปต์ที่แทรกไว้อาจขโมยบัญชีของคนที่เปิดอ่าน (Stored XSS)", "ใช้การแปลงอักขระของ Framework และไม่แสดง HTML จากผู้ใช้โดยตรง"),
        ], ["พิมพ์ `<b>test</b>` ในแชตหรือรีวิวบนระบบทดสอบ ต้องเห็นเป็นตัวอักษร ไม่ใช่ตัวหนา"])

        # One protection can belong to several parts of the system: count it once
        status = {c["name"]: c["status"] for f in features for c in f["controls"]}
        counts = Counter(status.values())
        return {"features": features, "found": counts[FOUND], "not_seen": counts[NOT_SEEN], "manual": counts[MANUAL],
                "missed_scripts": self.missed_scripts}


REVIEW_NOTE = "การสแกนจากภายนอกมองไม่เห็นสิ่งที่ทำอยู่ฝั่ง Server \"ยังไม่พบ\" จึงแปลว่าต้องถามทีมพัฒนา ไม่ใช่ช่องโหว่ที่ยืนยันแล้ว และไม่มีผลต่อคะแนน"


def review_report(review: Dict[str, Any]) -> str:
    """The report section, in Markdown."""
    if not review.get("features"):
        return ""
    lines = ["", "", "## การป้องกันที่ระบบแบบนี้ควรมี", f"> {REVIEW_NOTE}"]
    for f in review["features"]:
        lines += ["", f"### {f['name']}", ""]
        for c in f["controls"]:
            lines.append(f"- **{STATUS_TH[c['status']]}** — {c['name']}: {c['evidence'] or c['why']}" + ("" if c["status"] == FOUND else f" | แนะนำ: {c['how']}"))
        lines += [f"- ทดสอบเอง: {t}" for t in f["tests"]]
    return "\n".join(lines)


def review_rows(review: Any) -> List[Tuple[str, str, str, str, str]]:
    """(part of the system, what to check, status, why or evidence, what to do) for tables."""
    rows = []
    for f in (review or {}).get("features") or []:
        rows += [(f["name"], c["name"], STATUS_TH.get(c["status"], ""), c.get("evidence") or c["why"], c["how"]) for c in f["controls"]]
        rows += [(f["name"], "ทดสอบเจาะระบบด้วยตนเอง", STATUS_TH[MANUAL], t, "ทำบนระบบทดสอบ (Staging / UAT) เท่านั้น") for t in f["tests"]]
    return rows
