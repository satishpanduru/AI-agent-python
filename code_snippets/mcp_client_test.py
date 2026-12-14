import asyncio
from pathlib import Path
from fastmcp import Client

# SERVER_FILE = "mcp_servers/weatherServer.py"
# SAMPLE_INPUTS = {"get_city_weather": {"city": "chennai"}}

SERVER_FILE = "mcp_servers/knowledgeBase/knowledgeBaseServer.py"
SAMPLE_INPUTS = {"search_knowledge_base": {"query": "how many days are given for maternity leave in our organisation?"}}   

def result_to_text(result):
    parts = []
    for item in result.content:
        if item.type == "text":
            parts.append(item.text)

    return "\n".join(parts).strip()


async def main():
    async with Client(SERVER_FILE) as client:
        tools = await client.list_tools()
        print(f"{SERVER_FILE} has {len(tools)} tool(s)\n")

        for tool in tools:
            print("Tool       :", tool.name)
            print("Description:", tool.description)
            print("Input      :", tool.input_schema)

            results = await client.call_tool(tool.name, SAMPLE_INPUTS.get(tool.name, {}))
            print("Result     :", result_to_text(results))
            print()


asyncio.run(main())