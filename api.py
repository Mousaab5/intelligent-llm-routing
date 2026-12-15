"""Loopback-only routing API. Only known local benchmark DBs can be selected."""
from contextlib import asynccontextmanager
from threading import Lock
import json
import os
from typing import Literal
import joblib
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict
import benchmark as b
from router import decision, structure

b.HOST=os.getenv("OLLAMA_ENDPOINT",b.HOST)
lock=Lock()


@asynccontextmanager
async def lifespan(app):
    app.state.bundle=joblib.load(b.OUT/"router.joblib")
    yield


app=FastAPI(title="SQL routing lab",lifespan=lifespan)


class Request(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid",allow_inf_nan=False)
    db_id:str=Field(min_length=1,max_length=64)
    question:str=Field(min_length=3,max_length=800)
    evidence:str=Field(default="",max_length=300)
    classifier:Literal["Logistic","Forest","XGBoost","LightGBM"]="Logistic"
    tolerance:float=Field(default=.05,ge=0,le=1)
    floor:float=Field(default=.5,ge=0,le=1)
    limit:float=Field(default=0,ge=0,le=300)


@app.get("/health")
def health():
    return dict(status="ready",databases=app.state.bundle["dbs"],models=app.state.bundle["names"])


@app.post("/route")
def route(request:Request):
    bundle=app.state.bundle
    if request.db_id not in bundle["dbs"]:
        raise HTTPException(422,"Choose an indexed database")
    return decision(bundle,request.model_dump(),request.tolerance,request.floor,request.limit,request.classifier)


@app.post("/generate")
def generate(request:Request):
    result=route(request)
    model=result["model"]
    if not model:
        return result
    if not lock.acquire(blocking=False):
        raise HTTPException(429,"Local model busy. Try again shortly.")
    try:
        versions={x["name"]:x["digest"] for x in b.api("tags")["models"]}
        if versions.get(model)!=app.state.bundle["digests"][model]:
            raise HTTPException(409,"The selected model is unavailable or its digest changed.")
        out=b.generate(model,b.prompt(request.model_dump(),structure(request.db_id)))
        result.update(out)
        # No SQL execution from free text. Interactive mode returns a draft for review.
        return result
    except (OSError,RuntimeError,KeyError,ValueError) as err:
        raise HTTPException(503,"Local Ollama could not generate the draft. Check its status.") from err
    finally:
        lock.release()
