import json

from app.extensions import db
from app.models import ExamSession
from tests.conftest import make_image


def _create_session(client):
    response = client.post(
        "/sessions/new",
        data={"patient_ref": "PT-TEST", "operator": "Dr. Test", "exam_type": "demo"},
    )
    assert response.status_code == 302
    location = response.headers["Location"]
    return int(location.rstrip("/").split("/")[-1])


def test_end_to_end_flow(client, app):
    session_id = _create_session(client)

    files = [
        (make_image(1), "a.png"),
        (make_image(2), "b.png"),
        (make_image(1), "a_duplicate.png"),
        (make_image(3, blur=True), "blurry.png"),
    ]
    response = client.post(
        f"/sessions/{session_id}/upload",
        data={"files": files},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        findings = json.loads(session.findings_json)
        assert findings["summary"]["total"] == 4
        assert findings["summary"]["duplicates"] >= 1
        assert findings["summary"]["selected"] >= 1

    report = client.get(f"/sessions/{session_id}/report")
    assert report.status_code == 200
    assert b"Doctor report" in report.data
    assert b"Keyframes" not in report.data
    assert b"Quality summary" not in report.data

    signed = client.post(
        f"/sessions/{session_id}/sign",
        data={"signed_by": "Dr. Test"},
        follow_redirects=True,
    )
    assert signed.status_code == 200

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert session.is_signed
        assert session.signed_by == "Dr. Test"
