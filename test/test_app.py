from src.app import create_app


def test_index_returns_ok_status():
    app = create_app()

    with app.test_client() as client:
        response = client.get("/")

    assert response.status_code == 200
    page = response.get_data(as_text=True)
    assert "預設指定股票" in page
    assert "下午上班的公司" in page
    assert "2330.TW" in page
    assert "午後客服中心" in page


def test_stocks_api_returns_default_stocks():
    app = create_app()

    with app.test_client() as client:
        response = client.get("/api/stocks")

    assert response.status_code == 200
    assert response.get_json()[0] == {
        "symbol": "2330.TW",
        "name": "台積電",
        "market": "台股",
    }


def test_afternoon_companies_api_returns_default_companies():
    app = create_app()

    with app.test_client() as client:
        response = client.get("/api/afternoon-companies")

    assert response.status_code == 200
    assert response.get_json()[0] == {
        "name": "午後客服中心",
        "work_time": "13:00-21:00",
        "type": "客服",
    }


def test_health_returns_healthy_status():
    app = create_app()

    with app.test_client() as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}
