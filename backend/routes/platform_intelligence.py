"""Platform Intelligence routes: Release Readiness, Traceability/Impact, Issue Sync, AI Observability & Job Queue SSE."""
import io
import logging
from datetime import datetime

from flask import Blueprint, Response, jsonify, request, send_file

logger = logging.getLogger(__name__)
bp = Blueprint("platform_intelligence", __name__)


@bp.route("/api/platform/release-readiness/<project_id>", methods=["GET"])
def api_release_readiness(project_id):
    try:
        from platform_intelligence import compute_release_readiness
        return jsonify({"success": True, "readiness": compute_release_readiness(project_id)})
    except Exception as e:
        logger.error(f"Error computing release readiness: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/release-readiness/<project_id>/signoff-html", methods=["GET"])
def api_release_signoff_html(project_id):
    try:
        from platform_intelligence import compute_release_readiness, generate_release_signoff_html
        readiness = compute_release_readiness(project_id)
        html_doc = generate_release_signoff_html(readiness)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return send_file(
            io.BytesIO(html_doc.encode("utf-8")),
            mimetype="text/html; charset=utf-8",
            as_attachment=True,
            download_name=f"Spectra_QA_Release_SignOff_{project_id}_{stamp}.html",
        )
    except Exception as e:
        logger.error(f"Error exporting release sign-off HTML: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/traceability/<project_id>", methods=["GET"])
def api_traceability_matrix(project_id):
    try:
        from platform_intelligence import build_traceability_matrix
        return jsonify({"success": True, "traceability": build_traceability_matrix(project_id)})
    except Exception as e:
        logger.error(f"Error building traceability matrix: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/traceability/<project_id>/impact", methods=["POST"])
def api_traceability_impact(project_id):
    try:
        from platform_intelligence import analyze_requirement_impact
        data = request.get_json(silent=True) or {}
        res = analyze_requirement_impact(project_id, data.get("change_text") or "")
        return jsonify({"success": True, "impact": res})
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        logger.error(f"Error analyzing requirement impact: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/issue-sync", methods=["POST"])
def api_issue_sync():
    try:
        from platform_intelligence import sync_issue_to_tracker
        data = request.get_json(silent=True) or {}
        res = sync_issue_to_tracker(
            provider=data.get("provider") or "github",
            title=str(data.get("title") or "Spectra QA Issue"),
            description=str(data.get("description") or ""),
            severity=str(data.get("severity") or "High"),
            evidence=str(data.get("evidence") or ""),
            remediation=str(data.get("remediation") or ""),
            target=str(data.get("target") or ""),
            dry_run=bool(data.get("dry_run", False)),
        )
        return jsonify(res)
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        logger.error(f"Error syncing issue: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/ai-observability", methods=["GET"])
def api_ai_observability():
    try:
        from platform_intelligence import get_ai_observability_stats
        pid = request.args.get("project_id") or ""
        return jsonify({"success": True, "observability": get_ai_observability_stats(pid)})
    except Exception as e:
        logger.error(f"Error fetching AI observability: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/ai-observability/feedback", methods=["POST"])
def api_ai_feedback():
    try:
        from platform_intelligence import record_ai_feedback
        data = request.get_json(silent=True) or {}
        entry = record_ai_feedback(
            module=data.get("module") or "qa_security",
            accepted=bool(data.get("accepted", True)),
            project_id=str(data.get("project_id") or ""),
            note=str(data.get("note") or ""),
        )
        return jsonify({"success": True, "entry": entry})
    except Exception as e:
        logger.error(f"Error recording AI feedback: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/ai-observability/route", methods=["POST"])
def api_ai_model_route():
    try:
        from platform_intelligence import route_ai_model
        data = request.get_json(silent=True) or {}
        rec = route_ai_model(
            task_type=data.get("task_type") or "general",
            input_chars=int(data.get("input_chars") or 0),
        )
        return jsonify({"success": True, "routing": rec})
    except Exception as e:
        logger.error(f"Error routing AI model: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/jobs", methods=["GET"])
def api_platform_jobs_list():
    try:
        from core.job_queue import get_queue_stats, list_jobs
        pid = request.args.get("project_id") or ""
        return jsonify({"success": True, "stats": get_queue_stats(), "jobs": list_jobs(project_id=pid)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/jobs/<job_id>", methods=["GET"])
def api_platform_job_detail(job_id):
    from core.job_queue import get_job
    job = get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    return jsonify({"success": True, "job": job})


@bp.route("/api/platform/jobs/<job_id>/stream", methods=["GET"])
def api_platform_job_stream(job_id):
    from core.job_queue import stream_job_sse
    return Response(stream_job_sse(job_id), mimetype="text/event-stream")
