import logging
from .state import DocumentState, QAState, QASecurityState

logger = logging.getLogger(__name__)


def run_document_pipeline(text: str, lang: str = "tha+eng") -> DocumentState:
    """
    Executes the deterministic Sequential Pipeline for document checking.
    Lazy-imports document agents so QA Consult/Research/Security callers avoid unnecessary startup overhead.
    """
    from .agents import SpellCheckerAgent, FormatCheckerAgent, FinalReviewerAgent

    state = DocumentState(original_text=text, lang=lang)

    # Node 1: Spell Check
    try:
        state = SpellCheckerAgent.run(state)
    except Exception as e:
        logger.error(f"SpellCheckerAgent failed in run_document_pipeline: {e}", exc_info=True)
        state.status = "failed"
        state.error = "Spell check stage failed."
        return state

    if state.status == "failed":
        return state

    # Node 2: Format Check
    try:
        state = FormatCheckerAgent.run(state)
    except Exception as e:
        logger.error(f"FormatCheckerAgent failed in run_document_pipeline: {e}", exc_info=True)
        state.status = "failed"
        state.error = "Format check stage failed."
        return state

    if state.status == "failed":
        return state

    # Node 3: Final Review (Supervisor/Reviewer)
    try:
        state = FinalReviewerAgent.run(state)
    except Exception as e:
        logger.error(f"FinalReviewerAgent failed in run_document_pipeline: {e}", exc_info=True)
        state.status = "failed"
        state.error = "Final review stage failed."
        return state

    if state.status != "failed" and not state.error:
        state.status = "completed"
    return state


def run_qa_consult(state: QAState) -> QAState:
    """Executes the QA Consult Agent."""
    from .agents import QAConsultAgent
    return QAConsultAgent.run(state)


def run_qa_research(state: QAState) -> QAState:
    """Executes the QA Research Agent."""
    from .agents import QAResearchAgent
    return QAResearchAgent.run(state)


def run_qa_security(state: QASecurityState) -> QASecurityState:
    """Executes the QA Security Agent."""
    from .agents import QASecurityAgent
    return QASecurityAgent.run(state)
