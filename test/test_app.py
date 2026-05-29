from io import BytesIO

from src.app import create_app


class FakeS3Client:
    def __init__(self):
        self.uploads = []
        self.deletes = []
        self.objects = [
            {
                "Key": "photos/example.jpg",
                "Size": 2048,
                "LastModified": None,
            }
        ]

    def list_objects_v2(self, Bucket, Prefix):
        assert Bucket == "ckc101-024"
        assert Prefix == "photos/"
        return {"Contents": self.objects}

    def upload_fileobj(self, stream, bucket, key, ExtraArgs):
        self.uploads.append(
            {
                "content": stream.read(),
                "bucket": bucket,
                "key": key,
                "extra_args": ExtraArgs,
            }
        )

    def delete_object(self, Bucket, Key):
        self.deletes.append({"bucket": Bucket, "key": Key})
        self.objects = [item for item in self.objects if item["Key"] != Key]

    def generate_presigned_url(self, operation, Params, ExpiresIn):
        assert operation == "get_object"
        assert ExpiresIn == 300
        return f"https://example.test/{Params['Key']}"


class FakeStressTestController:
    def __init__(self):
        self.active = False

    def status(self):
        return {"active": self.active, "target_cpu_percent": 80, "workers": 0}

    def start(self):
        self.active = True
        return {"active": self.active, "target_cpu_percent": 80, "workers": 1}

    def stop(self):
        self.active = False
        return {"active": self.active, "target_cpu_percent": 80, "workers": 0}


def app_with_fake_s3():
    app = create_app()
    app.config["TESTING"] = True
    app.config["S3_CLIENT"] = FakeS3Client()
    app.config["STRESS_TEST_CONTROLLER"] = FakeStressTestController()
    return app


def test_index_returns_ok_status():
    app = app_with_fake_s3()

    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "壓力測試" in page
    assert "解除測試" in page
    assert "預設指定股票" in page
    assert "下午上班的公司" in page
    assert "2330.TW" in page
    assert "午後客服中心" in page


def test_stocks_api_returns_default_stocks():
    app = app_with_fake_s3()

    with app.test_client() as client:
        response = client.get("/api/stocks")

    assert response.status_code == 200
    assert response.get_json()[0] == {
        "symbol": "2330.TW",
        "name": "台積電",
        "market": "台股",
    }


def test_afternoon_companies_api_returns_default_companies():
    app = app_with_fake_s3()

    with app.test_client() as client:
        response = client.get("/api/afternoon-companies")

    assert response.status_code == 200
    assert response.get_json()[0] == {
        "name": "午後客服中心",
        "work_time": "13:00-21:00",
        "type": "客服",
    }


def test_health_returns_healthy_status():
    app = app_with_fake_s3()

    with app.test_client() as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}


def test_stress_test_status_returns_inactive_state():
    app = app_with_fake_s3()

    with app.test_client() as client:
        response = client.get("/api/stress-test/status")

    assert response.status_code == 200
    assert response.get_json() == {
        "active": False,
        "target_cpu_percent": 80,
        "workers": 0,
    }


def test_stress_test_start_and_stop_toggle_state():
    app = app_with_fake_s3()

    with app.test_client() as client:
        start_response = client.post("/api/stress-test/start")
        status_response = client.get("/api/stress-test/status")
        stop_response = client.post("/api/stress-test/stop")

    assert start_response.status_code == 200
    assert start_response.get_json() == {
        "active": True,
        "target_cpu_percent": 80,
        "workers": 1,
    }
    assert status_response.get_json()["active"] is True
    assert stop_response.status_code == 200
    assert stop_response.get_json() == {
        "active": False,
        "target_cpu_percent": 80,
        "workers": 0,
    }


def test_photos_page_lists_s3_photos():
    app = app_with_fake_s3()

    with app.test_client() as client:
        response = client.get("/photos")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "照片管理" in page
    assert "example.jpg" in page
    assert "/photos/photos/example.jpg/delete" in page
    assert "刪除" in page
    assert "上傳中..." in page


def test_upload_photo_sends_file_to_s3():
    app = app_with_fake_s3()
    fake_s3 = app.config["S3_CLIENT"]

    with app.test_client() as client:
        response = client.post(
            "/photos",
            data={"photo": (BytesIO(b"fake image"), "test.jpg")},
            content_type="multipart/form-data",
        )

    assert response.status_code == 302
    assert fake_s3.uploads[0]["bucket"] == "ckc101-024"
    assert fake_s3.uploads[0]["key"].startswith("photos/")
    assert fake_s3.uploads[0]["key"].endswith("_test.jpg")
    assert fake_s3.uploads[0]["content"] == b"fake image"


def test_upload_rejects_non_photo_extension():
    app = app_with_fake_s3()
    fake_s3 = app.config["S3_CLIENT"]

    with app.test_client() as client:
        response = client.post(
            "/photos",
            data={"photo": (BytesIO(b"not image"), "notes.txt")},
            content_type="multipart/form-data",
        )

    assert response.status_code == 302
    assert fake_s3.uploads == []


def test_photo_download_redirects_to_presigned_url():
    app = app_with_fake_s3()

    with app.test_client() as client:
        response = client.get("/photos/photos/example.jpg/download")

    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.test/photos/example.jpg"


def test_delete_photo_removes_s3_object():
    app = app_with_fake_s3()
    fake_s3 = app.config["S3_CLIENT"]

    with app.test_client() as client:
        response = client.post("/photos/photos/example.jpg/delete")

    assert response.status_code == 302
    assert fake_s3.deletes == [{"bucket": "ckc101-024", "key": "photos/example.jpg"}]
    assert fake_s3.objects == []


def test_delete_rejects_key_outside_photo_prefix():
    app = app_with_fake_s3()
    fake_s3 = app.config["S3_CLIENT"]

    with app.test_client() as client:
        response = client.post("/photos/private/example.jpg/delete")

    assert response.status_code == 404
    assert fake_s3.deletes == []
