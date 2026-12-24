"""Platform Intelligence routes: Release Readiness, Traceability/Impact, Issue Sync, AI Observability & Job Queue SSE."""
import io
import logging
from datetime import datetime

from flask import Blueprint, Response, jsonify, request, send_file

logger = logging.getLogger(__name__)
bp = Blueprint("platform_intelligence", __name__)

from core.auth import _auth_401_response, resolve_request_auth
from core.project_access import allowed_project_keys, authorize_project, forbidden


def _body():
    """The JSON object sent, or {}."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@bp.before_request
def _guard_platform_routes():
    """Every route needs a login, and access to each project that the path, query or body names."""
    if request.method == "OPTIONS":
        return None
    if not resolve_request_auth():
        return _auth_401_response()
    in_path = (request.view_args or {}).get("project_id")
    if in_path is not None:
        real_id, err = authorize_project(in_path)
        if err:
            return err
        # The stored id, when the project was named by its code
        request.view_args["project_id"] = real_id
    for project_id in (request.args.get("project_id"), _body().get("project_id")):
        if str(project_id or "").strip():
            _, err = authorize_project(project_id)
            if err:
                return err
    return None


def _job_error(job):
    """A job of a project is for those who may use the project. A job of no project is for the user who
    started it and full-access users."""
    if allowed_project_keys() is None:
        return None
    if job.get("project_id"):
        return authorize_project(job["project_id"])[1]
    user = str((resolve_request_auth() or {}).get("user") or "").strip().lower()
    owner = str(job.get("created_by") or "").strip().lower()
    return None if user and user == owner else forbidden()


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
        # Without a project the figures would be everyone's
        pid, err = authorize_project(request.args.get("project_id") or "")
        if err:
            return err
        return jsonify({"success": True, "observability": get_ai_observability_stats(pid)})
    except Exception as e:
        logger.error(f"Error fetching AI observability: {e}", exc_info=True)
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/ai-observability/feedback", methods=["POST"])
def api_ai_feedback():
    try:
        from platform_intelligence import record_ai_feedback
        data = _body()
        pid, err = authorize_project(data.get("project_id") or "")
        if err:
            return err
        entry = record_ai_feedback(
            module=data.get("module") or "qa_security",
            accepted=bool(data.get("accepted", True)),
            project_id=str(pid or ""),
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
        if pid:
            pid, err = authorize_project(pid)
            if err:
                return err
        # stats counts the whole queue, so users can see why their job waits
        jobs = list_jobs(project_id=pid, visible=lambda job: _job_error(job) is None)
        return jsonify({"success": True, "stats": get_queue_stats(), "jobs": jobs})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route("/api/platform/jobs/<job_id>", methods=["GET"])
def api_platform_job_detail(job_id):
    from core.job_queue import get_job
    job = get_job(job_id)
    if not job:
        return jsonify({"error": "Job not found"}), 404
    err = _job_error(job)
    if err:
        return err
    return jsonify({"success": True, "job": job})


@bp.route("/api/platform/jobs/<job_id>/stream", methods=["GET"])
def api_platform_job_stream(job_id):
    from core.job_queue import get_job, stream_job_sse
    job = get_job(job_id)
    err = _job_error(job) if job else None
    if err:
        return err
    return Response(stream_job_sse(job_id), mimetype="text/event-stream")
