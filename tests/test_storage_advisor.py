import pytest

from appfootprint.storage_advisor import INSPECTIONS, GROUPS, Inspection, inspection_command, command_for_copy


@pytest.mark.parametrize("engine", ["docker", "podman"])
@pytest.mark.parametrize("use_sudo", [False, True])
def test_commands(engine, use_sudo):
    expected = ["system df", "system df -v", "ps -a --size", "images -a",
                "volume ls", "info", "container inspect CONTAINER_NAME", "image inspect IMAGE_NAME", "logs --tail 100 CONTAINER_NAME"]
    assert [inspection_command(engine, item, use_sudo) for item in INSPECTIONS] == [
        ("sudo " if use_sudo else "") + engine + " " + args for args in expected
    ]


def test_reject_unknown_engine():
    with pytest.raises(ValueError):
        inspection_command("other", INSPECTIONS[0])


def test_reject_unlisted_command():
    with pytest.raises(ValueError):
        inspection_command("docker", Inspection("Other", "system prune", ""))


@pytest.mark.parametrize("engine", ["docker", "podman"])
@pytest.mark.parametrize("use_sudo", [False, True])
def test_target_commands(engine, use_sudo):
    expected = {
        "Management": ["stop", "start", "restart"],
        "Cleanup": ["rm", "image rm", "volume rm"],
    }
    prefix = ("sudo " if use_sudo else "") + engine + " "
    for group, verbs in expected.items():
        assert [command_for_copy(engine, item, use_sudo, "test-object")
                for item in GROUPS[group]] == [
                    prefix + verb + " test-object" for verb in verbs
                ]
    assert command_for_copy(engine, INSPECTIONS[-1], use_sudo, "test-object") == (
        prefix + "logs --tail 100 test-object"
    )


@pytest.mark.parametrize("target", ["", " ", "--force", "-f", "CONTAINER_NAME",
                                    "two names", "x\ny", "x\x00y"])
def test_invalid_target(target):
    with pytest.raises(ValueError):
        command_for_copy("docker", GROUPS["Cleanup"][0], target=target)


def test_shell_metacharacters_quoted():
    assert command_for_copy("docker", GROUPS["Cleanup"][0], target="x;id") == "docker rm 'x;id'"


def test_no_bulk_or_forced_commands():
    for group in GROUPS.values():
        for item in group:
            assert "prune" not in item.arguments
            assert "--force" not in item.arguments


@pytest.mark.parametrize("engine", ["docker", "podman"])
def test_typed_inspection(engine):
    container = next(i for i in INSPECTIONS if i.title == "Inspect container")
    image = next(i for i in INSPECTIONS if i.title == "Inspect image")
    assert command_for_copy(engine, container, target="1c8d2bf0caaa") == (
        engine + " container inspect 1c8d2bf0caaa"
    )
    assert command_for_copy(engine, image, target="ghcr.io/example/image:latest") == (
        engine + " image inspect ghcr.io/example/image:latest"
    )
    with pytest.raises(ValueError, match="not an image"):
        command_for_copy(engine, container, target="ghcr.io/example/image:latest")


@pytest.mark.parametrize("target", ["test\u200bobject", "test\u202eobject", "test\xa0object"])
def test_invisible_character_feedback(target):
    with pytest.raises(ValueError, match="invisible character"):
        command_for_copy("docker", GROUPS["Cleanup"][0], target=target)


def test_pasted_outer_whitespace():
    assert command_for_copy("docker", GROUPS["Cleanup"][0], target="  1c8d2bf0caaa  ") == (
        "docker rm 1c8d2bf0caaa"
    )
