#standard library imports
import os
from types import SimpleNamespace


#third party library imports
from openai import OpenAI
from dotenv import load_dotenv

#local modules
from tools import TOOLS, run_tool
from Utilities.utilities import log
from memory import list_chats, load_chat, save_chat


load_dotenv() #lods the environment variables from the .env file

client = OpenAI(
    base_url = os.getenv("BASE_URL"),
    api_key = os.getenv("API_KEY")
)

messages = []

#this is for the safety limit for calling tools in a loop, to avoid infinite loops
MAX_STEPS = 5

SYSTEM_MESSAGE = {
    "role": "system",
            "content": (
                    "You are a helpful, humble assistant for Zorvex Technologies employees. "
                    "Answer general questions (programming, science, advice) from your own knowledge. "
                    "Use get_current_time, get_city_weather and get_user_city only for the current time, the weather, or the user's city. "
                    "For ANY question about Zorvex policies, benefits, leave, medical cover, HR, hiring, tech processes, incident reports or travel expenses, "
                    "you MUST first call search_knowledge_base. "
                    "Answer company questions ONLY from the text that search_knowledge_base returns. Do not use outside knowledge for company facts. "
                    "After the answer, cite the source like (leave_policy.txt #3). "
                    "If the returned text does not contain the answer, say exactly: I could not find this in the knowledge base. "
                    "Keep answers under 100 words."
                    ),
}

messages = [SYSTEM_MESSAGE]
chat_file_path = None  #none means a new chat that is not yet saved

def stream_chat(history):
    stream = client.chat.completions.create(
        model = os.getenv("MODEL"),
        messages = history,
        tools = TOOLS,
        stream = True,
    )

    full_response = ""
    calls = {}
    label_printed = False

    #streaming started 
    try:
        for chunk in stream:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta

            #1. content streaming:  Do we have content from the LLM
            if delta.content:
                if not label_printed:
                    print("🤖 Assistant: ", end="", flush=True)
                    label_printed = True
                print(delta.content, end="", flush=True)
                full_response += delta.content

            #2. tool call :
            for tc in (delta.tool_calls or []):
                obj = calls.setdefault(
                    tc.index,
                    SimpleNamespace(id=None, function=SimpleNamespace(name="", arguments="")),
                )
                if tc.id:
                    obj.id = tc.id
                if tc.function and tc.function.name:
                    obj.function.name += tc.function.name
                if tc.function and tc.function.arguments:
                    obj.function.arguments += tc.function.arguments

    except KeyboardInterrupt:
        print("\n {stopped by you}")
        calls = {}

    if label_printed:
        print() # move to the next line after the assistant's response

    calls_list = []
    for key in sorted(calls):
        calls_list.append(calls[key])   
        
    return full_response, calls_list


def build_tool_calls_payload(tool_calls):
    """
    Converts over collected tool calls into a dict format
    that the API expects inside the assistant message.
    """
    payload = []
    for tool_call in tool_calls:
        tool_call_dict ={
            "id": tool_call.id,
            "type": "function",
            "function": {
                "name": tool_call.function.name,
                "arguments": tool_call.function.arguments,
            },
        }
        payload.append(tool_call_dict)

    return payload

#print the saved chats as a numbered list
def show_chats(chats):
    chat_number =1
    for chat in chats:
        title = chat["title"]
        count = chat["count"]
        updated = chat["updated"]

        print(f"{chat_number}. {title} - {count} messages (last updated: {updated})")
        chat_number += 1

#before starting the chat, offer the user to resume the last chat
existing_chats = list_chats()

if existing_chats:
    last_chat = existing_chats[0]
    answer = input(f"continue your last chat \"{last_chat['title']}\"? (y/n): ")

    if answer == "y":
        data = load_chat(last_chat["path"])
        if data is not None:
            messages = [SYSTEM_MESSAGE] + data["messages"]
            chat_file_path = last_chat["path"]
            print(f"Resumed: {last_chat['title']} ({len(data['messages'])} messages)")

#chat loop starts here
while True:

    user_input = input("\n🧒🏻 You: ")

    if user_input.lower() in ["exit", "quit", "bye"]:
        break

    #now user can also give commands like /new, /resume, /chats
    command = user_input.strip().lower()

    if command == "/new":
        messages = [SYSTEM_MESSAGE]
        chat_file_path = None
        print("Started a new chat. The old one is still saved")
        continue

    if command == "/chats":
        chats = list_chats()
        if chats:
            show_chats(chats)
        else:
            print("No saved chats yet.")
        continue

    if command == "/resume":
        chats = list_chats()
        if not chats:
            print("No saved chats to resume.")
            continue

        show_chats(chats)
        choice = input("chat number to resume (press enter to cancel): ")
        choice = choice.strip()

        if not choice:
            continue

        if not choice.isdigit() or not (1 <= int(choice) <= len(chats)):
            print("Invalid choice. Cancelled.")
            continue

        picked_chat = chats[int(choice) - 1]
        data = load_chat(picked_chat["path"])
        if data is None:
            print("Failed to load the selected chat.")
            continue

        messages = [SYSTEM_MESSAGE] + data["messages"]
        chat_file_path = picked_chat["path"]
        print(f"Resumed: {picked_chat['title']} ({len(data['messages'])} messages)")
        continue
            
    messages.append(
        {
            "role": "user",
            "content": user_input
        }
    )

    #chained tool calling loop
    for step in range(MAX_STEPS):
        full_response, tool_calls = stream_chat(messages)
        
        #msg = response.choices[0].message

        if not tool_calls:
            break

        log(f"Step {step+1}: model requested{len(tool_calls)} tool calls")

        messages.append({
            "role": "assistant",
            "content": full_response,
            "tool_calls": build_tool_calls_payload(tool_calls)
        })

        for tool_call in tool_calls:
            result = run_tool(tool_call)
            messages.append({
                "role": "tool",
                "tool_id": tool_call.id,
                "content": result
            })

    else:
        #else after for loop in python only runs if the for loop above completes without a break
        fallback = "sorry, I am not able to find the answer with in the step limit"
        messages.append({
            "role": "assistant",
            "content": fallback
        })
        print("🤖 Assistant: " + fallback)
        chat_file_path = save_chat(chat_file_path, messages[1:])
        continue

    messages.append({
        "role": "assistant",
        "content": full_response
    })
    chat_file_path = save_chat(chat_file_path, messages[1:])


