"""Interactive views of recorded outcomes and live routing decisions."""
from html import escape
from statistics import mean

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from evaluate import replay

STYLE = """
<style>
.block-container {padding-top:3.4rem;max-width:1480px}
[data-testid=stSidebar] {background:#f0f5f5}
[data-testid=stMetric] {background:white;border:1px solid #dce5e7;border-radius:16px;padding:15px 18px;box-shadow:0 4px 10px #14344605}
[data-testid=stMetricValue] {color:#123646;font-weight:650;font-variant-numeric:tabular-nums}
[data-testid=stMetricLabel] p {color:#446274}
h1,h2,h3 {letter-spacing:-.035em;color:#102f40}
[data-baseweb=tab-list] {gap:1.4rem;overflow:auto}
[data-baseweb=tab] p {font-weight:600}
.top {font-size:12px;font-weight:750;color:#08786a;letter-spacing:.16em}
.banner {padding:15px 20px;border-radius:12px;background:#e1f3ed;color:#174339;margin:4px 0 18px}
.banner strong {color:#006756}
.trace {background:linear-gradient(112deg,#0c2639,#123c49 70%,#0d4b4d);color:white;border-radius:18px;padding:22px 26px;margin:4px 0 16px}
.trace .meta {font-size:12px;color:#92e6d0;letter-spacing:.09em;text-transform:uppercase;font-weight:650}
.trace .question {font-size:clamp(18px,1.5vw,23px);font-weight:520;line-height:1.4;margin:11px 0 19px}
.flow {display:flex;align-items:center;gap:14px;flex-wrap:wrap}
.flow .station {font-size:16px;line-height:1.45;flex:1;min-width:135px;font-weight:650}
.flow small {display:block;color:#a4c6d3;font-size:12px;font-weight:450}
.wire {height:2px;background:#638595;flex:0.6;position:relative}
.wire:before {content:"";position:absolute;top:-3px;width:8px;height:8px;border-radius:50%;background:#7af1c2;animation:send 1.9s ease-in-out infinite}
.wire:nth-child(4):before {animation-delay:.65s}
@keyframes send {0%{left:0;opacity:0}20%,75%{opacity:1}100%{left:100%;opacity:0}}
@media(max-width:760px){.wire{display:none}.trace{padding:18px}.flow .station{min-width:105px}}
@media(prefers-reduced-motion:reduce){.wire:before{animation:none}}
</style>
"""

def preset(method, tolerance, floor, limit):
    st.session_state.update(algorithm=method, tolerance=tolerance, min_score=floor, max_time=limit)


def outcome(answer):
    if answer is None:
        return "Review"
    if answer["correct"]:
        return "Match"
    return "Execution error" if answer["error"] else "Wrong result"


def move(count, offset):
    st.session_state.cursor=(st.session_state.get("cursor", 0)+offset) % count


def show_trace(group, choices, method, source):
    left, auto, prev, nxt = st.columns([3,1.45,1,1],vertical_alignment="center")
    left.markdown("### Request replay")
    playing=auto.toggle("Auto-play",key="autoplay")
    prev.button("Previous",on_click=move,args=(len(group),-1),width="stretch",disabled=playing)
    nxt.button("Next",on_click=move,args=(len(group),1),width="stretch",disabled=playing)
    if st.session_state.get("last_source")!=source:
        st.session_state.update(cursor=0,last_source=source)

    @st.fragment(run_every=4 if playing else None)
    def frame():
        i=st.session_state.get("cursor",0)%len(group)
        q=group[i]
        answer=choices[i]
        chosen=answer["model"] if answer else "Human review"
        score=f"{answer['scores'][method]:.1%} estimated match" if answer else "No eligible model"
        status=outcome(answer)
        color={"Match":"#82f4c0","Review":"#ffe3a4"}.get(status,"#ffbda8")
        timing=f"{answer['seconds']:.2f}s recorded" if answer else "No call"
        st.markdown(f"""<div class="trace">
        <div class="meta">Recorded · {i+1} / {len(group)} &nbsp; · &nbsp; {escape(q['source'])}
        &nbsp; · &nbsp; {escape(q['db_id'])} &nbsp; · &nbsp; #{q['question_id']}</div>
        <div class="question">{escape(q['question'])}</div>
        <div class="flow"><div class="station"><small>Classifier</small>{method}</div>
        <div class="wire"></div><div class="station"><small>{score}</small>{escape(chosen)}</div>
        <div class="wire"></div><div class="station" style="color:{color}"><small>{timing}</small>{status}</div>
        </div></div>""",unsafe_allow_html=True)
        if playing:
            move(len(group),1)
    frame()


def duel(group,names):
    st.subheader("Head-to-head")
    left,right=st.columns(2)
    first=left.selectbox("Model A",names,index=2)
    candidates=[name for name in names if name!=first]
    second=right.selectbox("Model B",candidates,index=min(2,len(candidates)-1))
    a,b=names.index(first),names.index(second)
    pairs=[(q["answers"][a],q["answers"][b]) for q in group]
    counts=[sum((x["correct"],y["correct"])==pair for x,y in pairs)
            for pair in [(True,False),(True,True),(False,True),(False,False)]]
    fig=go.Figure()
    for name,n,color in zip(["Only A","Both","Only B","Neither"],counts,
                            ["#008779","#294763","#be613b","#d6e3ea"]):
        fig.add_bar(y=["Outcomes"],x=[n],name=name,orientation="h",marker_color=color,
                    text=[str(n) if n else ""],textposition="inside",
                    hovertemplate=f"{name} · {n}/{len(group)}<extra></extra>")
    fig.update_layout(barmode="stack",height=125,margin=dict(t=4,l=0,r=0,b=0),
                      legend=dict(orientation="h",y=-.1),xaxis_visible=False,yaxis_visible=False)
    st.plotly_chart(fig,width="stretch",config={"displayModeBar":False})
    st.caption(f"Only A {counts[0]}  ·  Both {counts[1]}  ·  Only B {counts[2]}  ·  Neither {counts[3]}. "
               f"Perfect selection could add {min(counts[0],counts[2])} matches over the stronger model.")
    with st.expander("See questions where the winner changes"):
        diffs=[{"ID":q["question_id"],"Winner":x["model"] if x["correct"] else y["model"],
                "Question":q["question"]} for q,(x,y) in zip(group,pairs) if x["correct"]!=y["correct"]]
        if diffs:
            st.dataframe(pd.DataFrame(diffs),hide_index=True,width="stretch")
        else:
            st.caption("Both models matched the same set of questions.")


def sensitivity(group,method,tol,floor,limit):
    st.subheader("What if you change tolerance?")
    points=[]
    for t in sorted({0,.025,.05,.1,.15,.2,.3,.5,.75,1.,tol}):
        results=[replay(q,method,t,floor,limit) for q in group]
        valid=[a for a in results if a]
        if valid:
            points.append({"Tolerance":round(t*100,2),"Matches":sum(r["correct"] for r in valid),
                           "Mean work":round(mean(r["work"] for r in valid),1),"Served":len(valid)})
    if not points:
        st.info("All requests need review. Lower the minimum score or relax the time limit.")
        return
    measure="Mean work" if st.toggle("Show mean work instead of matches") else "Matches"
    df=pd.DataFrame(points)
    fig=go.Figure(go.Scatter(x=df["Tolerance"],y=df[measure],mode="lines+markers",
                        line=dict(color="#097d71",width=3),marker=dict(size=8),
                        hovertemplate="%{x} points · %{y} "+measure.lower()+"<extra></extra>"))
    fig.add_vline(x=tol*100,line_dash="dot",line_color="#bf6141")
    fig.update_layout(height=250,margin=dict(t=12,b=15,l=0,r=12),xaxis_title="Tolerance in percentage points",
                      yaxis_title=measure,hovermode="x unified")
    st.plotly_chart(fig,width="stretch",config={"displayModeBar":False})
    st.caption(f"Each dot replays {method} with your current score and time limits. The vertical line marks your setting.")
    st.download_button("Export this sweep",df.to_csv(index=False),"policy_sweep.csv","text/csv")


def decision_table(candidates,selected,tol,floor,limit):
    allowed=[a for a in candidates if a["score"]>=floor and (not limit or a["seconds"]<=limit)]
    threshold=max((a["score"] for a in allowed),default=0)-tol
    rows=[]
    for a in candidates:
        if a["model"]==selected:
            reason="Selected"
        elif a["score"]<floor:
            reason="Below floor"
        elif limit and a["seconds"]>limit:
            reason="Time limit"
        elif a["score"]<threshold:
            reason="Outside tolerance"
        else:
            reason="Higher work or tie"
        rows.append({"Model":a["model"],"Score":a["score"]*100,"Work":a["work"],
                     "Median s":a["seconds"],"Decision":reason})
    st.dataframe(pd.DataFrame(rows).sort_values("Score",ascending=False),hide_index=True,
                 column_config={"Score":st.column_config.ProgressColumn("Match score",format="%.1f%%",min_value=0,max_value=100)},
                 width="stretch")
    if allowed:
        st.caption(f"Qualifying score ≥ {max(floor,threshold):.1%}. The lowest estimated work wins within this range.")


def sample_question(db):
    return {"financial":"How many rows are in loan?",
            "formula_1":"Which five nationalities appear most often among drivers?",
            "superhero":"What is the maximum height_cm in superhero?",
            "student_club":"How much income was received from each source?",
            "codebase_community":"What is the highest reputation among users?",
            "debit_card_specializing":"How many customers are in each segment?",
            "california_schools":"How many schools are in each county?",
            "european_football_2":"What is the average player height?",
            "card_games":"Which border colors occur most often in cards?",
            "toxicology":"How many atoms belong to each element?",
            "thrombosis_prediction":"How many rows are in Patient?"}[db]


def set_example():
    st.session_state.request_text=sample_question(st.session_state.live_db)
    st.session_state.context_text=""
