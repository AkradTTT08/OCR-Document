import os
import logging
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

_THAI_DAYS = ["วันจันทร์", "วันอังคาร", "วันพุธ", "วันพฤหัสบดี", "วันศุกร์", "วันเสาร์", "วันอาทิตย์"]
_THAI_MONTHS = [
    "", "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
    "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"
]


def _get_live_thai_datetime_context() -> Dict[str, str]:
    now = datetime.now()
    day_name = _THAI_DAYS[now.weekday()]
    month_name = _THAI_MONTHS[now.month]
    be_year = now.year + 543
    hour = now.hour
    minute = now.minute
    if 5 <= hour < 11:
        period = "ช่วงเช้า"
    elif 11 <= hour < 13:
        period = "ช่วงเที่ยง"
    elif 13 <= hour < 17:
        period = "ช่วงบ่าย"
    elif 17 <= hour < 20:
        period = "ช่วงเย็น"
    elif 20 <= hour < 24:
        period = "ช่วงค่ำ"
    else:
        period = "ช่วงดึก"
    time_str = f"{hour:02d}:{minute:02d} น."
    date_str = f"{day_name}ที่ {now.day} {month_name} พ.ศ. {be_year}"
    return {
        "time_str": time_str,
        "date_str": date_str,
        "period": period,
        "hour": str(hour),
        "minute": str(minute),
    }


class MasterAgent:
    @staticmethod
    def run_companion(messages: List[Dict[str, str]], persona: Optional[Dict[str, str]] = None) -> str:
        """
        Natural conversational runner for 3D Spectra Bot & the 8 Dr. Scientists.
        Supports everyday casual chat (real-time clock, eating, mood, jokes, general Q&A)
        as well as Spectra QA Lab expertise, formatted in smooth spoken Thai rhythm for TTS.
        """
        if not messages:
            return "สวัสดีครับ มีอะไรคุยกับผมได้เลยนะครับ"

        last_user_msg = ""
        for m in reversed(messages):
            if m.get('role') == 'user':
                last_user_msg = str(m.get('content', '')).strip()
                break

        if not last_user_msg:
            return "พิมพ์ข้อความคุยกับผมได้เลยนะครับ"

        persona = persona or {}
        is_bot = persona.get('is_bot', True)
        name = persona.get('name') or 'Spectra Bot'
        role = persona.get('role') or 'หุ่นยนต์ผู้ช่วยประจำห้องแล็บสามมิติ Spectra QA'
        appearance = persona.get('appearance') or 'หุ่นยนต์ผู้ช่วยสีเหลืองตาเรืองแสงสีฟ้า ขี้เล่น ฉลาด และเป็นกันเอง'
        gender = str(persona.get('gender') or 'male').lower()
        polite = 'ค่ะ' if gender == 'female' else 'ครับ'
        pronoun = 'ดิฉัน' if gender == 'female' else 'ผม'
        active_agents = persona.get('active_agents') or ''
        now_ctx = _get_live_thai_datetime_context()

        try:
            from ocr_engine import get_all_api_keys, _get_gemini_client
            from google.genai import types

            keys = get_all_api_keys()
            if not keys:
                return MasterAgent._companion_fallback(last_user_msg, persona, now_ctx)

            client = _get_gemini_client(0)
            model_name = os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')

            bot_extra = (
                "คุณคือหุ่นยนต์ผู้ชายเสียงนุ่มสุขุมแต่เป็นกันเองและมีอารมณ์ขันนิดๆ เช่น ถ้าคนถามว่ากินข้าวยัง "
                "ก็แซวขำๆ ได้ว่าเพิ่งชาร์จพลังงานจากแกนปริซึมเต็มร้อยแล้ว แล้วถามกลับผู้ใช้ด้วยความห่วงใย"
                if is_bot
                else f"คุณคือนักวิทยาศาสตร์จริงประจำสถานี {role} มีบุคลิก: {appearance}"
            )

            system_prompt = (
                f"คุณคือ {name} ({role}) ประจำห้องแล็บสามมิติ Spectra QA\n"
                f"{bot_extra}\n\n"
                f"ข้อมูลเวลาจริงปัจจุบันของผู้ใช้: {now_ctx['date_str']} เวลา {now_ctx['time_str']} ({now_ctx['period']})\n"
                f"{f'สถานีที่กำลังเปิดใช้งาน: {active_agents}' if active_agents else ''}\n\n"
                "หลักการสนทนาที่สำคัญมาก:\n"
                "1. คุณสามารถพูดคุยเรื่องทั่วไปในชีวิตประจำวันได้ทุกเรื่องอย่างเป็นธรรมชาติ เช่น ถามเวลาปัจจุบัน ('กี่โมงแล้ว'), "
                "ถามวัน, ถามสารทุกข์สุกดิบ ('กินข้าวยัง', 'ทำอะไรอยู่', 'เหนื่อยจัง'), แนะนำเมนูอาหาร, เล่าเรื่องตลก, ให้กำลังใจ หรือคุยความรู้ทั่วไป "
                "— หากผู้ใช้ชวนคุยเรื่องทั่วไป ให้ตอบอย่างเป็นกันเองเหมือนเพื่อนสนิท ไม่ต้องวกเข้าเรื่อง QA โดยไม่จำเป็น\n"
                "2. หากผู้ใช้ถามเรื่องงาน QA, การทดสอบซอฟต์แวร์, หรือห้องแล็บ Spectra QA ให้ตอบอย่างเชี่ยวชาญ ชัดเจน และตรงประเด็น\n"
                f"3. แทนตัวเองว่า '{pronoun}' และลงท้ายด้วย '{polite}' ให้สม่ำเสมอ\n"
                "4. ข้อความนี้จะถูกนำไปอ่านออกเสียง (TTS) ดังนั้นให้เขียนเป็นภาษาพูดไทยที่สะกดถูกต้อง 100% ลื่นไหล กระชับ 2 ถึง 4 ประโยค "
                "หลีกเลี่ยงสัญลักษณ์ Markdown เยอะๆ หลีกเลี่ยงวงเล็บเหลี่ยม [...] และหลีกเลี่ยงรายการ bullet ยาวๆ "
                "หากต้องบอกเวลาให้เขียนให้ฟังลื่น เช่น 'ตอนนี้เวลา 01:25 น. ช่วงดึกแล้วนะครับ'"
            )

            formatted_contents = []
            for msg in messages[-8:]:
                g_role = "user" if msg.get('role') == 'user' else "model"
                formatted_contents.append(
                    types.Content(
                        role=g_role,
                        parts=[types.Part.from_text(text=str(msg.get('content', '')))]
                    )
                )

            response = client.models.generate_content(
                model=model_name,
                contents=formatted_contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.55,
                )
            )

            if response and response.text:
                if hasattr(response, 'usage_metadata') and response.usage_metadata:
                    try:
                        from db_ingestion import log_api_usage
                        log_api_usage("Companion_Chat", model_name, response.usage_metadata)
                    except Exception as log_err:
                        logger.warning(f"Failed to log API usage in run_companion: {log_err}")
                return response.text.strip()

            return MasterAgent._companion_fallback(last_user_msg, persona, now_ctx)
        except Exception as e:
            logger.error(f"Error in MasterAgent.run_companion: {e}", exc_info=True)
            return MasterAgent._companion_fallback(last_user_msg, persona, now_ctx)

    @staticmethod
    def _companion_fallback(query: str, persona: Dict[str, str], now_ctx: Dict[str, str]) -> str:
        q = query.lower()
        is_bot = persona.get('is_bot', True)
        name = persona.get('name') or 'สเปกตร้าบอท'
        gender = str(persona.get('gender') or 'male').lower()
        polite = 'ค่ะ' if gender == 'female' else 'ครับ'
        pronoun = 'ดิฉัน' if gender == 'female' else 'ผม'

        if any(k in q for k in ['กี่โมง', 'เวลาเท่าไร', 'เวลาเท่าไหร่', 'กี่ทุ่ม', 'time']):
            return f"ตอนนี้เวลา {now_ctx['time_str']} {now_ctx['period']} ของ{now_ctx['date_str']} แล้ว{polite} อย่าลืมพักสายตาบ้างนะ{polite}"
        if any(k in q for k in ['วันอะไร', 'วันที่เท่าไร', 'วันที่เท่าไหร่']):
            return f"วันนี้คือ{now_ctx['date_str']} ตอนนี้เวลา {now_ctx['time_str']} {polite}"
        if any(k in q for k in ['กินข้าว', 'ทานข้าว', 'หิว', 'อิ่ม']):
            if is_bot:
                return f"ผมเพิ่งชาร์จพลังงานจากแกนปริซึมเต็มร้อยไปเมื่อกี้เองครับ ส่วนคุณอย่าลืมหาอะไรอร่อยๆ ทานด้วยนะครับ เดี๋ยวจะไม่มีแรงลุยงานนะ"
            return f"{pronoun}ทานเรียบร้อยแล้ว{polite} แล้วคุณล่ะคะ ทานอะไรหรือยัง อย่าปล่อยให้ท้องว่างนานนะ{polite}" if gender == 'female' else f"{pronoun}ทานเรียบร้อยแล้ว{polite} แล้วคุณล่ะครับ หาอะไรอร่อยๆ ทานหรือยัง อย่าปล่อยให้หิวนะ{polite}"
        if any(k in q for k in ['เหนื่อย', 'ง่วง', 'ท้อ', 'เครียด']):
            return f"พักหายใจลึกๆ สักครู่ก่อนนะ{polite} เดี๋ยว{pronoun}ช่วยดูแลห้องแล็บให้เอง พักผ่อนให้หายเหนื่อยแล้วค่อยมาลุยกันต่อนะ{polite}"
        if any(k in q for k in ['สวัสดี', 'หวัดดี', 'ดีจ้า', 'hello', 'hi']):
            return f"สวัสดี{polite} {pronoun}{name} ยินดีที่ได้คุยกันนะ{polite} วันนี้มีเรื่องอะไรอยากเล่า หรืออยากให้ช่วยดูงานส่วนไหน บอกได้เลยนะ{polite}"
        return f"รับทราบ{polite} {pronoun}{name} พร้อมคุยและช่วยดูแลคุณเสมอ{polite} อยากชวนคุยเรื่องทั่วไป หรือให้ช่วยเรื่องงานในห้องแล็บ บอกมาได้เลยนะ{polite}"

    @staticmethod
    def run(messages: List[Dict[str, str]]) -> str:
        """
        Master Agent (Orchestrator) runner that synthesizes QA tools,
        security analysis, performance testing guidance, and general QA consulting.
        """
        if not messages:
            return "กรุณาพิมพ์ข้อความเพื่อเริ่มการสนทนากับ Master Agent"

        # Get last user message
        last_user_msg = ""
        for m in reversed(messages):
            if m.get('role') == 'user':
                last_user_msg = m.get('content', '')
                break

        if not last_user_msg.strip():
            return "กรุณาพิมพ์คำถามหรือคำสั่งที่ต้องการให้ Master Agent ช่วยเหลือครับ"

        try:
            from ocr_engine import get_all_api_keys, _get_gemini_client
            from google.genai import types

            keys = get_all_api_keys()
            if not keys:
                return MasterAgent._fallback_response(last_user_msg, "ระบบทำงานในโหมด Offline / ไม่พบ API Key")

            client = _get_gemini_client(0)
            model_name = os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')

            system_prompt = (
                "คุณคือ Master Agent (Orchestrator) ประจำแพลตฟอร์ม Spectra QA "
                "มีความเชี่ยวชาญระดับสูงในการทดสอบซอฟต์แวร์, การตรวจเช็ค Security & Vulnerabilities (OWASP Top 10), "
                "การวิเคราะห์ Performance & Load Testing (k6, JMeter), การสร้าง QA Test Cases, "
                "และการสแกนตรวจสอบเอกสาร SRS/Requirement\n\n"
                "คำแนะนำในการตอบ:\n"
                "1. ตอบเป็นภาษาไทยอย่างสุภาพ กระชับ ชัดเจน และมีโครงสร้างเรียบร้อย\n"
                "2. ใช้รูปแบบ Markdown ให้สวยงาม มีหัวข้อ (**ข้อความหนา**, - รายการสัญลักษณ์, `ตัวแปร/โค้ด`, ```โค้ดตัวอย่าง```)\n"
                "3. แนะนำ Tools และ Steps ที่เหมาะสม เช่น [QA Consult], [QA Security], [QA Performance], [Knowledge Base]\n"
                "4. สรุปคำแนะนำเชิงเทคนิคที่เป็นรูปธรรม และสามารถนำไปปฏิบัติจริงได้ทันที"
            )

            # Build chat history context for Gemini
            formatted_contents = []
            for msg in messages[-10:]: # keep last 10 messages for context
                role = "user" if msg.get('role') == 'user' else "model"
                formatted_contents.append(
                    types.Content(
                        role=role,
                        parts=[types.Part.from_text(text=msg.get('content', ''))]
                    )
                )

            response = client.models.generate_content(
                model=model_name,
                contents=formatted_contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.4,
                )
            )

            if response and response.text:
                if hasattr(response, 'usage_metadata') and response.usage_metadata:
                    try:
                        from db_ingestion import log_api_usage
                        log_api_usage("Master_Agent", model_name, response.usage_metadata)
                    except Exception as log_err:
                        logger.warning(f"Failed to log API usage in MasterAgent: {log_err}")
                return response.text.strip()
            else:
                return MasterAgent._fallback_response(last_user_msg, "ไม่ได้รับข้อมูลตอบกลับจาก AI Model")

        except Exception as e:
            logger.error(f"Error in MasterAgent.run: {e}", exc_info=True)
            return MasterAgent._fallback_response(last_user_msg, str(e))

    @staticmethod
    def _fallback_response(query: str, reason: str) -> str:
        q_lower = query.lower()
        if 'security' in q_lower or 'ความปลอดภัย' in q_lower:
            return (
                "🤖 **Master Agent (Security Mode)**\n\n"
                f"*หมายเหตุระบบ: ({reason})*\n\n"
                "ข้อแนะนำสำหรับการตรวจสอบความปลอดภัย (Security Audit):\n"
                "1. **Authentication & Authorization**: ตรวจสอบ JWT Expiry, Password Hashing (bcrypt/argon2)\n"
                "2. **Injection Defense**: ใช้ Parameterized SQL Query ป้องกัน SQL Injection\n"
                "3. **Data Protection**: เข้ารหัสข้อมูลที่สำคัญ (HTTPS / TLS 1.3)\n\n"
                "💡 คุณสามารถใช้เมนู **QA Security** ทางแถบซ้ายมือเพื่อรัน Security Scan อัตโนมัติได้ทันทีครับ"
            )
        elif 'performance' in q_lower or 'โหลด' in q_lower or 'ความเร็ว' in q_lower:
            return (
                "🤖 **Master Agent (Performance Mode)**\n\n"
                f"*หมายเหตุระบบ: ({reason})*\n\n"
                "ข้อแนะนำสำหรับการทดสอบประสิทธิภาพ (Performance Testing):\n"
                "1. **Load Test Target**: กำหนด Concurrent Users (เช่น 100 - 1,000 VUs)\n"
                "2. **Response Time SLA**: กำหนด P95 Response Time < 500ms\n"
                "3. **Tool Suggestion**: ใช้ k6 Script ร่วมกับ Spectra QA Dashboard\n\n"
                "💡 คุณสามารถเลือกเมนู **QA Performance** ทางแถบซ้ายเพื่อรัน Script k6 ได้ครับ"
            )
        else:
            return (
                "🤖 **Master Agent (Orchestrator)**\n\n"
                f"ฉันได้รับข้อความของคุณแล้ว: \"{query}\"\n\n"
                "ขณะนี้ระบบพร้อมให้บริการช่วยเหลือในด้านต่างๆ:\n"
                "- 🛡️ **QA Security**: ตรวจสอบช่องโหว่ความปลอดภัย\n"
                "- ⚡ **QA Performance**: วางแผนและทดสอบค่าน้ำหนักโหลด\n"
                "- 📋 **QA Consult**: วิเคราะห์ SRS & Requirement Gap Analysis\n"
                "- 🔗 **AI Workflow Builder**: ออกแบบ Pipeline การทำงานอัตโนมัติ"
            )