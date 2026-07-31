import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry

def get_meteo_data(lat, lon, start_date, end_date):
	# Setup the Open-Meteo API client with cache and retry on error
	cache_session = requests_cache.CachedSession('.cache', expire_after = -1)
	retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
	openmeteo = openmeteo_requests.Client(session = retry_session)

	# Make sure all required weather variables are listed here
	# The order of variables in hourly or daily is important to assign them correctly below
	url = "https://archive-api.open-meteo.com/v1/archive"
	params = {
		"latitude": lat,
		"longitude": lon,
		"start_date": start_date,
		"end_date": end_date,
		"daily": ["growing_degree_days_base_0_limit_50", "rain_sum", "temperature_2m_max", "et0_fao_evapotranspiration_sum"],
		"timezone": "America/Denver",
	}
	responses = openmeteo.weather_api(url, params = params)

	for response in responses:
		print(f"\nCoordinates: {response.Latitude()}°N {response.Longitude()}°E")
		print(f"Elevation: {response.Elevation()} m asl")
		print(f"Timezone: {response.Timezone()}{response.TimezoneAbbreviation()}")
		print(f"Timezone difference to GMT+0: {response.UtcOffsetSeconds()}s")
		
		# Process daily data. The order of variables needs to be the same as requested.
		daily = response.Daily()
		daily_gdd = daily.Variables(0).ValuesAsNumpy()
		daily_rain_sum = daily.Variables(1).ValuesAsNumpy()
		daily_temperature_2m_max = daily.Variables(2).ValuesAsNumpy()
		daily_et0 = daily.Variables(3).ValuesAsNumpy()
		
		daily_data = {"date": pd.date_range(
			start = pd.to_datetime(daily.Time() + response.UtcOffsetSeconds(), unit = "s", utc = True),
			end =  pd.to_datetime(daily.TimeEnd() + response.UtcOffsetSeconds(), unit = "s", utc = True),
			freq = pd.Timedelta(seconds = daily.Interval()),
			inclusive = "left"
		)}
		
		daily_data["growing_degree_days_base_0_limit_50"] = daily_gdd
		daily_data["rain_sum"] = daily_rain_sum
		daily_data["temperature_2m_max"] = daily_temperature_2m_max
		daily_data["et0_fao_evapotranspiration_sum"] = daily_et0
		
		daily_dataframe = pd.DataFrame(data = daily_data)
		print("\nDaily data\n", daily_dataframe)
		
	return(daily_dataframe)

	