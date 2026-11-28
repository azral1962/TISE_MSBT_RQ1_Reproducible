#!/usr/bin/env python3
"""Generate A1--A7 synthetic artifacts and E1--E4 RQ1 evaluation datasets.

Run from any working directory:
  python run.py --out outputs --seeds 30 --seed 42
No external Python package is required for core datasets and tests.
Optional: matplotlib for figures.
"""
from __future__ import annotations
import argparse,csv,hashlib,json,math,platform,statistics,sys
from dataclasses import asdict
from datetime import datetime,timezone
from pathlib import Path
from model import (build_model,validate_model,negative_probes,competency_tests,
                   representation_study,LAYERS,SCENARIOS,BASELINES,QUERY_FEATURES)
from simulator import run_case,finite_state_transition_oracle

ROOT=Path(__file__).resolve().parent

def save_json(path,thing):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(thing,indent=2,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf-8')

def save_csv(path,rows,cols=None):
    path.parent.mkdir(parents=True,exist_ok=True)
    rows=list(rows)
    if cols is None:
        cols=[]
        for r in rows:
            for k in r:
                if k not in cols:cols.append(k)
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore')
        w.writeheader()
        for row in rows:
            w.writerow({k:('; '.join(map(str,v)) if isinstance(v,(tuple,list)) else v)
                        for k,v in row.items()})

def plots(out,summary,trajectory,mig,balance):
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except ImportError:
        return False
    folder=out/'figures';folder.mkdir(exist_ok=True)
    scenarios=[s.name for s in SCENARIOS]
    vals=[next(r['mean_service_rate'] for r in summary if r['scenario']==name)
          for name in scenarios]
    fig,ax=plt.subplots(figsize=(11,5))
    ax.barh(scenarios,vals)
    ax.set_xlim(0,1);ax.invert_yaxis();ax.set_xlabel('Fraction of demand served (synthetic)')
    ax.set_title('RQ1 executable reference slice: service rate by synthetic scenario')
    fig.tight_layout();fig.savefig(folder/'scenario_service_rates.png',dpi=170);plt.close(fig)
    base=[r for r in trajectory if r['scenario']=='normal']
    fig,ax=plt.subplots(figsize=(10,4))
    for col,label in [('demand_kg','Requested'),('served_kg','Served'),('unmet_kg','Unmet')]:
        ax.plot([r['hour'] for r in base],[r[col] for r in base],label=label)
    ax.set_xlabel('Hour');ax.set_ylabel('kg per hour');ax.set_title('Normal scenario: synthetic hourly demand and service')
    ax.legend();fig.tight_layout();fig.savefig(folder/'normal_daily_trajectory.png',dpi=170);plt.close(fig)
    baseline=[r for r in mig if r['scenario']=='normal' and r['operation'] in ('prepare','cook','dispatch')]
    fig,ax=plt.subplots(figsize=(10,4))
    for agent,op in [('SUP1','dispatch'),('VEN1','prepare'),('VEN1','cook'),('VEN2','cook')]:
        rr=[r for r in baseline if r['agent']==agent and r['operation']==op]
        ax.plot([r['hour'] for r in rr],[r['planned_intensity'] for r in rr],label=agent+' '+op)
    ax.set_xlabel('Hour');ax.set_ylabel('Planned MIG [0,1]');ax.set_ylim(0,1.12)
    ax.set_title('Illustrative planned mission intensity profiles')
    ax.legend();fig.tight_layout();fig.savefig(folder/'mig_profiles.png',dpi=170);plt.close(fig)
    fig,ax=plt.subplots(figsize=(10,4))
    selected=[r for r in balance if r['scenario'] in ('normal','rainy_season','cooker_failure')]
    for scenario in ('normal','rainy_season','cooker_failure'):
        rr=[r for r in selected if r['scenario']==scenario]
        ax.plot([r['hour'] for r in rr],[r['mass_residual_kg'] for r in rr],label=scenario)
    ax.set_xlabel('Hour');ax.set_ylabel('Mass residual (kg)');ax.set_title('Conservation residual, synthetic reference slice')
    ax.legend();fig.tight_layout();fig.savefig(folder/'conservation_residuals.png',dpi=170);plt.close(fig)
    return True

def build_outputs(out:Path,seed:int,n_seeds:int,with_plots:bool=True):
    out.mkdir(parents=True,exist_ok=True)
    model=build_model()
    main_errors=validate_model(model)
    if main_errors:raise RuntimeError('invalid reference model: '+str(main_errors))
    stakeholder=model['stakeholders'];passes=model['passports']
    # A1: explicit mission, requirements, and layer links.
    save_csv(out/'A1_mission_requirements'/'requirements.csv',model['requirements'])
    save_csv(out/'A1_mission_requirements'/'stakeholders.csv',stakeholder)
    save_csv(out/'A1_mission_requirements'/'five_layer_traceability.csv',model['requirements'])
    save_json(out/'A1_mission_requirements'/'five_layer_definitions.json',LAYERS)
    save_json(out/'A1_mission_requirements'/'mission_boundaries.json',{
      'initial_state':'Synthetic raw stocks and local policies; no empirical claim',
      'target':'Coherent mission representation + safe executable reference slice',
      'system_boundary':'Two suppliers, two vendors, six passport types, consumers, rights, waste',
      'scope_exclusions':['nutrition validation','consumer field experiments','economic profitability','legal opinion']})
    # A2: passport registry, responsible stakeholders, stages, rights.
    save_json(out/'A2_entities'/'food_passports.json',passes)
    save_csv(out/'A2_entities'/'food_passports_flat.csv',[{
       'id':p['id'],'name':p['name'],'version':p['version'],
       'designer':p['designer'],'rights_manager':p['rights_manager'],
       'vendor':p['vendor'],'supplier':p['supplier'],
       'input_kg':p['product']['input_kg'],'meal_yield':p['product']['meal_yield'],
       'residue_yield':p['product']['residue_yield'],
       'target_meals_kg':p['target_meals_kg'],
       'knowledge_provenance':p['knowledge']['provenance'],
       'health_evidence':p['values']['health_evidence'],
       'taste_evidence':p['values']['taste_evidence']}
       for p in passes])
    save_csv(out/'A2_entities'/'instruments_operations.csv',model['operations'])
    save_csv(out/'A2_entities'/'rights_and_authorizations.csv',[
        {'passport':k,'authorized_vendor':v,'type':'synthetic_license'}
        for k,vs in model['licenses'].items() for v in vs])
    save_json(out/'A2_entities'/'model_full.json',model)
    # A3: typed exchanges and bookkeeping.
    save_csv(out/'A3_vomr_pskve'/'typed_exchange_network.csv',model['connections'])
    save_csv(out/'A3_vomr_pskve'/'vomr_mission_contracts.csv',[
        {'agent':s['id'],'mission':s['mission'],'resources':'role_specific',
         'outputs':'role_specific','value':'context_dependent',
         'value_validation':'PENDING_EMPIRICAL'} for s in stakeholder])
    # E1: negative probes, actual CQ outputs (including important unknown).
    probes=negative_probes(model);cqs=competency_tests(model)
    save_csv(out/'E1_coherence'/'negative_validation_probes.csv',probes)
    save_csv(out/'E1_coherence'/'competency_questions.csv',cqs)
    save_csv(out/'E1_coherence'/'semantic_checks.csv',[
      {'test':'valid_reference_model','pass':not main_errors,'observed_errors':str(main_errors)},
      {'test':'all_negative_probes_detected','pass':all(p['detected'] for p in probes),
       'observed_errors':str([p['probe'] for p in probes if not p['detected']])},
      {'test':'all_five_layer_requirement_links_present',
       'pass':all(all(r['trace_'+l] for l in LAYERS) for r in model['requirements']),
       'observed_errors':''}])
    # E2: B0-B3 model feature coverage; not a statistical model performance test.
    comparisons=representation_study()
    save_csv(out/'E2_representation'/'B0_B3_query_support.csv',comparisons)
    support=[]
    for name in BASELINES:
        rr=[r for r in comparisons if r['model']==name and r['status']!='OUT_OF_SCOPE_EMPIRICAL']
        yes=sum(r['status']=='SUPPORTED_BY_SPECIFICATION' for r in rr)
        support.append({'model':name,'queries_within_synthetic_scope':len(rr),
                        'queries_supported_by_specification':yes,
                        'structural_support_rate':yes/len(rr),
                        'interpretation':'Nested specification coverage only; not proof of superior expressiveness'})
    save_csv(out/'E2_representation'/'B0_B3_summary.csv',support)
    # E3: synthetic thin slice for normal and disturbances.
    summaries=[];first_runs=[];selected_trajectories=[];selected_mig=[];selected_balances=[]
    selected_events=[];per_products=[];first_states=[]
    for case in SCENARIOS:
        for i in range(n_seeds):
            current_seed=seed+i
            result=run_case(case,seed=current_seed,store_events=(i==0))
            summaries.append(result['summary'])
            if i==0:
                first_runs.append(result['summary'])
                selected_trajectories.extend(result['trajectory'])
                selected_mig.extend(result['mig'])
                selected_balances.extend([{'scenario':case.name,'seed':current_seed,**r} for r in result['balance']])
                selected_events.extend([{'scenario':case.name,'seed':current_seed,**r} for r in result['events']])
                per_products.extend(result['products'])
                for p,s in result['stock_final'].items():
                    first_states.append({'scenario':case.name,'seed':current_seed,'passport':p,**s})
    save_csv(out/'E3_temporal'/'all_seed_scenario_metrics.csv',summaries)
    save_csv(out/'E3_temporal'/'first_seed_scenario_metrics.csv',first_runs)
    save_csv(out/'E3_temporal'/'first_seed_hourly_trajectories.csv',selected_trajectories)
    save_csv(out/'E3_temporal'/'first_seed_mig_profiles.csv',selected_mig)
    save_csv(out/'E3_temporal'/'first_seed_conservation.csv',selected_balances)
    save_csv(out/'E3_temporal'/'first_seed_event_log.csv',selected_events)
    save_csv(out/'E3_temporal'/'first_seed_product_metrics.csv',per_products)
    save_csv(out/'E3_temporal'/'first_seed_final_state.csv',first_states)
    save_csv(out/'A4_temporal_mig'/'planned_committed_realized_profiles.csv',selected_mig)
    save_json(out/'A4_temporal_mig'/'mig_semantics.json',{
       'planned':'normalized command intent [0,1] per operation',
       'committed':'planned intensity after instrument availability, kg/h',
       'actual':'executed rate bounded by resource/authorization, kg/h',
       'nominal_utilization':'actual rate / nominal capacity; distinct from effective-capacity utilization',
       'no_scalar_aggregation_of_incommensurate_RMOV':'physical units required',
       'event_phasing':['arrivals and completions','expiration and consumption',
                        'dispatch and start operations; completion next hour'],
       'finite_state_oracle':'3 units, two tasks, shared binary resource; 320 cases'})
    finite=finite_state_transition_oracle()
    save_csv(out/'E3_temporal'/'finite_state_320_cases.csv',finite)
    aggregated=[]
    for case in SCENARIOS:
        subset=[r for r in summaries if r['scenario']==case.name]
        rates=[r['service_rate'] for r in subset]
        aggregated.append({'scenario':case.name,'n_runs':len(rates),
             'mean_service_rate':statistics.mean(rates),
             'std_service_rate':statistics.stdev(rates) if len(rates)>1 else 0.,
             'mean_expired_food_kg':statistics.mean(r['expired_food_kg'] for r in subset),
             'mean_unmet_kg':statistics.mean(r['unmet_kg'] for r in subset),
             'max_mass_residual_kg':max(r['max_abs_mass_error_kg'] for r in subset),
             'max_cash_residual_idr':max(abs(r['cash_balance_error_idr']) for r in subset)})
    save_csv(out/'E3_temporal'/'aggregated_scenario_metrics.csv',aggregated)
    # E4 is divided into objective executable tests and HUMAN REVIEW: PENDING.
    save_csv(out/'E4_executable_and_expert'/'independent_transition_oracle_summary.csv',[
        {'number_of_states':10,'binary_controls':5,'cases':len(finite),
         'passed':sum(r['passed'] for r in finite),'failed':sum(not r['passed'] for r in finite),
         'status':'SYNTHETIC_FINITE_STATE_CHECK_ONLY'}])
    save_csv(out/'E4_executable_and_expert'/'expert_review_BLANK.csv',[],[
       'reviewer_anonymous_id','domain','date','question_id','score_1_to_5',
       'critical_issue','issue_description','recommendation','consent_recorded'])
    save_csv(out/'E4_executable_and_expert'/'campus_data_collection_BLANK.csv',[],[
       'date','campus_site_code','food_passport_id','time_window',
       'observed_demand_kg','served_kg','expired_kg','price_idr','supplier_delay_h',
       'data_source','measurement_method','ethics_permission'])
    (out/'E4_executable_and_expert'/'expert_review_protocol.md').write_text('''# RQ1 expert review (not yet conducted)\n\nRecruit knowledgeable independent reviewers in systems engineering, food service, nutrition, campus management and stakeholder practice.\n\nTasks: (1) inspect the model dictionary, (2) answer competency questions,\n(3) inspect constraint counterexamples, (4) trace one Food Passport from its\nrequirements through all five layers, (5) review the temporal mismatch cases,\n(6) flag critical issues. Record comments using expert_review_BLANK.csv.\n\nNo scores or agreement statistics are generated by this package. A completed\nreview requires real participants, consent where applicable, and analysis.\n''',encoding='utf-8')
    # A5 architecture and cross-layer mapping.
    save_json(out/'A5_architecture'/'reference_architecture.json',{
      'name':'RQ1 five-layer reference model',
      'layers':LAYERS,'typed_entities':['FoodPassportType','ProductionBatch','MealInstance',
                     'Stakeholder','Operation','Instrument','Contract','MIGProfile','VOMREvent'],
      'engine_ports':['material','service_product','knowledge','license','payment','residue'],
      'production_stages':['supplier dispatch','transit','preparation','cooking','packaging','consumption'],
      'separation_of_concerns':'passports and constraints / processes / execution / observability / external controller',
      'unsupported_claims':['empirical predictive validity','nutritional safety certification',
                      'human expert endorsement','optimal scheduling','LLM superiority']})
    save_csv(out/'A5_architecture'/'requirement_traceability.csv',model['requirements'])
    # A6 proof protocol & A7 evidence.
    experiment_protocol=[
      {'id':'E1','hypotheses':'H1a','method':'semantic and negative tests','data':'CQ results, model validator, bad-instance probes'},
      {'id':'E2','hypotheses':'H1a/H1b','method':'nested B0-B3 feature-support comparison','data':'CQ support matrix, not empirical performance'},
      {'id':'E3','hypotheses':'H1b/H1c','method':'synthetic temporal scenarios with conservation and mismatch','data':'hourly traces, logs, MIG, product and scenario metrics'},
      {'id':'E4','hypotheses':'H1c','method':'finite-state oracle and pending expert study','data':'320 exhaustive toy states, blank review form'},
    ]
    save_csv(out/'A6_experiment_protocol'/'experiments.csv',experiment_protocol)
    critical_constraints_ok=(all(r['max_abs_mass_error_kg']<=1e-7 for r in summaries)
              and all(abs(r['cash_balance_error_idr'])<=1e-7 for r in summaries))
    evidence={
       'research_question':'RQ1: coherent executable mission-oriented MSBT ecosystem model',
       'model_version':model['model_version'],
       'data_status':'SYNTHETIC',
       'requirements_total':len(model['requirements']),
       'requirements_traceable_all_five_layers':sum(all(r['trace_'+l] for l in LAYERS)
                                                 for r in model['requirements']),
       'competency_questions_total':len(cqs),
       'competency_questions_answerable_synthetically':sum(q['synthetic_model_answerable'] for q in cqs),
       'competency_questions_empirical_unanswered':sum(not q['synthetic_model_answerable'] for q in cqs),
       'bad_configuration_probes':len(probes),
       'bad_configuration_probes_detected':sum(p['detected'] for p in probes),
       'E2_baseline_comparison':'SPECIFICATION_COVERAGE_ONLY',
       'E3_scenario_count':len(SCENARIOS),
       'E3_seed_count':n_seeds,
       'E3_simulation_runs':len(summaries),
       'E3_critical_balance_checks_passed':critical_constraints_ok,
       'E4_finite_state_checks':len(finite),
       'E4_finite_state_checks_passed':sum(r['passed'] for r in finite),
       'E4_expert_review':'NOT_CONDUCTED',
       'E4_field_validation':'NOT_CONDUCTED',
       'H1a_conclusion':'partial machine-verified structural evidence, pending independent reviews/comparators',
       'H1b_conclusion':'temporal mechanism demonstrated in synthetic cases, not superiority proof',
       'H1c_conclusion':'bounded executable reference slice and finite-state check passed if no failures',
       'RQ1_final_proof_status':'INCOMPLETE_UNTIL_EXPERT_AND_EXTERNAL_VALIDATION',
       'source_alignment':{
           'RQ1_infographic':'RQ1_Infographic_Explanation.tex / RQ1 proof plan illustration',
           'paper_02':'Mission Workflow and Intensity Graphs: A Unified Framework for Modeling Mission-Oriented Ecosystems (provided PDF)',
           'paper_02_reproduction_limit':'This package is not the original source code; uses six-product targets and bounded semantics described there.'}}
    save_json(out/'A7_evidence'/'evidence_summary.json',evidence)
    save_csv(out/'A7_evidence'/'evidence_claims.csv',[
       {'claim':'H1a: structural model coherence','status':'PARTIALLY_SUPPORTED',
        'evidence':'E1; E2 nested coverage; expert review pending'},
       {'claim':'H1b: MIG improves temporal expressiveness','status':'NOT_PROVEN_COMPARATIVELY',
        'evidence':'E3 illustrates time and mismatch; independent feature-matched baseline required'},
       {'claim':'H1c: bounded executable semantics','status':'SUPPORTED_IN_TESTED_SYNTHETIC_SCOPE',
        'evidence':'E3 balances and E4 finite-state checks'},
       {'claim':'Campus food is nutritious/tasty/affordable','status':'NO_EMPIRICAL_EVIDENCE',
        'evidence':'No nutritional lab data, taste survey or observed price study'},
       {'claim':'Model has passed independent expert review','status':'NOT_EVALUATED',
        'evidence':'Review forms provided but left blank'}])
    # Source-derived numerical context is preserved separately from generated data.
    # Values below are transcribed from Tables II, VII, VIII of the supplied PDF;
    # they are NOT recreated by the simplified simulator in this package.
    paper02_rows=[
      ('Table II','five_agent','Normal',320,320,80,8,1470),
      ('Table II','five_agent','Parallel',320,320,80,7,1470),
      ('Table II','five_agent','Failure',320,0,0,None,190),
      ('Table II','five_agent','Alternative',320,320,80,13,1470),
      ('Table II','five_agent','No license',320,0,0,None,200),
      ('Table VII','six_product','Normal',400,400,100,9,None),
      ('Table VII','six_product','Half cooker',400,400,100,14,None),
      ('Table VII','six_product','FP-02 denied',400,320,80,None,None),
      ('Table VII','six_product','FP-05 missing',400,360,90,None,None),
      ('Table VII','six_product','Transit 3 h',400,400,100,11,None),
      ('Table VII','six_product','Lower demand',340,340,100,9,None),
    ]
    save_csv(out/'source_reference'/'paper02_REPORTED_NOT_GENERATED.csv',[
       {'source':'paper-02.pdf','source_table':tab,'benchmark':bench,'case':case,
        'target_meals_kg':target,'consumed_kg':consumed,'recovered_residue_kg':residue,
        'first_target_hour':hour,'provider_cash_thousand_idr':cash,
        'provenance':'TRANSCRIBED_FROM_UPLOADED_PAPER_NOT_CODE_OUTPUT'}
       for tab,bench,case,target,consumed,residue,hour,cash in paper02_rows])
    save_csv(out/'source_reference'/'paper02_REPORTED_VERIFICATION_NOT_GENERATED.csv',[
       {'source_table':'Table VIII','test_group':'analytical single operation','tested':200,'passed_after_repairs':200},
       {'source_table':'Table VIII','test_group':'paired randomized ecosystem','tested':60,'passed_after_repairs':60},
       {'source_table':'Table VIII','test_group':'boundary probes','tested':2,'passed_after_repairs':2},
       {'source_table':'Table VIII','test_group':'total','tested':262,'passed_after_repairs':262},
       {'source_table':'text pages 7–8','test_group':'restricted finite-state oracle','tested':320,'passed_after_repairs':320},
       {'source_table':'text pages 7–8','test_group':'fresh-seed paired configurations','tested':120,'passed_after_repairs':120},
    ])
    (out/'source_reference'/'README.txt').write_text(
        'These files transcribe results as reported in the supplied paper-02.pdf. '
        'They are NOT generated by the RQ1 reference simulator and must not be described as independently reproduced.\n'
        'This package runs a different illustrative execution model; do not compare raw trajectories as like-for-like.\n',
        encoding='utf-8')
    # figures, if package optional installed
    plotted=plots(out,aggregated,selected_trajectories,selected_mig,selected_balances) if with_plots else False
    # reproducibility manifest: hashes of all actual generated output bytes.
    files=[p for p in out.rglob('*') if p.is_file()]
    file_data=[{'relative_path':str(p.relative_to(out)),
                'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
               for p in sorted(files)]
    manifest={'timestamp_utc':datetime.now(timezone.utc).isoformat(timespec='seconds'),
              'python':platform.python_version(),'platform':platform.platform(),
              'seed_start':seed,'number_of_seeds':n_seeds,'figures_generated':plotted,
              'data_status':'synthetic and programmatically generated',
              'files':file_data}
    save_json(out/'run_manifest.json',manifest)
    return evidence,aggregated,manifest


def main():
    parser=argparse.ArgumentParser(description='Generate RQ1 A1-A7 data and E1-E4 proof datasets')
    parser.add_argument('--out',type=Path,default=ROOT/'outputs')
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--seeds',type=int,default=30)
    parser.add_argument('--no-plots',action='store_true')
    args=parser.parse_args()
    if args.seeds<1:parser.error('--seeds must be >=1')
    evidence,summary,manifest=build_outputs(args.out.resolve(),args.seed,args.seeds,not args.no_plots)
    print('RQ1 data pipeline completed')
    print('  output:',args.out.resolve())
    print('  synthetic runs:',evidence['E3_simulation_runs'])
    print('  negative probes:',evidence['bad_configuration_probes_detected'],'/',evidence['bad_configuration_probes'])
    print('  finite-state pairs:',evidence['E4_finite_state_checks_passed'],'/',evidence['E4_finite_state_checks'])
    print('  files:',len(manifest['files']))
    print('  expert/field validation:',evidence['E4_expert_review'],'/',evidence['E4_field_validation'])

if __name__=='__main__':main()
