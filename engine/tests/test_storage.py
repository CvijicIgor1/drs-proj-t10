import io
from unittest.mock import Mock

import pytest
from flask import request
from PIL import Image
from werkzeug.datastructures import FileStorage
from werkzeug.exceptions import BadGateway, RequestEntityTooLarge, UnprocessableEntity

from app.services import storage


def make_file(image_format="JPEG", name="slika.jpg"):
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), "green").save(buffer, format=image_format)
    buffer.seek(0)
    return FileStorage(stream=buffer, filename=name)


def file_from_bytes(data, name="slika.jpg"):
    return FileStorage(stream=io.BytesIO(data), filename=name)


@pytest.mark.parametrize("image_format", ["JPEG", "PNG", "WEBP"])
def test_validate_image_accepts_allowed_formats(image_format):
    file = make_file(image_format)
    original = file.stream.getvalue()

    assert storage.validate_image(file) == original


def test_jpeg_with_multiple_pictures_is_accepted():
    image = Image.new("RGB", (8, 8), "green")
    buffer = io.BytesIO()
    image.save(buffer, format="MPO", save_all=True, append_images=[image])
    data = buffer.getvalue()
    with Image.open(io.BytesIO(data)) as opened:
        assert opened.format == "MPO"

    assert storage.validate_image(file_from_bytes(data)) == data


@pytest.mark.parametrize("image_format", ["JPEG", "PNG", "WEBP"])
def test_truncated_image_is_rejected(image_format):
    buffer = io.BytesIO()
    Image.effect_noise((200, 200), 80).convert("RGB").save(buffer, format=image_format)
    data = buffer.getvalue()

    with pytest.raises(UnprocessableEntity) as error:
        storage.validate_image(file_from_bytes(data[:len(data) // 2]))

    assert "image" in error.value.description["fields"]


def test_text_file_renamed_to_jpg_is_rejected():
    with pytest.raises(UnprocessableEntity) as error:
        storage.validate_image(file_from_bytes(b"ovo nije slika", "slika.jpg"))

    assert "image" in error.value.description["fields"]


def test_gif_is_rejected():
    with pytest.raises(UnprocessableEntity):
        storage.validate_image(make_file("GIF", "slika.gif"))


def test_missing_file_is_rejected():
    with pytest.raises(UnprocessableEntity):
        storage.validate_image(None)


def test_empty_file_is_rejected():
    with pytest.raises(UnprocessableEntity):
        storage.validate_image(file_from_bytes(b""))


def test_file_over_5_mb_returns_413():
    big = b"\xff\xd8" + b"0" * storage.MAX_IMAGE_BYTES
    with pytest.raises(RequestEntityTooLarge):
        storage.validate_image(file_from_bytes(big))


def test_upload_image_returns_url_and_public_id(monkeypatch):
    calls = {}

    def fake_upload(file, **options):
        calls.update(options)
        return {
            "secure_url": "https://res.cloudinary.com/demo/a.jpg",
            "public_id": "planinarska/avatars/a",
        }

    monkeypatch.setattr(storage.cloudinary.uploader, "upload", fake_upload)

    url, public_id = storage.upload_image(make_file(), storage.AVATARS_FOLDER)

    assert url == "https://res.cloudinary.com/demo/a.jpg"
    assert public_id == "planinarska/avatars/a"
    assert calls["folder"] == "planinarska/avatars"
    assert calls["timeout"] == storage.TIMEOUT_SECONDS


def test_upload_image_validates_before_calling_cloudinary(monkeypatch):
    def fake_upload(file, **options):
        raise AssertionError("Cloudinary ne sme da se zove za neispravnu sliku")

    monkeypatch.setattr(storage.cloudinary.uploader, "upload", fake_upload)

    with pytest.raises(UnprocessableEntity):
        storage.upload_image(file_from_bytes(b"nije slika"), storage.TRAILS_FOLDER)


def test_unavailable_cloudinary_returns_502(monkeypatch):
    def fake_upload(file, **options):
        raise TimeoutError("timeout")

    monkeypatch.setattr(storage.cloudinary.uploader, "upload", fake_upload)

    with pytest.raises(BadGateway) as error:
        storage.upload_image(make_file(), storage.AVATARS_FOLDER)

    assert error.value.description["message"]


def test_delete_image_returns_true_on_success(monkeypatch):
    calls = []

    def fake_destroy(public_id, **options):
        calls.append(public_id)
        return {"result": "ok"}

    monkeypatch.setattr(storage.cloudinary.uploader, "destroy", fake_destroy)

    assert storage.delete_image("planinarska/avatars/a") is True
    assert calls == ["planinarska/avatars/a"]


def test_delete_image_failure_is_logged_not_raised(monkeypatch):
    def fake_destroy(public_id, **options):
        raise TimeoutError("timeout")

    monkeypatch.setattr(storage.cloudinary.uploader, "destroy", fake_destroy)

    assert storage.delete_image("planinarska/avatars/a") is False


def test_delete_image_unsuccessful_result_is_logged(monkeypatch, caplog):
    monkeypatch.setattr(
        storage.cloudinary.uploader,
        "destroy",
        lambda public_id, **options: {"result": "not found"},
    )

    # Alembic (fileConfig) u testovima migracija isključuje postojeće logere
    monkeypatch.setattr(storage.logger, "disabled", False)

    with caplog.at_level("WARNING", logger=storage.__name__):
        assert storage.delete_image("planinarska/avatars/a") is False

    assert "planinarska/avatars/a" in caplog.text


def test_delete_image_without_public_id_does_nothing(monkeypatch):
    def fake_destroy(public_id, **options):
        raise AssertionError("ne sme da se zove")

    monkeypatch.setattr(storage.cloudinary.uploader, "destroy", fake_destroy)

    assert storage.delete_image(None) is False


def test_enqueue_image_deletions_uses_cleanup_queue(monkeypatch):
    queue = Mock()
    queue_factory = Mock(return_value=queue)
    monkeypatch.setattr(storage, "Queue", queue_factory)

    job = storage.enqueue_image_deletions(
        [None, "planinarska/avatars/user", "planinarska/avatars/user", ""]
    )

    assert job is queue.enqueue.return_value
    queue_factory.assert_called_once_with("cleanup", connection=storage.rq_redis)
    queue.enqueue.assert_called_once_with(
        storage.delete_images_job,
        ["planinarska/avatars/user"],
    )


def test_max_content_length_is_6_mb(web_app):
    assert web_app.config["MAX_CONTENT_LENGTH"] == 6 * 1024 * 1024


def test_oversized_request_returns_413(web_app):
    @web_app.post("/test-upload")
    def upload():
        return {"size": len(request.files["image"].read())}

    response = web_app.test_client().post(
        "/test-upload",
        data={"image": (io.BytesIO(b"0" * (7 * 1024 * 1024)), "velika.jpg")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 413
    assert response.get_json()["error"]["code"] == "payload_too_large"
