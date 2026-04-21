from flask import Flask, render_template, request, flash
import requests
import pygal
import csv

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
API_KEY = "H0XQD306IFOZECWX"
BASE_URL = "https://www.alphavantage.co/query"

TIME_SERIES_CONFIG = {
    "TIME_SERIES_INTRADAY": {
        "output_key": "Time Series (60min)",
        "interval": "60min"
    },
    "TIME_SERIES_DAILY": {
        "output_key": "Time Series (Daily)"
    },
    "TIME_SERIES_WEEKLY": {
        "output_key": "Weekly Time Series"
    },
    "TIME_SERIES_MONTHLY": {
        "output_key": "Monthly Time Series"
    }
}

def get_stock_symbols():
    symbols = []
    with open('stocks.csv') as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            symbols.append(row)
    
    return symbols

def get_stock_data(symbol, time_series, start_date, end_date):
    config = TIME_SERIES_CONFIG.get(time_series)

    if not config:
        raise ValueError("Invalid time series selected.")
    
    params = {
        "function": time_series,
        "symbol": symbol.upper(),
        "apikey": API_KEY,
        "outputsize": "full"
    }

    if "interval" in config:
        params["interval"] = config["interval"]

    response = requests.get(BASE_URL, params=params, timeout=30)
    response.raise_for_status()
    data = response.json()

    if "Note" in data:
        raise ValueError("Alpha Vantage API limit reached. Please wait about a minute and try again.")
    if "Error Message" in data or "Information" in data:
        return []

    output_key = config["output_key"]
    if output_key not in data:
        return []
    
    filtered_data = []

    for date_string, values in data[output_key].items():
        compare_date = date_string.split(" ")[0]

        if start_date <= compare_date <= end_date:
            filtered_data.append({
                "date": date_string,
                "open": float(values["1. open"]),
                "high": float(values["2. high"]),
                "low": float(values["3. low"]),
                "close": float(values["4. close"])
            })

    filtered_data.sort(key=lambda item: item["date"])
    return filtered_data


def create_stock_chart(stock_data, symbol, chart_type, start_date, end_date):
    if chart_type == "bar":
        chart = pygal.Bar(
            x_label_rotation=35,
            height=500,
            show_legend=True,
            show_minor_x_labels=False
        )
    else:
        chart = pygal.Line(
            x_label_rotation=35,
            height=500,
            show_legend=True,
            show_dots=True
        )

    chart.title = f"Stock Data for {symbol}: {start_date} to {end_date}"
    chart.x_labels = [item["date"] for item in stock_data]

    chart.add("Open", [item["open"] for item in stock_data])
    chart.add("High", [item["high"] for item in stock_data])
    chart.add("Low", [item["low"] for item in stock_data])
    chart.add("Close", [item["close"] for item in stock_data])

    return chart.render_data_uri()

@app.route('/', methods=['GET', 'POST'])
def index():
    symbols = get_stock_symbols()
    chart = None
    has_error = False
     
    if request.method == "POST":
        symbol = request.form.get('symbol')
        chart_type = request.form.get('chart_type')
        time_series = request.form.get('time_series')
        start_date = request.form.get('start_date')
        end_date = request.form.get('end_date')

        if not symbol:
            flash('Symbol is required.', 'error')
            has_error = True
        if not chart_type:
            flash('Chart type is required.', 'error')
            has_error = True
        if not time_series:
            flash('Time series is required.', 'error')
            has_error = True
        if not start_date:
            flash('Start date is required.', 'error')
            has_error = True
        if not end_date:
            flash('End date is required.', 'error')
            has_error = True
        if end_date < start_date:
            flash('End date must be after start date.', 'error')
            has_error = True

        if not has_error:
            try:
                stock_data = get_stock_data(symbol, time_series, start_date, end_date)

                if not stock_data:
                    flash("No data found for the selected stock and date range.", "error")
                else:
                    chart = create_stock_chart(
                        stock_data,
                        symbol,
                        chart_type,
                        start_date,
                        end_date
                    )

            except requests.exceptions.RequestException:
                flash("Could not connect to the stock data service.", "error")
            except ValueError as err:
                flash(str(err), "error")

    return render_template('index.html', symbols=symbols, chart=chart)

if __name__ == '__main__':
    app.run(host="0.0.0.0")