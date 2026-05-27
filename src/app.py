from flask import Flask, jsonify, render_template_string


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
    </style>
</head>
<body>
    <main>
        <h1>工作儀表板</h1>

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
    </main>
</body>
</html>
"""


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        return render_template_string(
            INDEX_TEMPLATE,
            stocks=DEFAULT_STOCKS,
            companies=AFTERNOON_WORK_COMPANIES,
        )

    @app.get("/api/stocks")
    def stocks():
        return jsonify(DEFAULT_STOCKS)

    @app.get("/api/afternoon-companies")
    def afternoon_companies():
        return jsonify(AFTERNOON_WORK_COMPANIES)

    @app.get("/health")
    def health():
        return jsonify({"status": "healthy"})

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=29292)
