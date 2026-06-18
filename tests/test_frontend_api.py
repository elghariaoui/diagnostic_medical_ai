import json

import frontend.app as frontend_module


class DummyResp:
    def __init__(self, data, status=200):
        self._data = data
        self.status_code = status

    def json(self):
        return self._data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception(f"HTTP {self.status_code}")


def test_start_resume_get(monkeypatch):
    # Mock requests.post for start_session
    def fake_post(url, json=None, timeout=None):
        if url.endswith("/consultation/start"):
            return DummyResp({"thread_id": "tid123", "state": {"next": "awaiting_patient_answer", "question_count": 0}})
        if url.endswith("/consultation/resume"):
            # Simule une progression simple
            return DummyResp({"thread_id": json.get("thread_id"), "state": {"next": "awaiting_patient_answer", "question_count": 1}})
        raise RuntimeError("Unexpected POST")

    def fake_get(url, timeout=None):
        if "/consultation/" in url:
            return DummyResp({"next": "awaiting_patient_answer", "question_count": 1})
        raise RuntimeError("Unexpected GET")

    monkeypatch.setattr(frontend_module, "requests", type("R", (), {"post": staticmethod(fake_post), "get": staticmethod(fake_get)}))

    res = frontend_module.start_session("Toux et fièvre")
    assert res["thread_id"] == "tid123"

    res2 = frontend_module.resume_session("tid123", patient_answer="oui")
    assert res2["state"]["question_count"] == 1

    res3 = frontend_module.get_consultation_state("tid123")
    assert res3["next"] == "awaiting_patient_answer"
