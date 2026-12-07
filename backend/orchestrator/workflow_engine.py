import re
import logging
from collections import deque
from typing import List, Dict, Any, Tuple, Optional

logger = logging.getLogger("workflow_engine")

MAX_WORKFLOW_NODES = 30
MAX_WORKFLOW_EDGES = 100
MAX_DEBATE_LOOPS = 5

_PASS_REGEX = re.compile(r"^PASS\b", re.IGNORECASE)

# Agent display name mapping
AGENT_DISPLAY_NAMES = {
    "qa_doc_create": "QA Doc Creator",
    "qa_consult": "QA Consult",
    "qa_security_scan": "QA Security",
    "qa_research": "QA Research",
    "system": "🔧 System",
    "input": "📥 Input",
    "output": "📤 Output",
}

SUPPORTED_AGENT_TYPES = frozenset({
    "qa_security_scan",
    "qa_consult",
    "qa_research",
    "qa_doc_create",
})


def agent_name(agent_type: str) -> str:
    return AGENT_DISPLAY_NAMES.get(agent_type, str(agent_type or "Unknown"))


def make_msg(speaker: str, message: str, msg_type: str = "info") -> Dict[str, str]:
    """Create a structured chat message dict."""
    return {
        "speaker": speaker,
        "message": message,
        "type": msg_type,  # "info" | "speak" | "pass" | "error" | "system"
    }


def _clamp_debate_loops(raw_value: Any, default: int = 3) -> int:
    try:
        val = int(raw_value)
    except (TypeError, ValueError):
        val = default
    return max(1, min(MAX_DEBATE_LOOPS, val))


def is_critic_pass(feedback: str) -> bool:
    """Strictly match leading 'PASS' token (rejects 'PASSWORD', 'PASSING', 'NOT PASS')."""
    if not isinstance(feedback, str):
        return False
    return bool(_PASS_REGEX.match(feedback.strip()))


def execute_agent(
    agent_type: str,
    input_data: str,
    params: Dict[str, Any],
    user_context: Optional[Dict[str, Any]] = None,
) -> str:
    """Executes a specific QA workflow agent with the given input and optional project authorization context."""
    logger.info(f"Executing agent: {agent_type}")
    safe_params = params if isinstance(params, dict) else {}
    text_input = "" if input_data is None else str(input_data)

    if agent_type == "qa_security_scan":
        from orchestrator.master_agent import qa_security_scan
        return qa_security_scan(
            source_code=text_input,
            language=safe_params.get("language", "auto"),
            standard=safe_params.get("standard", "OWASP Top 10 (2021)"),
        )

    if agent_type == "qa_consult":
        from orchestrator.master_agent import qa_consult
        concise_instruction = str(
            safe_params.get("instruction")
            or "กรุณาตรวจสอบและประเมินความถูกต้องของเนื้อหาที่แนบเทียบกับ Knowledge Base และมาตรฐานของโครงการ"
        ).strip()
        return qa_consult(
            project_id=safe_params.get("project_id", ""),
            instruction=concise_instruction,
            original_text=text_input,
            doc_type=safe_params.get("doc_type", "general"),
            user_context=user_context,
        )

    if agent_type == "qa_research":
        from orchestrator.master_agent import qa_research
        return qa_research(
            project_id=safe_params.get("project_id", ""),
            question=text_input,
            research_mode=safe_params.get("research_mode", "deep_research"),
            user_context=user_context,
        )

    if agent_type == "qa_doc_create":
        from orchestrator.master_agent import _is_project_authorized
        project_id = str(safe_params.get("project_id", "") or "").strip()
        if project_id and not _is_project_authorized(project_id, user_context):
            raise PermissionError("Unauthorized project access in qa_doc_create")
        from agent_6_doc_creator import create_qa_document
        skill_id = safe_params.get("skill_id") or ""
        doc_type = safe_params.get("doc_type", "General Document")
        doc_name = safe_params.get("doc_name", "Generated Doc")
        reference_document_id = safe_params.get("reference_document_id")
        success, result = create_qa_document(
            project_id,
            doc_type,
            doc_name,
            skill_id,
            reference_document_id=reference_document_id,
            custom_prompt=text_input,
        )
        if success:
            return str(result or "")
        raise RuntimeError(f"QA Doc Creator failed: {result}")

    raise ValueError(f"Unknown agent type: {agent_type}")


def execute_debate_loop(
    generator: str,
    critic: str,
    initial_input: str,
    params: Dict[str, Any],
    chat_logs: List[Dict[str, str]],
    user_context: Optional[Dict[str, Any]] = None,
) -> str:
    """Runs a bounded iterative debate between a generator and a critic."""
    safe_params = params if isinstance(params, dict) else {}
    max_loops = _clamp_debate_loops(safe_params.get("max_loops", 3), default=3)
    current_content = "" if initial_input is None else str(initial_input)
    critic_feedback = ""

    gen_name = agent_name(generator)
    crit_name = agent_name(critic)

    chat_logs.append(
        make_msg(
            "🔧 System",
            f"เริ่มต้น Debate Loop ระหว่าง **{gen_name}** และ **{crit_name}** (สูงสุด {max_loops} รอบ)",
            "system",
        )
    )

    for i in range(max_loops):
        chat_logs.append(make_msg("🔧 System", f"— รอบที่ {i + 1} / {max_loops} —", "system"))

        # 1. Generator phase (passes initial input on round 1, and critic feedback on subsequent rounds)
        if i == 0:
            gen_input = current_content
        else:
            gen_input = (
                f"Here is the previous draft:\n\n{current_content}\n\n"
                f"Critic's feedback to address:\n\n{critic_feedback}"
            )

        chat_logs.append(make_msg(gen_name, "⏳ กำลังสร้าง/แก้ไขเนื้อหา...", "info"))
        try:
            current_content = execute_agent(generator, gen_input, safe_params, user_context=user_context)
        except Exception as e:
            logger.error(f"Debate generator '{generator}' failed on round {i + 1}: {e}", exc_info=True)
            chat_logs.append(make_msg(gen_name, f"❌ การสร้างเนื้อหาล้มเหลวในรอบที่ {i + 1}", "error"))
            raise RuntimeError(f"Debate generator '{generator}' failed on round {i + 1}") from e

        preview = current_content[:500] + ("..." if len(current_content) > 500 else "")
        chat_logs.append(make_msg(gen_name, preview, "speak"))

        # 2. Critic phase (avoid duplicating draft into both original_text and instruction for qa_consult)
        critic_directive = (
            "Please critically evaluate the attached draft. "
            "If it fully meets requirements, reply with exactly 'PASS' and nothing else. "
            "Otherwise provide specific, actionable feedback for improvement."
        )
        if critic == "qa_consult":
            critic_params = {**safe_params, "instruction": critic_directive}
            critic_input = current_content
        else:
            critic_params = safe_params
            critic_input = f"{critic_directive}\n\n{current_content}"

        chat_logs.append(make_msg(crit_name, "⏳ กำลังตรวจสอบและวิจารณ์...", "info"))
        try:
            critic_feedback = execute_agent(critic, critic_input, critic_params, user_context=user_context)
        except Exception as e:
            logger.error(f"Debate critic '{critic}' failed on round {i + 1}: {e}", exc_info=True)
            chat_logs.append(make_msg(crit_name, f"❌ การตรวจสอบล้มเหลวในรอบที่ {i + 1}", "error"))
            raise RuntimeError(f"Debate critic '{critic}' failed on round {i + 1}") from e

        critic_preview = critic_feedback[:500] + ("..." if len(critic_feedback) > 500 else "")
        chat_logs.append(make_msg(crit_name, critic_preview, "speak"))

        # 3. Strict PASS check
        if is_critic_pass(critic_feedback):
            chat_logs.append(make_msg(crit_name, "✅ ผ่านการตรวจสอบแล้ว! งานเสร็จสมบูรณ์", "pass"))
            break
        if i == max_loops - 1:
            chat_logs.append(make_msg("🔧 System", "⚠️ ครบจำนวนรอบสูงสุดแล้ว — ใช้ร่างล่าสุด", "system"))

    return current_content


def _validate_and_sort_dag(
    nodes: Any,
    edges: Any,
) -> Tuple[Optional[List[str]], Optional[Dict[str, Dict]], Optional[Dict[str, List[str]]], Optional[Tuple[str, str]]]:
    """
    Validate workflow graph structure, deduplicate edges, reject cycles/self-loops,
    and return a deterministic Kahn topological execution order.
    Returns (topo_order, node_map, incoming_sources, error_pair) where error_pair is (error_code, error_message).
    """
    if not isinstance(nodes, list) or len(nodes) == 0:
        return None, None, None, ("invalid_graph", "Workflow must contain at least one node.")
    if len(nodes) > MAX_WORKFLOW_NODES:
        return None, None, None, (
            "node_limit_exceeded",
            f"Workflow exceeds maximum allowed node count ({MAX_WORKFLOW_NODES}).",
        )
    if edges is None:
        edges = []
    if not isinstance(edges, list):
        return None, None, None, ("invalid_graph", "Workflow edges must be a list.")
    if len(edges) > MAX_WORKFLOW_EDGES:
        return None, None, None, (
            "edge_limit_exceeded",
            f"Workflow exceeds maximum allowed edge count ({MAX_WORKFLOW_EDGES}).",
        )

    node_map: Dict[str, Dict] = {}
    adj: Dict[str, List[str]] = {}
    in_degree: Dict[str, int] = {}
    incoming_sources: Dict[str, List[str]] = {}

    for node in nodes:
        if not isinstance(node, dict):
            return None, None, None, ("invalid_graph", "Each workflow node must be an object.")
        nid = node.get("id")
        if not isinstance(nid, str) or not nid.strip():
            return None, None, None, ("invalid_graph", "Each workflow node must have a non-empty string id.")
        if nid in node_map:
            return None, None, None, ("invalid_graph", f"Duplicate workflow node id: {nid}")
        node_map[nid] = node
        adj[nid] = []
        in_degree[nid] = 0
        incoming_sources[nid] = []

    seen_edges = set()
    for edge in edges:
        if not isinstance(edge, dict):
            return None, None, None, ("invalid_graph", "Each workflow edge must be an object.")
        source = edge.get("source")
        target = edge.get("target")
        if source not in node_map or target not in node_map:
            continue
        if source == target:
            return None, None, None, (
                "cycle_detected",
                f"Workflow graph contains a self-loop cycle on node '{source}'.",
            )
        pair = (source, target)
        if pair in seen_edges:
            # Deduplicate repeated edges cleanly
            continue
        seen_edges.add(pair)
        adj[source].append(target)
        in_degree[target] += 1
        incoming_sources[target].append(source)

    queue = deque([nid for nid, deg in in_degree.items() if deg == 0])
    topo_order: List[str] = []
    while queue:
        curr = queue.popleft()
        topo_order.append(curr)
        for child in adj[curr]:
            in_degree[child] -= 1
            if in_degree[child] == 0:
                queue.append(child)

    if len(topo_order) != len(node_map):
        return None, None, None, (
            "cycle_detected",
            "Workflow graph contains a cycle (DAG cycle detected); execution aborted.",
        )

    return topo_order, node_map, incoming_sources, None


def run_workflow(
    nodes: List[Dict],
    edges: List[Dict],
    user_context: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Validates and executes a DAG of workflow nodes.
    Returns structured status dict with chat_logs (and `logs` alias), final_output, node_outputs,
    success flag, status ('completed' | 'failed'), and error details on failure.
    """
    chat_logs: List[Dict[str, str]] = []
    chat_logs.append(make_msg("🔧 System", "เริ่มต้นการรัน Workflow Pipeline", "system"))

    topo_order, node_map, incoming_sources, graph_error = _validate_and_sort_dag(nodes, edges)
    if graph_error is not None or topo_order is None or node_map is None or incoming_sources is None:
        err_code, err_msg = graph_error or ("invalid_graph", "Invalid workflow graph.")
        logger.warning(f"Workflow graph validation failed ({err_code}): {err_msg}")
        chat_logs.append(make_msg("🔧 System", f"❌ {err_msg}", "error"))
        return {
            "success": False,
            "status": "failed",
            "error_code": err_code,
            "error": err_msg,
            "final_output": "",
            "chat_logs": chat_logs,
            "logs": chat_logs,
            "node_outputs": {},
        }

    outputs: Dict[str, str] = {}
    final_output = ""
    has_explicit_output_node = False
    last_node_output = ""

    for current_id in topo_order:
        node = node_map[current_id]
        node_type = node.get("type")
        data = node.get("data") if isinstance(node.get("data"), dict) else {}

        display_name = agent_name(data.get("agent_type", node_type))
        chat_logs.append(make_msg("🔧 System", f"▶ กำลังประมวลผลโหนด: **{display_name}**", "system"))

        input_texts = [outputs[src] for src in incoming_sources[current_id] if src in outputs]
        combined_input = "\n\n".join(input_texts) if input_texts else str(data.get("text", data.get("input_text", "")) or "")

        try:
            if node_type == "input":
                text_val = str(data.get("text", "") or "")
                outputs[current_id] = text_val
                last_node_output = text_val
                chat_logs.append(make_msg("📥 Input", text_val or "(ว่าง)", "speak"))

            elif node_type == "agent":
                agent_type = data.get("agent_type")
                name = agent_name(agent_type)
                chat_logs.append(make_msg(name, "⏳ กำลังทำงาน...", "info"))
                result = execute_agent(agent_type, combined_input, data, user_context=user_context)
                outputs[current_id] = result
                last_node_output = result
                preview = result[:500] + ("..." if len(result) > 500 else "")
                chat_logs.append(make_msg(name, preview, "speak"))

            elif node_type == "debate":
                generator = data.get("generator")
                critic = data.get("critic")
                result = execute_debate_loop(
                    generator,
                    critic,
                    combined_input,
                    data,
                    chat_logs,
                    user_context=user_context,
                )
                outputs[current_id] = result
                last_node_output = result

            elif node_type == "output":
                has_explicit_output_node = True
                outputs[current_id] = combined_input
                final_output = combined_input
                last_node_output = combined_input
                preview = combined_input[:500] + ("..." if len(combined_input) > 500 else "")
                chat_logs.append(make_msg("📤 Output", preview, "speak"))

            else:
                raise ValueError(f"Unsupported workflow node type: {node_type}")

        except Exception as e:
            err_msg = f"Workflow execution failed at node '{current_id}' ({display_name})."
            logger.error(f"Error at workflow node {current_id}: {e}", exc_info=True)
            chat_logs.append(make_msg("🔧 System", f"❌ เกิดข้อผิดพลาดที่โหนด {display_name}", "error"))
            return {
                "success": False,
                "status": "failed",
                "error_code": "node_execution_failed",
                "error": err_msg,
                "final_output": final_output,
                "chat_logs": chat_logs,
                "logs": chat_logs,
                "node_outputs": outputs,
            }

    if not has_explicit_output_node and last_node_output:
        final_output = last_node_output

    chat_logs.append(make_msg("🔧 System", "✅ Workflow ทำงานเสร็จสิ้น", "system"))
    return {
        "success": True,
        "status": "completed",
        "error_code": None,
        "error": None,
        "final_output": final_output,
        "chat_logs": chat_logs,
        "logs": chat_logs,
        "node_outputs": outputs,
    }
