import io
import zipfile

import numpy as np
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import (
    ExplicitVRLittleEndian,
    SecondaryCaptureImageStorage,
    generate_uid,
)

from app.extensions import db
from app.models import ExamSession
from app.services import ingest


def _create_session(client):
    response = client.post(
        "/sessions/new",
        data={"patient_ref": "PT-DCM", "operator": "Dr. DICOM", "exam_type": "demo"},
    )
    assert response.status_code == 302
    return int(response.headers["Location"].rstrip("/").split("/")[-1])


def _dicom_bytes(frames=1):
    array = np.zeros((frames, 64, 64), dtype=np.uint8)
    for index in range(frames):
        for row in range(64):
            array[index, row, :] = (row * 4 + index * 20) % 256

    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian

    dataset = FileDataset(None, {}, file_meta=meta, preamble=b"\0" * 128)
    dataset.SOPClassUID = meta.MediaStorageSOPClassUID
    dataset.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
    dataset.Modality = "US"
    dataset.Rows = array.shape[1]
    dataset.Columns = array.shape[2]
    dataset.SamplesPerPixel = 1
    dataset.PhotometricInterpretation = "MONOCHROME2"
    dataset.BitsAllocated = 8
    dataset.BitsStored = 8
    dataset.HighBit = 7
    dataset.PixelRepresentation = 0
    if frames > 1:
        dataset.NumberOfFrames = frames
        dataset.PixelData = array.tobytes()
    else:
        dataset.PixelData = array[0].tobytes()

    buffer = io.BytesIO()
    dataset.save_as(buffer, enforce_file_format=True)
    return buffer.getvalue()


def test_dicom_single_frame_upload(client, app):
    session_id = _create_session(client)
    response = client.post(
        f"/sessions/{session_id}/upload",
        data={"files": (io.BytesIO(_dicom_bytes()), "scan.dcm")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert len(session.images) == 1
        image = session.images[0]
        assert image.original_name == "scan.png"
        assert image.stored_name.endswith(".png")
        assert image.thumb_name.endswith(".jpg")


def test_dicom_multi_frame_upload_splits_frames(client, app):
    session_id = _create_session(client)
    response = client.post(
        f"/sessions/{session_id}/upload",
        data={"files": (io.BytesIO(_dicom_bytes(frames=3)), "cine.dcm")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        names = sorted(image.original_name for image in session.images)
        assert names == [
            "cine_frame_00001.png",
            "cine_frame_00002.png",
            "cine_frame_00003.png",
        ]


def test_dicom_inside_zip_is_converted(client, app):
    session_id = _create_session(client)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("study/scan.dcm", _dicom_bytes())
    archive.seek(0)

    response = client.post(
        f"/sessions/{session_id}/upload",
        data={"files": (archive, "study.zip")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert len(session.images) == 1
        assert session.images[0].stored_name.endswith(".png")


def test_corrupt_dicom_reports_no_valid_upload(client, app):
    session_id = _create_session(client)
    response = client.post(
        f"/sessions/{session_id}/upload",
        data={"files": (io.BytesIO(b"not a dicom"), "broken.dcm")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"broken.dcm" in response.data

    with app.app_context():
        assert db.session.get(ExamSession, session_id).images == []


def test_iter_png_frames_rejects_non_dicom():
    frames = list(ingest.dicom.iter_png_frames(b"not a dicom", "broken.dcm"))
    assert len(frames) == 1
    assert frames[0][0] == "broken.dcm"
    assert frames[0][1].read() == b""
