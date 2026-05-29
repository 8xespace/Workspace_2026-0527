from datetime import datetime, timezone
from multiprocessing import Event, Process
import os
from pathlib import Path
from threading import Lock
import time
from uuid import uuid4

import boto3
from botocore.exceptions import BotoCoreError, ClientError, NoCredentialsError
from flask import (
    Flask,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template_string,
    request,
    url_for,
)
from werkzeug.utils import secure_filename


DEFAULT_STOCKS = [
    {"symbol": "2330.TW", "name": "台積電", "market": "台股"},
    {"symbol": "2317.TW", "name": "鴻海", "market": "台股"},
    {"symbol": "2454.TW", "name": "聯發科", "market": "台股"},
    {"symbol": "NVDA", "name": "NVIDIA", "market": "美股"},
]

AFTERNOON_WORK_COMPANIES = [
    {"name": "午後客服中心", "work_time": "13:00-21:00", "type": "客服"},
    {"name": "晚班物流站", "work_time": "14:00-22:00", "type": "物流"},
    {"name": "下午門市團隊", "work_time": "15:00-23:00", "type": "零售"},
]

PHOTO_BUCKET = "ckc101-024"
AWS_REGION = "ap-east-2"
S3_ENDPOINT_URL = f"https://s3.{AWS_REGION}.amazonaws.com"
PHOTO_PREFIX = "photos/"
ALLOWED_PHOTO_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "webp"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

INDEX_TEMPLATE = """
<!doctype html>
<html lang="zh-Hant">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>工作儀表板</title>
    <style>
        body {
            margin: 0;
            font-family: Arial, "Microsoft JhengHei", sans-serif;
            color: #1f2937;
            background: #f6f7f9;
        }

        main {
            max-width: 980px;
            margin: 0 auto;
            padding: 32px 20px;
        }

        h1 {
            margin: 0 0 24px;
            font-size: 32px;
        }

        section {
            margin-bottom: 24px;
            padding: 20px;
            border: 1px solid #d8dee8;
            border-radius: 8px;
            background: #ffffff;
        }

        h2 {
            margin: 0 0 16px;
            font-size: 22px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
        }

        th,
        td {
            padding: 12px;
            border-bottom: 1px solid #e5e7eb;
            text-align: left;
        }

        th {
            color: #4b5563;
            font-size: 14px;
        }

        tr:last-child td {
            border-bottom: 0;
        }

        .tag {
            display: inline-block;
            padding: 4px 8px;
            border-radius: 6px;
            background: #edf2f7;
            color: #374151;
            font-size: 13px;
        }

        .actions {
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            margin-top: 16px;
        }

        .button {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-height: 38px;
            padding: 0 14px;
            border: 0;
            border-radius: 6px;
            background: #2563eb;
            color: #ffffff;
            font-weight: 700;
            text-decoration: none;
            cursor: pointer;
            box-shadow: 0 2px 0 #1d4ed8, 0 8px 18px rgba(37, 99, 235, 0.18);
            transition: transform 120ms ease, box-shadow 120ms ease, background 120ms ease, opacity 120ms ease;
            user-select: none;
        }

        .button:hover {
            background: #1d4ed8;
            box-shadow: 0 2px 0 #1e40af, 0 10px 22px rgba(37, 99, 235, 0.22);
        }

        .button:active {
            transform: translateY(1px);
            box-shadow: 0 1px 0 #1e40af, 0 5px 12px rgba(37, 99, 235, 0.18);
        }

        .button:disabled {
            cursor: wait;
            opacity: 0.7;
        }

        .button.secondary {
            background: #4b5563;
            box-shadow: 0 2px 0 #374151, 0 8px 18px rgba(75, 85, 99, 0.16);
        }

        .button.secondary:hover {
            background: #374151;
            box-shadow: 0 2px 0 #1f2937, 0 10px 22px rgba(75, 85, 99, 0.2);
        }

        .button.danger {
            background: #dc2626;
            box-shadow: 0 3px 0 #991b1b, 0 10px 22px rgba(220, 38, 38, 0.22);
        }

        .button.danger:hover {
            background: #b91c1c;
            box-shadow: 0 3px 0 #7f1d1d, 0 12px 26px rgba(220, 38, 38, 0.28);
        }

        .button.danger:active {
            transform: translateY(2px);
            box-shadow: 0 1px 0 #7f1d1d, 0 6px 14px rgba(220, 38, 38, 0.22);
        }

        .stress-panel {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
        }

        .stress-panel p {
            margin: 0;
            color: #4b5563;
        }

        .stress-overlay {
            position: fixed;
            inset: 0;
            z-index: 1000;
            display: none;
            align-items: center;
            justify-content: center;
            background: rgba(31, 41, 55, 0.72);
        }

        .stress-overlay.is-active {
            display: flex;
        }

        .stress-overlay-panel {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 18px;
            padding: 28px;
            color: #ffffff;
            text-align: center;
        }

        .stress-overlay-panel p {
            margin: 0;
            font-size: 18px;
        }
    </style>
</head>
<body>
    <main>
        <h1>工作儀表板</h1>

        <section aria-labelledby="photos-heading">
            <h2 id="photos-heading">照片管理</h2>
            <p>上傳、瀏覽與下載儲存在 AWS S3 的照片。</p>
            <div class="actions">
                <a class="button" href="{{ url_for('photos') }}">管理照片</a>
                <a class="button secondary" href="{{ url_for('api_photos') }}">照片 API</a>
            </div>
        </section>

        <section aria-labelledby="stocks-heading">
            <h2 id="stocks-heading">預設指定股票</h2>
            <table>
                <thead>
                    <tr>
                        <th>股票代號</th>
                        <th>公司名稱</th>
                        <th>市場</th>
                    </tr>
                </thead>
                <tbody>
                    {% for stock in stocks %}
                    <tr>
                        <td>{{ stock.symbol }}</td>
                        <td>{{ stock.name }}</td>
                        <td><span class="tag">{{ stock.market }}</span></td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </section>

        <section aria-labelledby="companies-heading">
            <h2 id="companies-heading">下午上班的公司</h2>
            <table>
                <thead>
                    <tr>
                        <th>公司</th>
                        <th>上班時間</th>
                        <th>類型</th>
                    </tr>
                </thead>
                <tbody>
                    {% for company in companies %}
                    <tr>
                        <td>{{ company.name }}</td>
                        <td>{{ company.work_time }}</td>
                        <td><span class="tag">{{ company.type }}</span></td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </section>

        <section aria-labelledby="stress-heading">
            <div class="stress-panel">
                <div>
                    <h2 id="stress-heading">壓力測試</h2>
                    <p>啟動後會將 CPU 測試負載提升到約 80%。</p>
                </div>
                <button class="button danger js-stress-start" type="button">壓力測試</button>
            </div>
        </section>
    </main>

    <div class="stress-overlay js-stress-overlay" aria-hidden="true">
        <div class="stress-overlay-panel" role="dialog" aria-modal="true" aria-labelledby="stress-active-heading">
            <p id="stress-active-heading">壓力測試執行中</p>
            <button class="button danger js-stress-stop" type="button">解除測試</button>
        </div>
    </div>

    <script>
        const stressStartButton = document.querySelector(".js-stress-start");
        const stressStopButton = document.querySelector(".js-stress-stop");
        const stressOverlay = document.querySelector(".js-stress-overlay");

        function setStressOverlay(active) {
            if (!stressOverlay) {
                return;
            }
            stressOverlay.classList.toggle("is-active", active);
            stressOverlay.setAttribute("aria-hidden", active ? "false" : "true");
        }

        async function postStressAction(url) {
            const response = await fetch(url, {
                method: "POST",
                headers: {"Accept": "application/json"},
            });

            if (!response.ok) {
                throw new Error("Stress test request failed.");
            }

            return response.json();
        }

        if (stressStartButton) {
            stressStartButton.addEventListener("click", async () => {
                stressStartButton.disabled = true;
                try {
                    const result = await postStressAction("{{ url_for('start_stress_test') }}");
                    setStressOverlay(Boolean(result.active));
                } catch (error) {
                    window.alert("壓力測試啟動失敗，請稍後再試。");
                } finally {
                    stressStartButton.disabled = false;
                }
            });
        }

        if (stressStopButton) {
            stressStopButton.addEventListener("click", async () => {
                stressStopButton.disabled = true;
                try {
                    const result = await postStressAction("{{ url_for('stop_stress_test') }}");
                    setStressOverlay(Boolean(result.active));
                } catch (error) {
                    window.alert("解除測試失敗，請稍後再試。");
                } finally {
                    stressStopButton.disabled = false;
                }
            });
        }

        fetch("{{ url_for('stress_test_status') }}", {headers: {"Accept": "application/json"}})
            .then((response) => response.ok ? response.json() : null)
            .then((result) => {
                if (result) {
                    setStressOverlay(Boolean(result.active));
                }
            })
            .catch(() => {});
    </script>
</body>
</html>
"""

PHOTOS_TEMPLATE = """
<!doctype html>
<html lang="zh-Hant">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>照片管理</title>
    <style>
        body {
            margin: 0;
            font-family: Arial, "Microsoft JhengHei", sans-serif;
            color: #1f2937;
            background: #f6f7f9;
        }

        main {
            max-width: 1100px;
            margin: 0 auto;
            padding: 32px 20px;
        }

        header {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            margin-bottom: 24px;
        }

        h1 {
            margin: 0;
            font-size: 32px;
        }

        section {
            margin-bottom: 24px;
            padding: 20px;
            border: 1px solid #d8dee8;
            border-radius: 8px;
            background: #ffffff;
        }

        label {
            display: block;
            margin-bottom: 8px;
            color: #374151;
            font-weight: 700;
        }

        input[type="file"] {
            width: 100%;
            max-width: 520px;
            padding: 10px;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            background: #ffffff;
        }

        .button {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            min-height: 38px;
            padding: 0 16px;
            border: 0;
            border-radius: 6px;
            background: #2563eb;
            color: #ffffff;
            font-weight: 700;
            text-decoration: none;
            cursor: pointer;
            box-shadow: 0 2px 0 #1d4ed8, 0 8px 18px rgba(37, 99, 235, 0.18);
            transition: transform 120ms ease, box-shadow 120ms ease, background 120ms ease, opacity 120ms ease;
            user-select: none;
        }

        .button:hover {
            background: #1d4ed8;
            box-shadow: 0 2px 0 #1e40af, 0 10px 22px rgba(37, 99, 235, 0.22);
        }

        .button:active {
            transform: translateY(1px);
            box-shadow: 0 1px 0 #1e40af, 0 5px 12px rgba(37, 99, 235, 0.18);
        }

        .button:disabled,
        .button[aria-disabled="true"] {
            cursor: not-allowed;
            opacity: 0.55;
            transform: none;
            box-shadow: none;
        }

        .button.secondary {
            background: #4b5563;
            box-shadow: 0 2px 0 #374151, 0 8px 18px rgba(75, 85, 99, 0.16);
        }

        .button.secondary:hover {
            background: #374151;
            box-shadow: 0 2px 0 #1f2937, 0 10px 22px rgba(75, 85, 99, 0.2);
        }

        .button.danger {
            background: #dc2626;
            box-shadow: 0 2px 0 #991b1b, 0 8px 18px rgba(220, 38, 38, 0.16);
        }

        .button.danger:hover {
            background: #b91c1c;
            box-shadow: 0 2px 0 #7f1d1d, 0 10px 22px rgba(220, 38, 38, 0.2);
        }

        .upload-row {
            display: flex;
            flex-wrap: wrap;
            align-items: end;
            gap: 12px;
        }

        .notice {
            margin: 0 0 16px;
            padding: 12px;
            border-radius: 6px;
            background: #ecfdf5;
            color: #065f46;
        }

        .error {
            margin: 0 0 16px;
            padding: 12px;
            border-radius: 6px;
            background: #fef2f2;
            color: #991b1b;
        }

        .photo-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
            gap: 16px;
        }

        .photo-card {
            overflow: hidden;
            border: 1px solid #d8dee8;
            border-radius: 8px;
            background: #ffffff;
        }

        .photo-card img {
            display: block;
            width: 100%;
            aspect-ratio: 4 / 3;
            object-fit: cover;
            background: #e5e7eb;
        }

        .photo-body {
            padding: 12px;
        }

        .filename {
            overflow-wrap: anywhere;
            margin: 0 0 10px;
            font-size: 14px;
            font-weight: 700;
        }

        .meta {
            margin: 0 0 12px;
            color: #6b7280;
            font-size: 13px;
        }

        .card-actions {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }

        .inline-form {
            margin: 0;
        }
    </style>
</head>
<body>
    <main>
        <header>
            <h1>照片管理</h1>
            <a class="button secondary" href="{{ url_for('index') }}">回儀表板</a>
        </header>

        {% set messages = get_flashed_messages(with_categories=true) %}
        {% for category, message in messages %}
            <p class="{{ 'error' if category == 'error' else 'notice' }}">{{ message }}</p>
        {% endfor %}

        {% if error and not messages %}
            <p class="error">{{ error }}</p>
        {% endif %}

        <section aria-labelledby="upload-heading">
            <h2 id="upload-heading">上傳照片</h2>
            <form class="js-upload-form" method="post" action="{{ url_for('upload_photo') }}" enctype="multipart/form-data">
                <div class="upload-row">
                    <div>
                        <label for="photo">選擇照片</label>
                        <input id="photo" name="photo" type="file" accept="image/png,image/jpeg,image/gif,image/webp" required>
                    </div>
                    <button class="button js-upload-button" type="submit" disabled>上傳</button>
                </div>
            </form>
        </section>

        <section aria-labelledby="gallery-heading">
            <h2 id="gallery-heading">照片瀏覽</h2>
            {% if photos %}
                <div class="photo-grid">
                    {% for photo in photos %}
                        <article class="photo-card">
                            <img src="{{ photo.view_url }}" alt="{{ photo.filename }}">
                            <div class="photo-body">
                                <p class="filename">{{ photo.filename }}</p>
                                <p class="meta">{{ photo.size_label }} · {{ photo.last_modified_label }}</p>
                                <div class="card-actions">
                                    <a class="button secondary" href="{{ photo.view_url }}" target="_blank" rel="noopener">瀏覽</a>
                                    <a class="button" href="{{ photo.download_url }}">下載</a>
                                    <form class="inline-form js-delete-form" method="post" action="{{ photo.delete_url }}">
                                        <button class="button danger" type="submit">刪除</button>
                                    </form>
                                </div>
                            </div>
                        </article>
                    {% endfor %}
                </div>
            {% else %}
                <p>目前沒有照片。</p>
            {% endif %}
        </section>
    </main>
    <script>
        const uploadForm = document.querySelector(".js-upload-form");
        const fileInput = document.querySelector("#photo");
        const uploadButton = document.querySelector(".js-upload-button");

        if (fileInput && uploadButton) {
            fileInput.addEventListener("change", () => {
                uploadButton.disabled = !fileInput.files.length;
            });
        }

        if (uploadForm && uploadButton) {
            uploadForm.addEventListener("submit", (event) => {
                if (!fileInput || !fileInput.files.length || uploadButton.disabled) {
                    event.preventDefault();
                    return;
                }

                uploadButton.disabled = true;
                uploadButton.textContent = "上傳中...";
            });
        }

        document.querySelectorAll(".js-delete-form").forEach((form) => {
            form.addEventListener("submit", (event) => {
                const confirmed = window.confirm("確定要刪除這張照片嗎？刪除後無法復原。");
                if (!confirmed) {
                    event.preventDefault();
                    return;
                }

                const button = form.querySelector("button");
                if (button) {
                    button.disabled = true;
                    button.textContent = "刪除中...";
                }
            });
        });
    </script>
</body>
</html>
"""


def create_s3_client(region_name: str, endpoint_url: str | None = None):
    return boto3.client("s3", region_name=region_name, endpoint_url=endpoint_url)


def allowed_photo(filename: str) -> bool:
    suffix = Path(filename).suffix.lower().lstrip(".")
    return suffix in ALLOWED_PHOTO_EXTENSIONS


def photo_key(filename: str) -> str:
    safe_name = secure_filename(filename)
    if not safe_name:
        safe_name = "photo"
    return f"{PHOTO_PREFIX}{uuid4().hex}_{safe_name}"


def public_filename(key: str) -> str:
    name = Path(key).name
    parts = name.split("_", 1)
    return parts[1] if len(parts) == 2 else name


def format_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def format_datetime(value) -> str:
    if not value:
        return "未知時間"
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def get_s3_client():
    return current_app.config["S3_CLIENT"]


def list_photos():
    bucket = current_app.config["S3_BUCKET"]
    client = get_s3_client()
    response = client.list_objects_v2(Bucket=bucket, Prefix=PHOTO_PREFIX)
    objects = response.get("Contents", [])
    photos = []

    oldest_time = datetime.min.replace(tzinfo=timezone.utc)
    for item in sorted(objects, key=lambda x: x.get("LastModified", oldest_time), reverse=True):
        key = item["Key"]
        if key.endswith("/"):
            continue
        photos.append(
            {
                "key": key,
                "filename": public_filename(key),
                "size": item.get("Size", 0),
                "size_label": format_size(item.get("Size", 0)),
                "last_modified": item.get("LastModified"),
                "last_modified_label": format_datetime(item.get("LastModified")),
                "view_url": url_for("view_photo", key=key),
                "download_url": url_for("download_photo", key=key),
                "delete_url": url_for("delete_photo", key=key),
            }
        )

    return photos


def presigned_get_url(key: str, *, download: bool = False) -> str:
    params = {"Bucket": current_app.config["S3_BUCKET"], "Key": key}
    if download:
        params["ResponseContentDisposition"] = f'attachment; filename="{public_filename(key)}"'
    return get_s3_client().generate_presigned_url(
        "get_object",
        Params=params,
        ExpiresIn=current_app.config["S3_PRESIGNED_EXPIRES"],
    )


def s3_error_message(error: Exception) -> str:
    if isinstance(error, NoCredentialsError):
        return "找不到 AWS 認證。請用 IAM Role、AWS_PROFILE 或環境變數提供執行環境認證。"
    if isinstance(error, ClientError):
        code = error.response.get("Error", {}).get("Code", "Unknown")
        return f"S3 操作失敗：{code}"
    if isinstance(error, BotoCoreError):
        return "AWS SDK 連線或設定失敗。"
    return "照片服務暫時無法使用。"


def run_cpu_stress(stop_event, duty_cycle: float, cycle_seconds: float) -> None:
    active_seconds = cycle_seconds * duty_cycle
    idle_seconds = cycle_seconds - active_seconds

    while not stop_event.is_set():
        cycle_started = time.perf_counter()
        while time.perf_counter() - cycle_started < active_seconds:
            if stop_event.is_set():
                return

        if idle_seconds > 0:
            stop_event.wait(idle_seconds)


class StressTestController:
    def __init__(self, worker_count: int, duty_cycle: float = 0.8, cycle_seconds: float = 0.1):
        self.worker_count = max(1, worker_count)
        self.duty_cycle = min(max(duty_cycle, 0.01), 1.0)
        self.cycle_seconds = max(cycle_seconds, 0.01)
        self.stop_event = None
        self.processes = []
        self.lock = Lock()

    def is_active(self) -> bool:
        self.processes = [process for process in self.processes if process.is_alive()]
        return bool(self.processes)

    def start(self) -> dict:
        with self.lock:
            if self.is_active():
                return self.status()

            self.stop_event = Event()
            self.processes = [
                Process(
                    target=run_cpu_stress,
                    args=(self.stop_event, self.duty_cycle, self.cycle_seconds),
                    daemon=True,
                )
                for _ in range(self.worker_count)
            ]

            for process in self.processes:
                process.start()

            return self.status()

    def stop(self) -> dict:
        with self.lock:
            if self.stop_event is not None:
                self.stop_event.set()

            for process in self.processes:
                process.join(timeout=1)
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=1)

            self.processes = []
            self.stop_event = None
            return self.status()

    def status(self) -> dict:
        return {
            "active": self.is_active(),
            "target_cpu_percent": int(self.duty_cycle * 100),
            "workers": len(self.processes),
        }


def create_app() -> Flask:
    region = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or AWS_REGION
    bucket = os.environ.get("AWS_S3_BUCKET") or PHOTO_BUCKET
    endpoint_url = os.environ.get("AWS_S3_ENDPOINT_URL") or S3_ENDPOINT_URL
    stress_workers = int(os.environ.get("STRESS_TEST_WORKERS") or (os.cpu_count() or 1))

    app = Flask(__name__)
    app.config.update(
        AWS_REGION=region,
        S3_BUCKET=bucket,
        S3_ENDPOINT_URL=endpoint_url,
        S3_CLIENT=create_s3_client(region, endpoint_url),
        S3_PRESIGNED_EXPIRES=300,
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES,
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", uuid4().hex),
        STRESS_TEST_CONTROLLER=StressTestController(stress_workers),
    )

    @app.get("/")
    def index():
        return render_template_string(
            INDEX_TEMPLATE,
            stocks=DEFAULT_STOCKS,
            companies=AFTERNOON_WORK_COMPANIES,
        )

    @app.get("/photos")
    def photos():
        error = None
        photo_items = []
        try:
            photo_items = list_photos()
        except (BotoCoreError, ClientError) as exc:
            error = s3_error_message(exc)

        return render_template_string(PHOTOS_TEMPLATE, photos=photo_items, error=error)

    @app.post("/photos")
    def upload_photo():
        uploaded = request.files.get("photo")
        if not uploaded or not uploaded.filename:
            flash("請選擇要上傳的照片。", "error")
            return redirect(url_for("photos"))

        if not allowed_photo(uploaded.filename):
            flash("只允許 JPG、PNG、GIF 或 WEBP 照片。", "error")
            return redirect(url_for("photos"))

        key = photo_key(uploaded.filename)
        try:
            get_s3_client().upload_fileobj(
                uploaded.stream,
                current_app.config["S3_BUCKET"],
                key,
                ExtraArgs={"ContentType": uploaded.mimetype or "application/octet-stream"},
            )
        except (BotoCoreError, ClientError) as exc:
            flash(s3_error_message(exc), "error")
            return redirect(url_for("photos"))

        flash("照片已上傳。", "success")
        return redirect(url_for("photos"))

    @app.get("/photos/<path:key>/view")
    def view_photo(key):
        if not key.startswith(PHOTO_PREFIX):
            abort(404)
        return redirect(presigned_get_url(key))

    @app.get("/photos/<path:key>/download")
    def download_photo(key):
        if not key.startswith(PHOTO_PREFIX):
            abort(404)
        return redirect(presigned_get_url(key, download=True))

    @app.post("/photos/<path:key>/delete")
    def delete_photo(key):
        if not key.startswith(PHOTO_PREFIX):
            abort(404)

        try:
            get_s3_client().delete_object(Bucket=current_app.config["S3_BUCKET"], Key=key)
        except (BotoCoreError, ClientError) as exc:
            flash(s3_error_message(exc), "error")
            return redirect(url_for("photos"))

        flash("照片已刪除。", "success")
        return redirect(url_for("photos"))

    @app.get("/api/photos")
    def api_photos():
        try:
            return jsonify(list_photos())
        except (BotoCoreError, ClientError) as exc:
            return jsonify({"error": s3_error_message(exc)}), 503

    @app.get("/api/stocks")
    def stocks():
        return jsonify(DEFAULT_STOCKS)

    @app.get("/api/afternoon-companies")
    def afternoon_companies():
        return jsonify(AFTERNOON_WORK_COMPANIES)

    @app.get("/api/stress-test/status")
    def stress_test_status():
        return jsonify(current_app.config["STRESS_TEST_CONTROLLER"].status())

    @app.post("/api/stress-test/start")
    def start_stress_test():
        return jsonify(current_app.config["STRESS_TEST_CONTROLLER"].start())

    @app.post("/api/stress-test/stop")
    def stop_stress_test():
        return jsonify(current_app.config["STRESS_TEST_CONTROLLER"].stop())

    @app.get("/health")
    def health():
        return jsonify({"status": "healthy"})

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=29292)
