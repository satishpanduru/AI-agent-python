from datetime import datetime
from mcp_servers.knowledgeBase.rag import search
import requests
import json
from Utilities.utilities import log

def get_current_time():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_city_weather(city):
    url = f"https://wttr.in/{city}?format=3"
    response = requests.get(url)
    response.raise_for_status() #it will raise HTTPError if something goes wrong
    return response.text 

def get_user_city():
    return "bangalore"

def search_knowledge_base(query):
    results = search(query,top_k =2)
    log(f"📚 knowledge base search: {query}")
    for r in results:
        log(f"  {r['score']:.2f} - {r['source']} - #{r['chunk_id']}")

    blocks=[]
    for r in results:
        sourceFileName = r['source']
        chunkId        = r['chunk_id']
        chunkText      = r['text']

        header = f"[Source: {sourceFileName} #{chunkId}]"
        block  = f"{header}\n{chunkText}"
        blocks.append(block)

    return "\n\n".join(blocks)

#TOOLS = [{}, {}, {}]

TOOLS = [
    {
        "type": "function",
        "function": {
            "name" : "get_current_time",
            "description" : "Get the current date and time as a formated string",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        },
    },
    {
        "type": "function",
        "function": {
            "name" : "get_city_weather",
            "description" : "return the current weather for a given city",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "The name of the city to get the weather for"
                    },
                },
                "required": ["city"]
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name" : "get_user_city",
            "description" : "return the city where the user lives, use this when the user says 'my city'",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge_base",
            "description": "search the Zorvex technologies company knowledge base: leave, medical, HR, hiring, incident, tech"
                           "reports and travel expense policies. use it for any question about company policies and documents."
                           "return the most relevent passages with source.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The user's query, rewirtten as short, self contained search query",
                    },
                },
                "required": ["query"]
            }      
        }
    }
]

FUNCTION_NAME_TO_FUNCTION_MAP = {
    "get_current_time": get_current_time,
    "get_city_weather" : get_city_weather,
    "get_user_city" : get_user_city,
    "search_knowledge_base" : search_knowledge_base
}

def run_tool(tool_call):
    func_name = tool_call.function.name
    func_args = {}

    try:
        func_args = json.loads( tool_call.function.arguments or "{}")
        log(f"🔧 {func_name}({func_args})")
        fun = FUNCTION_NAME_TO_FUNCTION_MAP[func_name]
        result = fun(**func_args)
    except Exception as e:
        result = f"Error calling tool {func_name}: {str(e)}"
        log(result)
    
    log(f"   ⮑ {result}")
    return str(result)