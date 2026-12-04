"""Copy-only container storage inspection guidance."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Inspection:
    title: str
    arguments: str
    explanation: str


INSPECTIONS = (
    Inspection("Storage overview", "system df",
               "Summary of images, containers, volumes and reported reclaimable space. "
               "Reclaimable does not mean safe to remove."),
    Inspection("Detailed storage", "system df -v",
               "Inspect individual images, containers and volumes, including shared layers "
               "where reported. Shared image sizes are not additive."),
    Inspection("All containers", "ps -a --size",
               "Include stopped and failed containers. Writable-layer sizes do not "
               "include every log, mount or external data directory."),
    Inspection("All images", "images -a",
               "List locally stored images, including intermediate images where supported."),
    Inspection("Persistent volumes", "volume ls",
               "List named volumes. An unused volume may still contain valuable data."),
    Inspection("Storage configuration", "info",
               "Inspect storage backend and data root. Output can include private system details."),
)

DOCUMENTATION = {
    "docker": "https://docs.docker.com/reference/cli/docker/",
    "podman": "https://docs.podman.io/en/latest/Commands.html",
}


def inspection_command(engine: str, inspection: Inspection, use_sudo: bool = False) -> str:
    if engine not in DOCUMENTATION or inspection not in INSPECTIONS:
        raise ValueError("Unsupported inspection")
    return ("sudo " if use_sudo else "") + engine + " " + inspection.arguments
