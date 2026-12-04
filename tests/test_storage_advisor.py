import pytest

from appfootprint.storage_advisor import INSPECTIONS, Inspection, inspection_command


@pytest.mark.parametrize("engine", ["docker", "podman"])
@pytest.mark.parametrize("use_sudo", [False, True])
def test_commands(engine, use_sudo):
    expected = ["system df", "system df -v", "ps -a --size", "images -a",
                "volume ls", "info"]
    assert [inspection_command(engine, item, use_sudo) for item in INSPECTIONS] == [
        ("sudo " if use_sudo else "") + engine + " " + args for args in expected
    ]


def test_reject_unknown_engine():
    with pytest.raises(ValueError):
        inspection_command("other", INSPECTIONS[0])


def test_reject_unlisted_command():
    with pytest.raises(ValueError):
        inspection_command("docker", Inspection("Other", "system prune", ""))
