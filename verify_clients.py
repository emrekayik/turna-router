"""Live integration checks. Start 'turna serve' first."""
import asyncio
import json
import os
import sys
from pathlib import Path
from openai import OpenAI
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client


async def mcp_test():
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).with_name("turna.py")),"mcp"],
                                 env={k:v for k,v in os.environ.items() if k.startswith(("HF_","TURNA_","TOKENIZERS_"))})
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as client:
            init=await client.initialize()
            assert "Bilge ile geliştirilmiştir" in init.instructions
            tools=await client.list_tools()
            assert {t.name for t in tools.tools}=={"turna_catalog","turna_predict"}
            catalog=await client.call_tool("turna_catalog",{})
            assert not catalog.isError and len(catalog.structuredContent["tools"])==6
            assert catalog.structuredContent["notice"]["model_license"]=="bilge-community-1.0"
            result=await client.call_tool("turna_predict",{"query":"Ankara'da hava nasıl?"})
            assert not result.isError, result.content
            print("MCP",result.structuredContent,flush=True)
            assert result.structuredContent["results"][0]["call"]==dict(name="get_weather",arguments={"city":"Ankara"})


def http_test():
    api=OpenAI(base_url="http://127.0.0.1:8741/v1",api_key="local",timeout=180,max_retries=0)
    assert api.models.list().data[0].id=="turna-router"
    tools=[{"type":"function","function":{"name":"search_flights","description":"İki şehir arasında uçak bileti ve uçuş ara.",
        "parameters":{"type":"object","properties":{x:{"type":"string"} for x in ("origin","destination","date")},
                      "required":["origin","destination","date"]}}}]
    def ask(text):
        return api.chat.completions.create(model="turna-router",tools=tools,
                    messages=[{"role":"user","content":text}]).choices[0]
    choice=ask("Yarın İstanbul'dan Ankara'ya uçak bileti bul")
    print("OpenAI",choice,flush=True)
    assert choice.finish_reason=="tool_calls"
    tool=choice.message.tool_calls[0].function
    assert tool.name=="search_flights" and json.loads(tool.arguments)["destination"]=="Ankara"
    missing=ask("Yarın Ankara'ya uçak bileti bul")
    assert missing.finish_reason=="stop" and not missing.message.tool_calls
    print("Eksik bilgi",missing.message.content,flush=True)


if __name__=="__main__":
    http_test()
    asyncio.run(mcp_test())
