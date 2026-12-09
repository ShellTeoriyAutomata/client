"""Run in the composed platform tree with pytest and its test helpers."""

import os

import httpx
import pytest
from fastapi.testclient import TestClient

from server.main import create_server
from server.tests.attempts.test_attempt_lifecycle import ATTEMPTS, sign_in, start
from server.tests.attempts.test_practice_submission import admin_attempt, read_result, submit
from server.tests.test_student_access import ADMIN, ADMIN_SECRET, add_student

from tools.test_desktop_server import reserve_port, start_server, wait_for_server

EDITOR = "/api/v1/admin/pushdown/address"


@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard"])
def test_release_teacher_student_and_history(tmp_path, difficulty):
    with TestClient(
        create_server(tmp_path / "pushdown.sqlite3", ADMIN_SECRET),
        base_url="http://127.0.0.1",
        client=("127.0.0.1", 50000),
    ) as client:
        exercise_flow(client, difficulty)


def exercise_flow(client, difficulty):
    assert client.get(EDITOR).status_code == 403
    release = client.get("/api/v1/platform").json()
    assert {module["lab_id"] for module in release["modules"]} == {
        "recognizing-automaton", "pushdown-automaton",
    }
    edit = client.get(EDITOR, headers=ADMIN).json()
    edit["exercise"]["difficulty"] = difficulty
    edit["exercise"]["word"] = "ул. Мира, д. 12, кв. 3"
    publication = client.put(EDITOR, headers=ADMIN, json=edit)
    assert publication.status_code == 200, publication.text
    assert client.put(EDITOR, headers=ADMIN, json=edit).json() == publication.json()

    access_path = "/api/v1/admin/labs/pushdown-automaton/access"
    access = client.get(access_path, headers=ADMIN).json()
    closed = client.put(access_path, headers=ADMIN, json={
        "allow_start": False, "finish_active": False, "base_revision": access["revision"],
    })
    assert closed.status_code == 200 and not closed.json()["allow_start"], closed.text
    reopened = client.put(access_path, headers=ADMIN, json={
        "allow_start": True, "finish_active": False, "base_revision": closed.json()["revision"],
    })
    assert reopened.status_code == 200 and reopened.json()["allow_start"], reopened.text

    student = add_student(client)
    headers = sign_in(client, student)
    attempt = start(client, headers, lab_id="pushdown-automaton", variant="address")
    assert attempt["practice"]["assignment"]["condition"]["word"] == edit["exercise"]["word"]
    assert "evaluation" not in attempt["practice"]
    replacement = publication.json()
    replacement["exercise"]["word"] += "4"
    changed = client.put(EDITOR, headers=ADMIN, json=replacement)
    assert changed.status_code == 200, changed.text

    answer = {"outcome": "accept"}
    saved = client.post(f"{ATTEMPTS}/{attempt['id']}/draft", headers=headers, json={
        "request_key": "1" * 64, "base_revision": attempt["revision"], "draft": answer,
    })
    assert saved.status_code == 200, saved.text
    attempt = saved.json()["attempt"]
    assert attempt["draft"]["outcome"] == "accept"
    stage = None if difficulty == "hard" else "recognition"
    sent = submit(client, headers, attempt, 2, answer, stage)
    assert sent.status_code == 202, sent.text
    wrong = read_result(client, headers, attempt, 2)
    assert not wrong["submission"]["accepted"]

    attempt = wrong["attempt"]
    correct_answer = {"outcome": "input-short"}
    corrected = submit(client, headers, attempt, 3, correct_answer, stage)
    assert corrected.status_code == 202, corrected.text
    result = read_result(client, headers, attempt, 3)
    assert result["submission"]["accepted"]
    assert admin_attempt(client, student, attempt)["draft"]["outcome"] == "input-short"



@pytest.mark.skipif(not os.environ.get("LAB_INSTALLATION_TEST_SIDECAR"), reason="no packaged server")
def test_packaged_pushdown_flow(tmp_path, monkeypatch):
    monkeypatch.setattr("tools.test_desktop_server.ADMIN_SECRET", ADMIN_SECRET)
    port = reserve_port()
    with (
        start_server(port, tmp_path / "pushdown-sidecar.sqlite3", stdout=None) as process,
        httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=4) as client,
    ):
        wait_for_server(process, client)
        exercise_flow(client, "hard")
