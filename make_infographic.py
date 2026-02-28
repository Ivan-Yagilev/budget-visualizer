import json
from pathlib import Path
from datetime import datetime
from dateutil.relativedelta import relativedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from jinja2 import Template


def generate_budget_report(data: dict):
    # --------- Даты ---------
    date_str = data["date"]  # ожидается формат "MM.YYYY"
    month, year = map(int, date_str.split('.'))
    
    target_date = datetime(year, month, 1)
    
    # Рассчитываем количество дней в целевом месяце
    days_in_month = (
        target_date.replace(day=1)
        + relativedelta(months=1)
        - relativedelta(days=1)
    ).day

    # --------- Данные ---------
    income = data["income"]
    invested = data["invested"]
    expenses = data["expenses"]
    comment = data.get("comments", "")
    period = data.get("date", "")

    total_expenses = sum(expenses.values())
    savings_percent = invested / income * 100
    available_after_savings = income - invested

    avg_per_day_actual = total_expenses / days_in_month

    # --------- Pie chart: расходы ---------
    pie = go.Pie(
        labels=list(expenses.keys()),
        values=list(expenses.values()),
        hole=0.45,
        name="Расходы",
        hovertemplate="%{label}<br>%{value:,.0f} ₽<br>%{percent}",
        showlegend=True,
    )

    # --------- Bar chart: доходы / инвестиции / расходы ---------
    bars = go.Bar(
        x=["Доход", "Инвестиции", "Расходы"],
        y=[income, invested, total_expenses],
        text=[f"{income:,.0f}", f"{invested:,.0f}", f"{total_expenses:,.0f}"],
        textposition="auto",
        name="Деньги",
        showlegend=False,
    )

    # --------- Subplots (БЕЗ дневного графика) ---------
    fig = make_subplots(
        rows=1,
        cols=2,
        specs=[[{"type": "domain"}, {"type": "xy"}]],
        subplot_titles=(
            "Структура расходов",
            "Доходы и расходы",
        ),
    )

    fig.add_trace(pie, 1, 1)
    fig.add_trace(bars, 1, 2)

    fig.update_layout(
        template="plotly_dark",
        height=520,
        margin=dict(t=80, l=40, r=40, b=40),
        title=dict(
            text=f"Бюджет — {period}",
            x=0.5,
            xanchor="center",
        ),
        legend=dict(
            orientation="v",
            x=1.05,
            y=0.5,
        ),
    )

    chart_html = fig.to_html(
        full_html=False,
        include_plotlyjs="cdn",
    )
        # --------- График накоплений во времени ---------
    invest_path = Path("invest.json")
    if invest_path.exists():
        with open(invest_path, encoding="utf-8") as f:
            invest_data = json.load(f)

        # Сортировка по дате
        sorted_items = sorted(
            invest_data.items(),
            key=lambda x: datetime.strptime(x[0], "%m.%y")
        )

        invest_dates = [
            datetime.strptime(k, "%m.%y") for k, _ in sorted_items
        ]
        invest_values = [v for _, v in sorted_items]
        
        # Расчёт прироста к предыдущему месяцу
        deltas = [0]
        for i in range(1, len(invest_values)):
            deltas.append(invest_values[i] - invest_values[i - 1])
        
        invest_fig = go.Figure()

        invest_fig.add_trace(
            go.Scatter(
                x=invest_dates,
                y=invest_values,
                mode="lines+markers+text",
                line=dict(width=3),
                marker=dict(
                    size=9,
                    color=[
                        "#2ecc71" if d >= 0 else "#e74c3c"
                        for d in deltas
                    ],
                ),
                text=[
                    f"+{d:,.0f}" if d > 0 else
                    f"{d:,.0f}" if d < 0 else ""
                    for d in deltas
                ],
                textposition=[
                    "middle left" if i == len(deltas) - 1 else "top center"
                    for i in range(len(deltas))
                ],
                fill="tozeroy",
                customdata=deltas,
                hovertemplate=(
                    "%{x|%m.%Y}<br>"
                    "Капитал: %{y:,.0f} ₽<br>"
                    "Прирост: %{customdata:+,.0f} ₽"
                    "<extra></extra>"
                ),
                name="Накопления",
            )
        )

        invest_fig.update_layout(
            template="plotly_dark",
            height=420,
            margin=dict(t=60, l=40, r=40, b=40),
            title=dict(
                text="Рост накоплений",
                x=0.5,
                xanchor="center",
            ),
            xaxis=dict(
                title="Месяц",
                tickformat="%m.%Y",
            ),
            yaxis=dict(
                title="Сумма (₽)",
                separatethousands=True,
            ),
            hovermode="x unified",
        )

        invest_chart_html = invest_fig.to_html(
            full_html=False,
            include_plotlyjs=False,
        )
    else:
        invest_chart_html = ""
    # --------- HTML ---------
    template = Template("""
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Бюджет {{ period }}</title>
    <style>
        body {
            font-family: Inter, Arial, sans-serif;
            background: #0f1117;
            color: #e6e6eb;
            margin: 0;
            padding: 40px;
        }

        h1 {
            margin-bottom: 24px;
        }

        .cards {
            display: grid;
            grid-template-columns: repeat(5, 1fr);
            gap: 20px;
            margin-bottom: 40px;
        }

        .card {
            background: #161a23;
            padding: 20px;
            border-radius: 14px;
            box-shadow: 0 6px 20px rgba(0,0,0,.25);
        }

        .card h3 {
            margin: 0;
            font-size: 13px;
            font-weight: 500;
            color: #9aa4bf;
        }

        .card p {
            margin: 10px 0 0;
            font-size: 22px;
            font-weight: 600;
        }

        .chart {
            margin-bottom: 40px;
        }

        .comment {
            margin-top: 20px;
            padding: 20px;
            background: #161a23;
            border-left: 4px solid #4cc9f0;
            border-radius: 10px;
            line-height: 1.6;
            color: #d7defc;
        }
    </style>
</head>
<body>

<h1>Финансовый отчёт — {{ period }}</h1>

<div class="cards">
    <div class="card">
        <h3>Доход</h3>
        <p>{{ income }} ₽</p>
    </div>
    <div class="card">
        <h3>Инвестиции</h3>
        <p>{{ invested }} ₽ ({{ savings_percent }}%)</p>
    </div>
    <div class="card">
        <h3>Доступно после сбережений</h3>
        <p>{{ available }} ₽</p>
    </div>
    <div class="card">
        <h3>Расходы</h3>
        <p>{{ expenses }} ₽</p>
    </div>
    <div class="card">
        <h3>Средние траты в день</h3>
        <p>{{ avg_day }} ₽</p>
    </div>
</div>

<div class="chart">
    {{ chart|safe }}
</div>

{% if invest_chart %}
<div class="chart">
    {{ invest_chart|safe }}
</div>
{% endif %}

{% if comment %}
<div class="comment">
    <strong>Комментарий месяца</strong><br>
    {{ comment }}
</div>
{% endif %}

</body>
</html>
""")

    html = template.render(
        period=period,
        income=f"{income:,.0f}",
        invested=f"{invested:,.0f}",
        savings_percent=f"{savings_percent:.1f}",
        available=f"{available_after_savings:,.0f}",
        expenses=f"{total_expenses:,.0f}",
        avg_day=f"{avg_per_day_actual:,.0f}",
        chart=chart_html,
        invest_chart=invest_chart_html,
        comment=comment,
    )

    # --------- Save ---------
    output_dir = Path(f"./report/{year}")
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = output_dir / f"budget-{year}-{month:02d}.html"

    filename.write_text(html, encoding="utf-8")
    print(f"Отчёт сохранён: {filename}")


# --------- Пример использования ---------
if __name__ == "__main__":
    with open("expenses.json", encoding="utf-8") as f:
        data = json.load(f)

    generate_budget_report(data)
