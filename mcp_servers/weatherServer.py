import requests
from fastmcp import FastMCP

mcp = FastMCP("Weather Server")


@mcp.tool()
def get_city_weather(city):
    """return the current weather for a given city"""
    url = f"https://wttr.in/{city}?format=3"
    response = requests.get(url)
    response.raise_for_status() #it will raise HTTPError if something goes wrong
    return response.text 


mcp.run(show_banner=False)