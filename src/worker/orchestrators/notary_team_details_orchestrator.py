"""Run Labrador then Notary to verify project team credentials and seals on a blueprint blob."""

from collections.abc import Generator
from durabletask import task

from worker.activities.labrador_extract_team_activity import labrador_extract_team_activity
from worker.activities.pull_notary_details_activity import pull_notary_details_activity


def notary_team_details_orchestrator(context: task.OrchestrationContext, blob_name: str) -> Generator[task.Task[str], str, str]:
    team_details = yield context.call_activity(labrador_extract_team_activity, input=blob_name)
    payload = {
        "blob_name": blob_name,
        "as_of": context.current_utc_datetime.date().isoformat(),
        "team_details": team_details,
    }
    return (yield context.call_activity(pull_notary_details_activity, input=payload))