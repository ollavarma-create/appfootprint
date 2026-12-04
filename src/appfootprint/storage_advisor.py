"""Copy-only container storage guidance."""
import shlex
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
    Inspection("Inspect container", "inspect CONTAINER_NAME",
               "Show configuration and mounts. Output may contain credentials; redact before sharing."),
    Inspection("Container logs", "logs --tail 100 CONTAINER_NAME",
               "Read the last 100 log lines. Logs may contain private information."),
)

MANAGEMENT = (
    Inspection("Stop container", "stop CONTAINER_NAME",
               "Stop a running container. This interrupts its services."),
    Inspection("Start container", "start CONTAINER_NAME",
               "Start an existing stopped container; services and background jobs may resume."),
    Inspection("Restart container", "restart CONTAINER_NAME",
               "Restart an existing container. Expect a service interruption."),
)

CLEANUP = (
    Inspection("Remove stopped container", "rm CONTAINER_NAME",
               "Deletes the container and its writable layer. Back up needed data first. "
               "Does not request removal of volumes."),
    Inspection("Remove image", "image rm IMAGE_NAME",
               "Removes the selected image or tag. Check dependent containers and rollback needs first."),
    Inspection("Remove persistent volume", "volume rm VOLUME_NAME",
               "Permanently deletes volume data if removal succeeds. Verify mounts and backups first."),
)

GROUPS = {"Inspection": INSPECTIONS, "Management": MANAGEMENT, "Cleanup": CLEANUP}
PLACEHOLDERS = {"CONTAINER_NAME", "IMAGE_NAME", "VOLUME_NAME"}

DOCUMENTATION = {
    "docker": "https://docs.docker.com/reference/cli/docker/",
    "podman": "https://docs.podman.io/en/latest/Commands.html",
}


def inspection_command(engine: str, inspection: Inspection, use_sudo: bool = False) -> str:
    if engine not in DOCUMENTATION or not any(inspection in group for group in GROUPS.values()):
        raise ValueError("Unsupported inspection")
    return ("sudo " if use_sudo else "") + engine + " " + inspection.arguments


def command_for_copy(engine: str, inspection: Inspection, use_sudo: bool = False,
                     target: str = "") -> str:
    """Require an explicit, shell-safe target for commands that act on an object."""
    command = inspection_command(engine, inspection, use_sudo)
    last = command.split()[-1]
    if last not in PLACEHOLDERS:
        return command
    target = target.strip()
    if not target or target.startswith("-") or target in PLACEHOLDERS or any(
        c.isspace() or ord(c) < 32 or ord(c) == 127 for c in target
    ):
        raise ValueError("Enter an explicit object name or ID, not an option or placeholder.")
    return command.rsplit(" ", 1)[0] + " " + shlex.quote(target)
