import pytest

API = "/api/v1"


def upload(client, data, name="img.dd"):
    return client.post(f"{API}/images", files={"file": (name, data, "application/octet-stream")})


def test_hex_returns_the_bytes_at_the_offset(client):
    data = bytes(range(256)) * 4
    img = upload(client, data).json()
    r = client.get(f"{API}/images/{img['id']}/hex", params={"offset": 10, "length": 16})
    assert r.json() == {"offset": 10, "length": 16, "hex": data[10:26].hex()}


def test_hex_is_clamped_at_the_end(client):
    img = upload(client, bytes(1024)).json()
    r = client.get(f"{API}/images/{img['id']}/hex", params={"offset": 1000, "length": 100})
    assert r.json()["length"] == 24 and len(r.json()["hex"]) == 48


def test_hex_offset_past_the_end_is_400(client):
    img = upload(client, bytes(100)).json()
    assert client.get(f"{API}/images/{img['id']}/hex", params={"offset": 100}).status_code == 400


@pytest.mark.parametrize("length", [0, 5000])
def test_hex_length_limits(client, length):
    img = upload(client, bytes(100)).json()
    assert client.get(f"{API}/images/{img['id']}/hex", params={"length": length}).status_code == 422


def test_hex_unknown_image(client):
    assert client.get(f"{API}/images/99999/hex").status_code == 404
