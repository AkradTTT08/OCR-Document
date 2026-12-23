from pydantic import BaseModel, Field, computed_field, model_validator
from typing import List, Dict, Any, Optional


class DocumentState(BaseModel):
    """
    Shared State / Context for the Multi-Agent Document Checking Pipeline
    """
    original_text: str
    lang: str = "tha+eng"
    spell_errors: List[Dict[str, Any]] = Field(default_factory=list)
    format_errors: List[Dict[str, Any]] = Field(default_factory=list)
    tokens: List[Dict[str, Any]] = Field(default_factory=list)
    summary: Dict[str, Any] = Field(default_factory=dict)
    final_review_summary: Optional[str] = None
    corrected_text: Optional[str] = None
    iteration_count: int = 0
    status: str = "pending"  # pending, spellcheck, formatcheck, review, completed, failed
    error: Optional[str] = None


class QAState(BaseModel):
    """
    Shared State / Context for QA Consult and QA Research Agents.
    `final_report` is a live synchronized property alias over `report` so mutations to
    either attribute always stay consistent.
    """
    project_id: str
    original_text: str = ""
    instruction: str = ""
    kb_context: str = ""
    prev_report_context: str = ""
    skill_instructions: str = ""
    doc_type: str = "general"
    project_name: str = "Unknown"
    project_code: str = ""

    # Execution details
    report: Optional[str] = None
    report_parts: List[str] = Field(default_factory=list)  # one report per document part (QA Consult)
    coverage_gaps: List[str] = Field(default_factory=list)  # why the document was not fully analysed
    status: str = "pending"
    error: Optional[str] = None

    @model_validator(mode="before")
    @classmethod
    def _sync_initial_final_report(cls, data: Any) -> Any:
        if isinstance(data, dict):
            if data.get("final_report") is not None and data.get("report") is None:
                data = {**data, "report": data["final_report"]}
        return data

    @computed_field
    @property
    def final_report(self) -> Optional[str]:
        return self.report

    @final_report.setter
    def final_report(self, value: Optional[str]) -> None:
        self.report = value


class QASecurityState(BaseModel):
    """
    Shared State for QA Security Agent (Code Scanning)
    """
    source_code: str
    language: str = "auto"
    standard: str = "OWASP Top 10 (2021)"
    report: Optional[str] = None
    vulnerability_count: int = 0
    status: str = "pending"
    error: Optional[str] = None
