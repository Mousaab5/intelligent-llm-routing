"""Streamlit front end. Offline replay works even when the local API is stopped."""
import json
import os
from collections import Counter
from statistics import mean
import httpx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from evaluate import compare, replay, metrics
from router import METHODS, DEFAULT
import benchmark as b

import dashboard_views as views

st.set_page_config(page_title="Switchboard | SQL routing",page_icon="↗",layout="wide")
st.markdown(views.STYLE,unsafe_allow_html=True)
url=os.getenv("ROUTER_API","http://127.0.0.1:8765")
path=b.OUT/"replay.json"
if not path.exists():
    st.error("Run train.py to build the evaluation first.")
    st.stop()
data=json.loads(path.read_text("utf8"))
names=[a["model"] for a in data[0]["answers"]]
dbs=sorted(set(q["db_id"] for q in data))
st.markdown('<div class="top">SWITCHBOARD &nbsp; / &nbsp; LOCAL SQL LAB</div>',unsafe_allow_html=True)
st.title("SQL routing simulator")
st.caption(f"{len(names)} local models  ·  {len(dbs)} databases  ·  {len(data)} questions  ·  V1 prompt  ·  held-out database evaluation")
with st.sidebar:
    st.header("Policy controls")
    source=st.radio("Workload",["Combined","BIRD","Controlled"],help="55 BIRD pilot questions plus 88 template-written database tasks.")
    st.markdown("**Quick scenarios**")
    a,bcol=st.columns(2)
    a.button("Quality",on_click=views.preset,args=("Forest",0.,0,0.),width="stretch")
    bcol.button("Efficiency",on_click=views.preset,args=("Forest",2.5,0,0.),width="stretch")
    a.button("Review",on_click=views.preset,args=("Forest",5.,80,0.),width="stretch")
    bcol.button("Reset",on_click=views.preset,args=("Logistic",5.,0,0.),width="stretch")
    method=st.selectbox("Routing classifier",METHODS,key="algorithm")
    tol=st.slider("Score tolerance (points)",0.0,100.0,5.0,2.5,key="tolerance",help="Among models this close to the highest eligible score, choose the one with the lowest typical work.")/100
    floor=st.slider("Minimum score (%)",0,100,0,5,key="min_score")/100
    limit=st.slider("Median time limit (s)",0.,10.,0.,.1,key="max_time",help="Zero removes the gate. A historical median cannot guarantee a response time.")
    st.caption("Below the gates, the router sends the request for review. Review cost is unknown.")
    st.divider()
    st.markdown("**How to read work**")
    st.caption("Nominal billions of parameters × input and output tokens. This rough proxy ignores hardware and caching. It does not measure money or electricity.")
    if st.button("Reload results"):
        st.rerun()

group=[q for q in data if source=="Combined" or q["source"]==source]
choices=[replay(q,method,tol,floor,limit) for q in group]
served=[a for a in choices if a is not None]
stats=compare(group,tol)
best=max(stats[:len(names)],key=lambda s:(s["Matches"],-s["Work / served"]))
reference=st.sidebar.selectbox("Compare with",["Best fixed model"]+names)
base=best if reference=="Best fixed model" else stats[names.index(reference)]
oracle=sum(any(a["correct"] for a in q["answers"]) for q in group)
tabs=st.tabs(["Policy replay","Model comparison","Inspect SQL","Live router","Method"])
with tabs[0]:
    n=len(group)
    won=sum(a["correct"] for a in served)
    acc=f"{won/len(served):.1%}" if served else "—"
    cols=st.columns(4)
    for c,label,value in zip(cols,["Matches / all","Served accuracy","Sent for review","Work / served"],
                              [f"{won} / {n}",acc,n-len(served),f"{mean(a['work'] for a in served):,.0f}" if served else "—"]):
        c.metric(label,value)
    if len(served)==n:
        change=100*(mean(a["work"] for a in served)/base["Work / served"]-1)
        text=f"Compared with <strong>{base['Policy']}</strong>, the router delivered <strong>{won-base['Matches']:+d} matches</strong> and <strong>{change:+.1f}% work</strong>."
    else:
        text=f"The router covered <strong>{len(served)/n:.1%}</strong> of requests. Review outcomes and costs are unknown. Compare full coverage by setting both gates to zero."
    st.markdown('<div class="banner">'+text+'</div>',unsafe_allow_html=True)
    views.show_trace(group,choices,method,source)
    left,right=st.columns([1.6,1])
    with left:
        st.subheader("Quality vs. computational work")
        fig=go.Figure()
        for section,color,label in [(stats[:len(names)],"#0c8274","Single model"),(stats[-4:],"#e4783e","ML policy")]:
            fig.add_trace(go.Scatter(x=[a["Work / served"] for a in section],y=[a["Accuracy %"] for a in section],
                mode="markers",text=[a["Policy"] for a in section],name=label,marker=dict(color=color,size=14,line=dict(width=1,color="white")),
                hovertemplate="%{text}<br>%{y:.1f}% matched<br>%{x:,.0f} work<extra></extra>"))
        if len(served)==n:
            fig.add_trace(go.Scatter(x=[mean(a["work"] for a in served)],y=[won/n*100],mode="markers",name=method,
                         marker=dict(symbol="star",size=20,color="#153952")))
        fig.update_layout(height=330,margin=dict(t=10,b=10,l=0,r=10),legend=dict(orientation="h",y=-.28),
                          xaxis_title="Mean work per question  ·  lower is better",yaxis_title="Matches (%)")
        st.plotly_chart(fig,width="stretch")
        st.caption("Full coverage at the selected tolerance. Gates apply to the cards and route mix only. Hover to inspect a point.")
    with right:
        st.subheader("Route mix")
        counts=Counter(a["model"] if a else "Review" for a in choices)
        for name in names+["Review"]:
            st.progress(counts[name]/n,text=f"{name}  ·  {counts[name]} questions")
        st.caption(f"With perfect hindsight, at most {oracle}/{n} could be matched by these models.")
    views.sensitivity(group,method,tol,floor,limit)
with tabs[1]:
    views.duel(group,names)
    st.subheader("All policies at full coverage")
    st.caption("Explore Forest at 2.5 points with both gates off. This setting was identified after comparing the results. Compare the BIRD and Controlled slices before drawing conclusions.")
    st.caption("The table uses your workload and tolerance. Confidence and latency gates are disabled for equal coverage.")
    st.dataframe(pd.DataFrame(stats),hide_index=True,width="stretch")
    missing=sum(a["input_tokens"] is None for r in group for a in r["answers"])
    if missing:
        st.caption(f"{missing} aborted generations had no token count. Their work uses the training-fold median for that model.")
    st.subheader("Where each model struggles")
    breakdown=[]
    for j,m in enumerate(names):
        a=[q["answers"][j] for q in group]
        breakdown.append({"Model":m,"Matched":sum(r["correct"] for r in a),"SQL failed":sum(bool(r["error"]) for r in a),
                          "Ran but wrong":sum(not r["error"] and not r["correct"] for r in a),
                          "Missing table / column":sum((r["error"] or "").startswith(("no such column","no such table")) for r in a)})
    st.dataframe(pd.DataFrame(breakdown),hide_index=True,width="stretch")
    st.download_button("Download all paired predictions",(b.OUT/"predictions.csv").read_bytes(),"predictions.csv","text/csv")
with tabs[2]:
    db=st.selectbox("Filter database",["All"]+dbs)
    search=st.text_input("Search questions by text or ID",placeholder="Try loan, 49 or highest")
    status=st.selectbox("Router outcome",["Any","Match","Wrong result","Execution error","Review"])
    filtered=[q for q,answer in zip(group,choices) if (db=="All" or q["db_id"]==db)
              and (status=="Any" or views.outcome(answer)==status)
              and search.strip().casefold() in (str(q["question_id"])+" "+q["question"]).casefold()]
    if not filtered:
        st.info("No questions match these filters. Try a different outcome, database or search term.")
    else:
        q=st.selectbox("Question",filtered,format_func=lambda r:f"#{r['question_id']} · {r['question']}")
        st.write(q["question"])
        st.caption(f"{q['source']} / {q['db_id']} / {q['difficulty']}")
        chosen=replay(q,method,tol,floor,limit)
        st.write("**Policy decision**",chosen["model"] if chosen else "Review")
        views.decision_table([dict(model=r["model"],score=r["scores"][method],work=r["predicted_work"],
                                   seconds=r["estimated_seconds"]) for r in q["answers"]],
                             chosen["model"] if chosen else None,tol,floor,limit)
        a=st.selectbox("Inspect prediction",q["answers"],index=names.index(chosen["model"]) if chosen else 0,format_func=lambda x:f"{x['model']} · {x['scores'][method]:.1%} estimated · "+("match" if x["correct"] else "error" if x["error"] else "mismatch"))
        left,right=st.columns(2)
        left.markdown("**Reference**")
        left.code(q["SQL"],language="sql",wrap_lines=True)
        right.markdown("**Model output**")
        right.code(a["sql"],language="sql",wrap_lines=True)
        if a["error"]:
            st.warning(a["error"])
        if a["input_tokens"] is None:
            st.caption("Generation aborted. Token counts unavailable. Work estimated from the training fold.")
        else:
            st.caption(f"{a['seconds']:.2f} s · {a['input_tokens']} input tokens · {a['output_tokens']} output tokens")
with tabs[3]:
    st.subheader("Try a new question")
    st.caption("Live requests use the selected classifier refit on all questions and the sidebar gates. Workload filters apply only to replay.")
    database=st.selectbox("Database",dbs,index=dbs.index("financial"),key="live_db",on_change=views.set_example)
    st.session_state.setdefault("request_text",views.sample_question(database))
    st.button("Load example",on_click=views.set_example)
    question=st.text_area("Request",key="request_text",max_chars=800)
    evidence=st.text_input("Optional context",max_chars=300,key="context_text")
    with st.expander("Database schema"):
        st.code(b.schema(database),wrap_lines=True)
    route,generate=st.columns(2)
    preview=route.button("Preview decision",type="primary",width="stretch")
    draft=generate.button("Route and draft SQL locally",width="stretch")
    payload=dict(classifier=method,db_id=database,question=question,evidence=evidence,
                 tolerance=tol,floor=floor,limit=limit)
    history=st.session_state.setdefault("requests_log",[])
    show_result=not (preview or draft)
    if preview or draft:
        try:
            with st.spinner("Drafting SQL locally…" if draft else "Scoring five models…"):
                r=httpx.post(url+("/generate" if draft else "/route"),timeout=260,json=payload)
            if r.is_success:
                show_result=True
                history.insert(0,(payload,r.json()))
                del history[10:]
            else:
                st.warning(str(r.json().get("detail")))
        except httpx.HTTPError:
            st.error("Cannot reach FastAPI. Start the API from the project directory.")
    if history and history[0][0]==payload and show_result:
        result=history[0][1]
        st.subheader(result["model"] or "Human review")
        st.caption(result["reason"])
        views.decision_table(result["candidates"],result["model"],tol,floor,limit)
        if "sql" in result:
            st.code(result["sql"],language="sql",wrap_lines=True)
            st.caption(f"SQL draft · {result['seconds']:.2f} s · {result['output_tokens']} output tokens · awaiting review")
            st.download_button("Save SQL draft",result["sql"],"draft.sql","text/plain")
    if history:
        with st.expander("Recent requests · this session"):
            for req,res in history:
                st.write(req["question"])
                st.caption(f"{req['db_id']} · {req['classifier']} · {res['model'] or 'Review'}")
                if "sql" in res:
                    st.code(res["sql"],language="sql",wrap_lines=True)
            if st.button("Clear history"):
                history.clear()
                st.rerun()
with tabs[4]:
    st.subheader("What this pilot can establish")
    st.markdown("""**55 BIRD questions** span 11 databases. The 88 controlled questions use eight templates repeated across the same databases. Their SQL references were written in advance. The measured outcomes come from local Ollama runs.

**Validation** leaves one whole database out at a time. Each model gets its own success predictor using only question and schema features. Shared templates make controlled examples easier to recognize. This is exploratory validation.

**Decision** filters by estimated match score and historical median latency. Among the remaining models close to the top score, the policy selects the lowest historical median work. Ties prefer higher scores and lower time.

**Scoring** compares sets of result rows. Order, duplicates and logical errors hidden by the data can escape detection. Work units are approximate. No production savings have been established.""")
    st.markdown("**Out-of-fold Brier score** · lower means smaller probability errors across all tasks and models.")
    st.json(json.loads((b.OUT/"brier.json").read_text()))
    st.markdown("**Live logistic coefficients** · change in log odds per standard deviation, fitted on all examples. Correlated features complicate interpretation.")
    st.dataframe(pd.DataFrame(json.loads((b.OUT/"coefficients.json").read_text())),width="stretch")
