"""Local suggestion-only HTTP and stdio transports."""
import argparse
import json
import re
import threading
import time
from collections import OrderedDict
from pathlib import Path
from uuid import uuid4
from typing import Any

from jsonschema.exceptions import SchemaError
from turna import Router, TOOLS
from turna_policy import usage_notice, notice_text, DISCLOSURE, RESTRICTIONS
from turna_tr import split_commands

MODEL = "turna-router"


def clean_catalog(items):
    if not isinstance(items,list) or not 1<=len(items)<=32:
        raise ValueError("1–32 araç bekleniyor")

    def check(node, depth=0, fields=False):
        if depth>10:
            raise ValueError("Şema çok derin")
        if isinstance(node,list):
            for value in node:
                check(value,depth+1)
        elif isinstance(node,dict):
            for key,value in node.items():
                if fields:
                    check(value,depth+1)
                    continue
                if key.startswith("$") or key in ("pattern","patternProperties","anyOf","oneOf","allOf","not"):
                    raise ValueError(f"Desteklenmeyen şema alanı: {key}")
                if key=="description" and not isinstance(value,str):
                    raise ValueError("Açıklama metin olmalı")
                if key=="x-turna-aliases" and (not isinstance(value,list) or not all(isinstance(a,str) for a in value)):
                    raise ValueError("Geçersiz takma ad listesi")
                check(value,depth+1,fields=key=="properties")

    catalog=[]
    for item in items:
        if not isinstance(item,dict) or item.get("type","function")!="function":
            raise ValueError("function aracı bekleniyor")
        t=item.get("function",item)
        if not isinstance(t,dict) or not isinstance(t.get("name"),str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}",t["name"]):
            raise ValueError("Geçersiz araç adı")
        spec=t.get("parameters",{"type":"object","properties":{}})
        if not isinstance(spec,dict) or spec.get("type")!="object" or not isinstance(spec.get("properties",{}),dict):
            raise ValueError("Nesne şeması gerekli")
        spec={"properties":{},**spec}
        if len(spec["properties"])>16 or not all(isinstance(v,dict) for v in spec["properties"].values()):
            raise ValueError("En fazla 16 nesne biçimli alan bekleniyor")
        desc=t.get("description") or t["name"]
        if not isinstance(desc,str) or len(desc)>512:
            raise ValueError("Geçersiz açıklama")
        if t not in TOOLS:
            check(spec)
        catalog.append(dict(name=t["name"],description=desc,parameters=spec))
    return catalog


class Engine:
    def __init__(self):
        self.lock=threading.Lock()
        self.cache=OrderedDict()
        self.model=None

    def dialog(self,turns,tools=None):
        if not isinstance(turns,list) or not 1 <= len(turns) <= 8:
            raise ValueError("Konuşma 1–8 kullanıcı mesajı içermeli")
        if any(not isinstance(q,str) or not 1 <= len(q) <= 1500 or len(split_commands(q)) != 1 for q in turns):
            raise ValueError("Her turda 1–1500 karakterlik tek bir komut gerekli")
        return self._predict(turns,tools,dialog=True)

    def predict(self,query,tools=None):
        if not isinstance(query,str) or not query.strip() or len(query)>1500:
            raise ValueError("1–1500 karakterlik bir komut gerekli")
        parts=split_commands(query)
        if not 1<=len(parts)<=8:
            raise ValueError("1–8 komut gerekli")
        return self._predict(parts,tools)

    def plan(self,query,results=None):
        from turna_flow import split_steps
        split_steps(query)
        return self._predict([query],None,planning=True,results=results)

    def _predict(self,parts,tools,dialog=False,planning=False,results=None):
        catalog=clean_catalog(tools) if tools is not None else None
        if catalog==TOOLS:
            catalog=None
        key=json.dumps(catalog,sort_keys=True,ensure_ascii=False,allow_nan=False)
        with self.lock:
            if key not in self.cache:
                if self.model is None:
                    from turna import Bilge
                    self.model=Bilge(["Turna"]).model
                self.cache[key]=Router(catalog,shared=self.model)
                if len(self.cache)>8:
                    self.cache.popitem(last=False)
            self.cache.move_to_end(key)
            router=self.cache[key]
            if planning:
                return router.autoplan(parts[0]).describe(results)
            if dialog:
                session=router.session()
                result=[session.send(part) for part in parts]
            else:
                result=[router.route(part) for part in parts]
            json.dumps(result,allow_nan=False)
            return result


def chat(engine,body):
    if body.get("model")!=MODEL or body.get("stream") or body.get("tool_choice","auto")!="auto":
        raise ValueError("model=turna-router, stream=false ve tool_choice=auto desteklenir")
    messages=body.get("messages")
    if not isinstance(messages,list) or not messages or not isinstance(messages[-1],dict) or messages[-1].get("role")!="user":
        raise ValueError("Son mesaj kullanıcı mesajı olmalı")
    if not body.get("tools"):
        raise ValueError("tools dizisi gerekli")
    plan=engine.predict(messages[-1].get("content"),body["tools"])
    if len(plan)>1 and body.get("parallel_tool_calls") is False:
        raise ValueError("Tek bir komut gönderin")
    ready=all(item["status"]=="call" for item in plan)
    msg=dict(role="assistant",content=None)
    if ready:
        msg["tool_calls"]=[dict(id="call_"+uuid4().hex,type="function",function=dict(
            name=item["call"]["name"],arguments=json.dumps(item["call"]["arguments"],ensure_ascii=False,allow_nan=False))) for item in plan]
    else:
        msg["content"]=json.dumps([{"status":r["status"],"reason":r.get("reason"),"missing":r.get("missing",[])} for r in plan],ensure_ascii=False)
    return dict(id="chatcmpl-"+uuid4().hex,object="chat.completion",created=int(time.time()),model=MODEL,
                choices=[dict(index=0,message=msg,finish_reason="tool_calls" if ready else "stop")])


def make_app(engine=None):
    from starlette.applications import Starlette
    from starlette.middleware import Middleware
    from starlette.middleware.trustedhost import TrustedHostMiddleware
    from starlette.responses import HTMLResponse, JSONResponse
    from starlette.routing import Route
    from starlette.concurrency import run_in_threadpool
    engine=engine or Engine()

    async def home(request):
        from html import escape
        page=Path(__file__).with_name("turna_slots").joinpath("playground.html").read_text()
        page=page.replace("{{disclosure}}",escape(DISCLOSURE)).replace("{{restrictions}}",escape(RESTRICTIONS))
        return HTMLResponse(page,
            headers={"Content-Security-Policy":"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'"})

    async def notice(request):
        return JSONResponse(usage_notice())

    async def models(request):
        return JSONResponse({"object":"list","data":[dict(id=MODEL,object="model",created=0,owned_by="local")]})

    async def endpoint(request):
        try:
            if request.headers.get("content-type","").split(";")[0]!="application/json":
                raise ValueError("application/json gerekli")
            raw=bytearray()
            async for block in request.stream():
                if len(raw)+len(block)>65536:
                    raise ValueError("İstek 64 KiB sınırını aştı")
                raw.extend(block)
            data=json.loads(raw)
            if not isinstance(data,dict):
                raise ValueError("JSON nesnesi gerekli")
            if request.url.path=="/v1/chat/completions":
                result=await run_in_threadpool(chat,engine,data)
            else:
                start=time.perf_counter()
                if request.url.path=="/plan":
                    if set(data)-{"query","results"}:
                        raise ValueError("Planlama için query ve isteğe bağlı results kullanın")
                    plan=await run_in_threadpool(engine.plan,data.get("query"),data.get("results"))
                elif request.url.path=="/dialog":
                    plan=await run_in_threadpool(engine.dialog,data.get("turns"),data.get("tools"))
                else:
                    plan=await run_in_threadpool(engine.predict,data.get("query"),data.get("tools"))
                result={"results":plan,"elapsed_ms":round((time.perf_counter()-start)*1000)}
            return JSONResponse(result,headers={"Link": '</notice>; rel="describedby"', "Cache-Control":"no-store"})
        except (ValueError,SchemaError,TypeError,RecursionError) as exc:
            return JSONResponse({"error":{"message":str(exc)[:250],"type":"invalid_request_error"}},status_code=400)
        except (ImportError,OSError,RuntimeError):
            return JSONResponse({"error":{"message":"Bilge yüklenemedi veya çalıştırılamadı. Model erişimini ve belleği kontrol edin.","type":"model_error"}},status_code=503)

    return Starlette(routes=[Route("/",home),Route("/notice",notice),Route("/v1/models",models),Route("/predict",endpoint,methods=["POST"]),
                    Route("/plan",endpoint,methods=["POST"]),
                    Route("/dialog",endpoint,methods=["POST"]),
                    Route("/v1/chat/completions",endpoint,methods=["POST"])],
                    middleware=[Middleware(TrustedHostMiddleware,allowed_hosts=["localhost","127.0.0.1","testserver"])])


def serve_mcp():
    from mcp.server.fastmcp import FastMCP
    server=FastMCP("Turna",instructions=notice_text(full=True))
    engine=Engine()

    @server.tool()
    def turna_catalog() -> dict[str, Any]:
        """List built-in Turkish tool schemas for reference."""
        return {"tools":TOOLS, "notice":usage_notice()}

    @server.tool()
    def turna_predict(query:str, tools:list[dict] | None=None) -> dict[str, Any]:
        """Propose validated calls without execution. Optional OpenAI function definitions."""
        return {"results":engine.predict(query,tools)}

    server.run(transport="stdio")


def launch(argv):
    parser=argparse.ArgumentParser(prog="turna")
    parser.add_argument("mode",choices=["mcp","serve","playground"])
    parser.add_argument("--port",type=int,default=8741)
    args=parser.parse_args(argv)
    try:
        if args.mode=="mcp":
            return serve_mcp()
        import uvicorn
        uvicorn.run(make_app(),host="127.0.0.1",port=args.port)
    except ImportError as e:
        parser.exit(2,f"Sunucu bağımlılıklarını kurun: pip install 'turna-router[server]' ({e})\n")
