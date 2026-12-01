from collections.abc import Generator

from durabletask import task

from worker.activities.labrador_extract_team_activity import labrador_extract_team_activity

def labrador_orchestrator(context: task.OrchestrationContext, blob_name: str) -> Generator[task.Task[str], str, str]:
    return (yield context.call_activity(labrador_extract_team_activity, input=blob_name))
