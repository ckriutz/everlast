"""Find a project title from a private blueprint blob."""

from collections.abc import Generator
from durabletask import task

from worker.activities.surveyor_extract_title_activity import surveyor_extract_title_activity


def surveyor_orchestrator(context: task.OrchestrationContext, blob_name: str) -> Generator[task.Task[str], str, str]:
    return (yield context.call_activity(surveyor_extract_title_activity, input=blob_name))