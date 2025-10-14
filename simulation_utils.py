import numpy as np
from datetime import datetime
import csv
import os
import matplotlib.pyplot as plt
from io import StringIO
import requests
import pandas as pd

from utils import find_intervals
from energy_markets import get_prices_ren, find_cheapest_hours

month_days_dict = {1: 31, 
                   2: 28, 
                   3: 31, 
                   4: 30, 
                   5: 31, 
                   6: 30,
                   7: 31, 
                   8: 31, 
                   9: 30, 
                   10: 31, 
                   11: 30, 
                   12: 31}

def write_list_to_csv_row(lst, filename):
    """
    Writes a list as a row to a CSV file. Creates the file if it does not exist.
    Args:
        lst (list): List of values to write as a row.
        filename (str): Path to the CSV file.
    """
    file_exists = os.path.isfile(filename)
    with open(filename, mode='a', newline='') as csvfile:
        writer = csv.writer(csvfile)
        if not file_exists:
            writer.writerow(['date', 'irrigation_hours', 'message_count', 'daily_cost'])
        writer.writerow(lst)

def simulate_month(month, year, irrigation_hours_per_day, sytem_power_MWh):
    count_messages = 0
    days_in_month = month_days_dict[month]
    bill_month = 0

    print("Simulating month:", month, "Year:", year)

    for day in range(days_in_month):
        date = datetime(year, month, day+1).date()

        # Fail loop for get_prices_ren
        max_retries = 5
        for attempt in range(max_retries):
            try:
                prices = get_prices_ren(date)  # Get prices for the day
                break
            except Exception as e:
                print(f"Attempt {attempt+1} failed for get_prices_ren({date}): {e}")
                if attempt == max_retries - 1:
                    print(f"Failed to get prices for {date} after {max_retries} attempts. Skipping day.")
                    prices = [0]*24  # fallback: zero prices
        cheapest_hours = find_cheapest_hours(prices, irrigation_hours_per_day)
        irrigation_hours = find_intervals(cheapest_hours)

        count_messages += len(irrigation_hours) * 2

        prices_array = np.array(prices)
        activated_power_array = np.array(cheapest_hours) * sytem_power_MWh / 1000

        # Calculate the electricity bill
        dot_product = np.dot(prices_array, activated_power_array)
        bill_month += dot_product
        write_list_to_csv_row([date, irrigation_hours, len(irrigation_hours) * 2, dot_product], f'simulations/{month}_{year}simulation.csv')
    
    write_list_to_csv_row(["", "", count_messages, float(bill_month)], f'simulations/{month}_{year}simulation.csv')
    return count_messages, float(bill_month)

def fetch_pvgis_data(params):
    base_url = "https://re.jrc.ec.europa.eu/api/v5_3/seriescalc"

    print("Requesting PVGIS data... this may take a few seconds.")
    resp = requests.get(base_url, params=params, timeout=120)

    if resp.status_code != 200:
        raise SystemExit(f"PVGIS request failed: HTTP {resp.status_code}\n{resp.text[:400]}")

    # PVGIS returns a CSV text. Load with pandas
    csv_text = resp.text

    # Get all lines after (and including) the header row
    data_lines = csv_text.split("\r\n")[csv_text.split("\r\n").index([line for line in csv_text.split("\r\n") if line.startswith("time")][0]):]
    # Find the index where "P: PV system power (W)" starts and truncate data_lines
    stop_index = next((i for i, line in enumerate(data_lines) if "P: PV system power (W)" in line), len(data_lines))
    data_lines = data_lines[:stop_index]

    # Convert data_lines to DataFrame using StringIO
    csv_data = StringIO("\n".join(data_lines))
    df = pd.read_csv(csv_data)

    # Parse 'time' to datetime (PVGIS format = YYYYMMDD:HHMM, in UTC)
    df['time'] = pd.to_datetime(df['time'], format='%Y%m%d:%H%M', utc=True)
    df['time'] = df['time'].dt.floor('H')
    df['time'] = df['time'].dt.tz_convert("Europe/Lisbon")

    # Remove metadata rows (those with NaN values)
    df = df.dropna()

    if df.empty:
        raise SystemExit("No data available for the specified parameters.")
    elif len(df) < 8760:  # less than ~1 month of hourly data
        print(f"Warning: Less than 8760 hours of data retrieved ({len(df)} retrieved)")
    else:
        return df