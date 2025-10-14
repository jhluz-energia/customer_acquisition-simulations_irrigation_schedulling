import requests
from datetime import date, datetime, timedelta
from typing import List, Optional

def get_prices_ren_retry(day: Optional[date] = None, max_retries: int = 5) -> List[float]:
    """
    Retrieves electricity prices for a specific day or tomorrow (if after 5 PM), with retry logic for API failures.
    Args:
        day (Optional[date]): The target date for which to retrieve prices.
        max_retries (int): Number of times to retry the API call on failure.
    Returns:
        List[float]: A list of 24 prices (one for each hour of the day).
    """
    now = datetime.now()
    if day is None:
        target_date = date.today() if now.hour < 17 else date.today() + timedelta(days=1)
    else:
        target_date = day

    endpoint = f"https://servicebus.ren.pt/datahubapi/electricity/ElectricityMarketPricesDaily?culture=en-US&date={day}"

    for attempt in range(max_retries):
        try:
            response = requests.get(endpoint)
            response.raise_for_status()
            data = response.json()

            included_data = data.get("series", [])
            if not included_data:
                raise ValueError("Unexpected API response: 'series' key is missing or empty.")

            data = included_data[0].get("data", {})
            if not data:
                raise ValueError("Unexpected API response: 'data' key is missing or empty.")

            prices = data
            #if len(prices) != 24:
            #    raise ValueError("Unexpected number of price entries in the response.")

            return prices
        except (requests.RequestException, ValueError) as e:
            print(f"Attempt {attempt+1} - Error retrieving prices for {target_date}: {e}")
            if attempt == max_retries - 1:
                print(f"Failed to get prices for {target_date} after {max_retries} attempts.")
                return []



def get_real_price(day: Optional[date] = None) -> List[float]:
    """
    Retrieves electricity prices for a specific day or tomorrow (if after 5 PM).
    
    Args:
        day (Optional[date]): The target date for which to retrieve prices.
                              If None, uses today's date or tomorrow if called after 5 PM.
    
    Returns:
        List[float]: A list of 24 prices (one for each hour of the day).
    """
    now = datetime.now()
    
    # Determine the target date
    if day is None:
        target_date = date.today() if now.hour < 17 else date.today() + timedelta(days=1)
    else:
        target_date = day

    # Time structure for REE API
    dt_string_start = f"{target_date}T00:00"
    dt_string_end = f"{target_date}T23:00"

    # API endpoint and parameters
    endpoint = "https://apidatos.ree.es"
    get_archives = "/en/datos/mercados/precios-mercados-tiempo-real"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    params = {
        "start_date": dt_string_start,
        "end_date": dt_string_end,
        "time_trunc": "hour",
    }

    try:
        # API call
        response = requests.get(endpoint + get_archives, headers=headers, params=params)
        response.raise_for_status()  # Raise an error for bad HTTP status codes
        data = response.json()
        
        # Parse the JSON response
        included_data = data.get("included", [])
        if not included_data:
            raise ValueError("Unexpected API response: 'included' key is missing or empty.")

        values = included_data[0].get("attributes", {}).get("values", [])
        if not values:
            raise ValueError("Unexpected API response: 'values' key is missing or empty.")
        
        # Extract prices
        prices = [value["value"] for value in values]
        if len(prices) != 24:
            raise ValueError("Unexpected number of price entries in the response.")
        
        return prices

    except (requests.RequestException, ValueError) as e:
        print(f"Error retrieving prices for {target_date}: {e}")
        return []
    
def find_cheapest_hours(prices, n):
    
    """
    Function retrieves day-ahead prices for electricity if called after 5PM
    Before 5PM it retrieves today's electricity prices
    """
    
    # Find the indices of the 6 smallest values
    lowest_indices = sorted(range(len(prices)), key=lambda i: prices[i])[:n]

    # Create the result list
    cheapest_indexes = [1 if i in lowest_indices else 0 for i in range(len(prices))]

    # return array with 24 entries with price for each hour of the day
    return cheapest_indexes

def get_prices_ren(day: Optional[date] = None) -> List[float]:
    """
    Retrieves electricity prices for a specific day or tomorrow (if after 5 PM).
    
    Args:
        day (Optional[date]): The target date for which to retrieve prices.
                              If None, uses today's date or tomorrow if called after 5 PM.
    
    Returns:
        List[float]: A list of 24 prices (one for each hour of the day).
    """
    now = datetime.now()
    
    # Determine the target date
    if day is None:
        target_date = date.today() if now.hour < 17 else date.today() + timedelta(days=1)
    else:
        target_date = day

    # API endpoint and parameters
    endpoint = f"https://servicebus.ren.pt/datahubapi/electricity/ElectricityMarketPricesDaily?culture=en-US&date={day}"

    try:
        # API call
        response = requests.get(endpoint)
        response.raise_for_status()  # Raise an error for bad HTTP status codes
        data = response.json()

        # Parse the JSON response
        included_data = data.get("series", [])
        if not included_data:
            raise ValueError("Unexpected API response: 'series' key is missing or empty.")

        # 0 for Portugal, 1 for Spain
        data = included_data[0].get("data", {})
        if not data:
            raise ValueError("Unexpected API response: 'data' key is missing or empty.")
        
        # Extract prices
        prices = data
        if len(prices) != 24:
            raise ValueError("Unexpected number of price entries in the response.")
        
        return prices

    except (requests.RequestException, ValueError) as e:
        print(f"Error retrieving prices for {target_date}: {e}")
        return []