import asyncio #asyncronous programming library
import json #to convert between python dictionaries and json format
from mcp import ClientSession, StdioServerParameters #manage communication between python program
#and mcp server, defines how the mcp server process should ne launched
from mcp.client.stdio import stdio_client #function responsible for establishing a communication
#with the mcp server
from openai import OpenAI #create a class to communicate with the api
import os

tools = {"search", "scrape", "deep_research"}
system_prompt = (
    "You are a research agent. Use tools to gather evidence, then answer. "
    "RULES: "
    "(1) Base factual answers only on tool results. "
    "(2) For software packages, prioritize PyPI and GitHub. "
    "(3) For protocols, prioritize official specifications and documentation. "
    "(4) Cite source URLs. "
    "(5) Avoid redundant searches and repeated scraping. "
    "(6) For simple factual questions, one reliable official source "
    "is sufficient if it contains the requested information. "
    "(7) If information cannot be verified, acknowledge that limitation "
    "instead of repeatedly searching or inventing facts. "
    "(8) Stop calling tools once the requested information is verified."
)

tool_description = {
    "search": "Quick DuckDuckGo search. Best for: finding URLs, checking if something exists. "
    "Add 'pypi' for packages, 'github' for repos, 'docs' for documentation. "
    "Returns list of {url, title, snippet}.",
    "scrape": "Read a single URL → markdown. Best for: after search returns a promising URL. "
    "Pass prefer='auto'.",
    "deep_research": "One-shot search+scrape+citations. Best for: broad research questions, "
    "not for single-fact lookups (use search). Returns citations + evidence.",
}


async def run_agent(task: str, turns: int = 6):
    client = OpenAI(
        base_url="https://api.groq.com/openai/v1", #the server that our requests will be sent to
        api_key=os.environ["GROQ_API_KEY"]
    )
    server = StdioServerParameters(command= "pyrecrawl", args=["serve"])
    #establishes a communication with the server, ensuring that resources are 
    #cleaned up after closing the block
    async with stdio_client(server) as (read, write):
        #create the client session
        async with ClientSession(read, write) as session:
            #initialize the connection
            await session.initialize()
            #getting the tools
            tools_resp = await session.list_tools()

            ollama_tools = []
            for t in tools_resp.tools:
                if t.name in tools:
                    #convert the tool definition into function call in JSON
                    ollama_tools.append({"type": "function", "function":{"name": t.name, "description": tool_description.get(t.name,t.description), "parameters": t.input_schema,},})
            print(f"[setup] exposing tools: {[t['function']['name'] for t in ollama_tools]}")
            #creates the conversation history
            messages = [{"role":"system" , "content": system_prompt }, {"role":"user", "content": task}]
            for turn in range(1, turns+1):
                print(f"\n--- turn {turn} ---")
                #access chat and response functionality and then create a request
                resp = client.chat.completions.create(
                    model = "openai/gpt-oss-120b",
                    messages = messages,
                    tools = ollama_tools,
                    tool_choice="auto"
                )
                msg = resp.choices[0].message
                messages.append(msg)

                if not msg.tool_calls:
                    print("\n=== FINAL ANSWER ===")
                    #print and return the generated answer
                    print(msg.content)
                    return msg.content

                for call in msg.tool_calls:
                    name = call.function.name
                    #convert tool function arguments into a dictionary
                    args = json.loads(call.function.arguments)
                    #converts the arguments into json format
                    print(f"[tool call] {name}({json.dumps(args, ensure_ascii=False)})")

                    try:
                        #tool execution request
                        result = await session.call_tool(name, args)
                        #extracts the text from the result
                        text = result.content[0].text if result.content else "{}"
                    except Exception as e:
                        #convert the error into JSON string
                        text = json.dumps({"error": str(e)})
                        print(f"[tool error] {e}")

                    print(f"[tool result] {len(text)} chars")

                    messages.append({"role": "tool", "tool_call_id": call.id, "content": text,})
            print("\n[max turns reached without final answer]")
            return None

#call the function only if the program is called directly
if __name__ == "__main__":
    task = ("Find the top 3 Python web-scraping libraries on PyPI, compare their "
        "latest versions and release dates, and recommend one for a project "
        "that needs Cloudflare bypass. Cite sources.")
    asyncio.run(run_agent(task))




