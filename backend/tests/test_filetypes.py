API = "/api/v1"


def test_file_types(client):
    items = client.get(f"{API}/file-types").json()
    assert len(items) == 29
    assert {"id": "docx", "label": "DOCX", "group": "Documents"} in items
    assert {i["group"] for i in items} == {"Images", "Documents", "Archives", "Audio and video", "Other"}
