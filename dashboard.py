"""Optional Streamlit interface for reviewing machine-generated RQ1 datasets.

Install: pip install -r requirements-dashboard.txt
Then:    streamlit run dashboard.py
Core pipeline remains standard-library-only.
"""
from pathlib import Path
import json
import pandas as pd
import streamlit as st

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'
st.set_page_config(page_title='TISE–MSBT RQ1 Evidence Explorer',layout='wide')
st.title('TISE–MSBT: RQ1 Evidence Explorer')
st.caption('Synthetic evidence for model coherence, temporal representation and bounded executability. Not field validation.')
if not OUT.exists():
    st.error('Datasets not generated. Run: python run.py --out outputs --seeds 30 --seed 42')
    st.stop()
evidence=json.loads((OUT/'A7_evidence/evidence_summary.json').read_text(encoding='utf-8'))
summary=pd.read_csv(OUT/'E3_temporal/aggregated_scenario_metrics.csv')
trace=pd.read_csv(OUT/'A1_mission_requirements/five_layer_traceability.csv')
queries=pd.read_csv(OUT/'E1_coherence/competency_questions.csv')
probes=pd.read_csv(OUT/'E1_coherence/negative_validation_probes.csv')
comp=pd.read_csv(OUT/'E2_representation/B0_B3_summary.csv')
traj=pd.read_csv(OUT/'E3_temporal/first_seed_hourly_trajectories.csv')
mig=pd.read_csv(OUT/'E3_temporal/first_seed_mig_profiles.csv')
with st.container():
    a,b,c,d=st.columns(4)
    a.metric('Requirements with 5-layer trace',f"{evidence['requirements_traceable_all_five_layers']}/{evidence['requirements_total']}")
    b.metric('Invalid models caught',f"{evidence['bad_configuration_probes_detected']}/{evidence['bad_configuration_probes']}")
    c.metric('Restricted finite-state tests',f"{evidence['E4_finite_state_checks_passed']}/{evidence['E4_finite_state_checks']}")
    d.metric('Scenario runs',evidence['E3_simulation_runs'])
st.warning('Expert review and real-campus validation have NOT been conducted; these results do not establish MSBT quality or recommendation effectiveness.')

tabs=st.tabs(['E1 Coherence','E2 B0–B3','E3 Temporal','Five layers','Evidence'])
with tabs[0]:
    st.subheader('Competency questions')
    st.dataframe(queries,use_container_width=True,hide_index=True)
    st.subheader('Negative configuration probes')
    st.dataframe(probes,use_container_width=True,hide_index=True)
with tabs[1]:
    st.subheader('Specification feature coverage, not a superiority claim')
    st.bar_chart(comp.set_index('model')['structural_support_rate'])
    st.dataframe(comp,use_container_width=True,hide_index=True)
with tabs[2]:
    name=st.selectbox('Synthetic scenario',summary['scenario'].tolist())
    st.dataframe(summary.query('scenario == @name'),use_container_width=True,hide_index=True)
    sel=traj.query('scenario == @name').set_index('hour')
    st.line_chart(sel[['demand_kg','served_kg','unmet_kg']])
    vals=mig.query('scenario == @name and agent == "VEN1"').pivot(index='hour',columns='operation',values='planned_intensity')
    st.subheader('Vendor 1 planned MIG')
    st.line_chart(vals)
with tabs[3]:
    st.dataframe(trace,use_container_width=True,hide_index=True)
with tabs[4]:
    st.json(evidence)
    st.markdown('**Independent evidence required next:** expert reviews, domain validation, field calibration and feature-matched baselines.')
