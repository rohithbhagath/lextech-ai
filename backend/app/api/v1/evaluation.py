import logging

from fastapi import APIRouter, BackgroundTasks, Depends, Query, status
from fastapi.responses import HTMLResponse

from backend.app.api.deps import check_rate_limit, get_current_user
from backend.app.evaluation.ragas_evaluator import RagasEvaluator
from backend.app.evaluation.reports import EvaluationReportGenerator

logger = logging.getLogger(__name__)
router = APIRouter()

# Global status tracking for evaluation runs
eval_status = {"is_running": False, "last_run": None, "error": None}


def bg_run_evaluation(force_offline: bool):
    """Background task executing the RAGAS evaluation runner."""
    global eval_status
    eval_status["is_running"] = True
    eval_status["error"] = None
    try:
        evaluator = RagasEvaluator()
        evaluator.run_and_save(force_offline=force_offline)
        eval_status["last_run"] = evaluator.get_latest_results().get("timestamp")
    except Exception as e:
        logger.error(f"Background evaluation run failed: {e}")
        eval_status["error"] = str(e)
    finally:
        eval_status["is_running"] = False


@router.get(
    "/evaluation/results",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(check_rate_limit)],
)
async def get_evaluation_results(current_user: dict = Depends(get_current_user)):
    """Retrieves aggregated evaluation scores and individual test runs."""
    evaluator = RagasEvaluator()
    results = evaluator.get_latest_results()

    return {
        "status": eval_status,
        "timestamp": results.get("timestamp"),
        "aggregated": results.get("aggregated"),
        "results_count": len(results.get("results", [])),
        "results": results.get("results"),
        "mode": results.get("mode"),
    }


@router.post(
    "/evaluation/run",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(check_rate_limit)],
)
async def trigger_evaluation(
    background_tasks: BackgroundTasks,
    force_offline: bool = Query(
        default=True, description="Force offline lexical overlap calculation"
    ),
    current_user: dict = Depends(get_current_user),
):
    """Triggers a background RAGAS evaluation run."""
    global eval_status
    if eval_status["is_running"]:
        return {
            "status": "already_running",
            "message": "An evaluation task is currently executing.",
        }

    background_tasks.add_task(bg_run_evaluation, force_offline)
    return {
        "status": "queued",
        "message": "Evaluation task has been successfully scheduled.",
    }


@router.get(
    "/evaluation/report",
    response_class=HTMLResponse,
    dependencies=[Depends(check_rate_limit)],
)
async def get_evaluation_report(current_user: dict = Depends(get_current_user)):
    """Generates and returns the styled HTML report directly to the browser."""
    evaluator = RagasEvaluator()
    results = evaluator.get_latest_results()
    generator = EvaluationReportGenerator()
    return generator.generate_html_report(results)
