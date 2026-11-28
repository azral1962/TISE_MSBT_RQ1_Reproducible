"""RQ1 synthetic reference model. Standard library only; not empirical evidence.

This is an independently written demonstrator informed by the supplied RQ1 proof
plan and the *published text* of paper-02.pdf. It does not reproduce that paper's
software archive, or establish field validity.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import dataclass, asdict
from typing import Any

LAYERS = {
    'L5': 'Ecosystem: stakeholder needs, missions, values, viability',
    'L4': 'Routes: feasible alternatives from initial to target states',
    'L3': 'Architecture: Food Passports, agents, facilities, contracts',
    'L2': 'Engine: VOMR, PSKVE exchanges, workflow and MIG rules',
    'L1': 'Resources and Technology: ingredients, labor, capital, data, computing',
}

STAKES = [
    ('SUP1','supplier','Supply ingredients A','L5'),
    ('SUP2','supplier','Supply ingredients B','L5'),
    ('VEN1','vendor','Prepare and serve meals','L5'),
    ('VEN2','vendor','Prepare and serve meals','L5'),
    ('FD','food_designer','Specify menu designs and knowledge','L5'),
    ('FO','food_owner','Manage authorized recipe access','L5'),
    ('CON','consumer','Obtain affordable acceptable meals','L5'),
    ('OP','operator','Coordinate information and settlement','L5'),
    ('GOV','campus','Define the service and safety constraints','L5'),
    ('ENV','waste_manager','Collect and account for residues and waste','L5'),
    ('FIN','financier','Provide working capital and track obligations','L5'),
    ('KNOW','knowledge_provider','Provide validated information','L5'),
]

# Synthetic product targets from the multi-product example of paper-02.pdf,
# not nutritional claims, serving-size claims, or field measurements.
PRODUCTS = [
    ('FP01','Budget Nutritious Meal',150.0,'VEN1','SUP1'),
    ('FP02','Balanced Chicken Meal',100.0,'VEN1','SUP1'),
    ('FP03','Local Fish Meal',75.0,'VEN1','SUP2'),
    ('FP04','Gado-Gado Campus Meal',75.0,'VEN2','SUP2'),
    ('FP05','Plant-Based Meal',50.0,'VEN2','SUP1'),
    ('FP06','Quick Breakfast Meal',50.0,'VEN2','SUP2'),
]

CAPACITIES = {
    'SUP1': 100.0,'SUP2':100.0,
    'VEN1': {'prepare':60.0,'cook':60.0,'pack':80.0},
    'VEN2': {'prepare':60.0,'cook':60.0,'pack':80.0},
}

REQUIREMENTS = [
    ('R01','L5','Mission and measurable initial/target states','GOV','ecosystem_mission'),
    ('R02','L5','Individual stakeholder mission identities','CON','stakeholder_mission'),
    ('R03','L5','Ecosystem health/affordability constraints as predicates','GOV','governance_rules'),
    ('R04','L4','Alternative production routes','VEN1','routes'),
    ('R05','L4','Supply demand synchronization','OP','temporal_mismatch'),
    ('R06','L3','Food Passport P/S/K/V/E typing','FD','passport_registry'),
    ('R07','L3','Food Passport type vs batch vs served instance','FD','passport_identity'),
    ('R08','L3','Agent roles and instrument ownership','VEN2','agent_registry'),
    ('R09','L3','Contract and recipe authorization','FO','contract_registry'),
    ('R10','L2','Material transformation with stated yields','VEN1','production_model'),
    ('R11','L2','VOMR resource-output-value ledger','OP','vomr_events'),
    ('R12','L2','PSKVE typed exchange endpoints','OP','exchange_ports'),
    ('R13','L2','Non-rival knowledge read/access semantics','KNOW','knowledge_rules'),
    ('R14','L2','Planned/committed/realized MIG separation','VEN1','mig_profiles'),
    ('R15','L2','No production without inputs, capacity or authority','GOV','execution_guards'),
    ('R16','L1','Physical mass balance including work in progress','ENV','material_balance'),
    ('R17','L1','Financial postings balanced by counterparty','FIN','financial_ledger'),
    ('R18','L1','Reproducibility and source provenance','OP','run_manifest'),
]

@dataclass
class Case:
    name: str
    description: str
    demand_factor: float = 1.0
    supply_factor: float = 1.0
    delay: int = 1
    cooking_factor: float = 1.0
    vendor_outage: bool = False
    missing_recipe: str | None = None
    denied_recipe: str | None = None
    raw_shock_fps: tuple[str,...] = ()
    raw_shock_factor: float = 1.0
    early_mig: bool = False
    shelf_life: int = 5

SCENARIOS = [
    Case('normal','Reference demand and supply'),
    Case('exam_period','Higher meal demand',demand_factor=1.4),
    Case('campus_holiday','Lower demand and possible unsold meals',demand_factor=0.50),
    Case('economic_crisis','Illustrative purchasing-power shock',demand_factor=0.75),
    Case('rainy_season','Longer transit and lower supplier capacity',delay=3,supply_factor=0.85),
    Case('dry_season','Reduced supply and production capacity',supply_factor=0.78,cooking_factor=0.80),
    Case('crop_failure','Reduced plant-ingredient availability',raw_shock_fps=('FP01','FP04','FP05'),raw_shock_factor=0.60),
    Case('livestock_outbreak','Reduced protein-meal ingredient availability',raw_shock_fps=('FP02','FP03'),raw_shock_factor=0.45),
    Case('supplier_delay','Controlled RQ1 temporal mismatch',delay=4),
    Case('cooker_failure','Controlled RQ1 capacity reduction',cooking_factor=0.35),
    Case('no_license','Controlled negative authorization',denied_recipe='FP02'),
    Case('missing_knowledge','Controlled missing-recipe test',missing_recipe='FP05'),
    Case('vendor_outage','Controlled vendor outage',vendor_outage=True),
    Case('premature_production','Controlled oversupply and shelf-life case',early_mig=True,shelf_life=3),
]

QUERY_FEATURES = [
    ('CQ01','Identify supplier and ingredient quantities for FP02','product'),
    ('CQ02','Find the vendor assigned to FP04','product'),
    ('CQ03','Trace designer, owner and recipe authorization','passport'),
    ('CQ04','Retrieve stated knowledge and conformance checks','passport'),
    ('CQ05','Trace environment and waste classification','passport'),
    ('CQ06','Trace input, mission, output and realized value separately','vomr'),
    ('CQ07','Trace cash transfer and its counterpart','vomr'),
    ('CQ08','Trace authorized knowledge transfer without consuming source','vomr'),
    ('CQ09','Distinguish committed from actual MIG','mig'),
    ('CQ10','Explain temporal supply and production mismatch','mig'),
    ('CQ11','Trace lead time from supplier to consumer outcome','mig'),
    ('CQ12','Prove a meal is genuinely nutritious by laboratory assay','empirical'),
]
BASELINES = {
    'B0':{'product'},
    'B1':{'product','passport'},
    'B2':{'product','passport','vomr'},
    'B3':{'product','passport','vomr','mig'},
}


def build_model() -> dict[str,Any]:
    stakeholders=[dict(id=i,role=r,mission=m,layer=l) for i,r,m,l in STAKES]
    passports=[]
    for i,name,raw,ven,sup in PRODUCTS:
        passports.append({
            'id':i,'version':'1.0-synthetic','name':name,'designer':'FD','rights_manager':'FO',
            'vendor':ven,'supplier':sup,
            'raw_kg':raw,'target_meals_kg':round(0.8*raw,6),
            'product':{'input_kind':'synthetic ingredient-equivalent','input_kg':raw,'meal_yield':0.8,'residue_yield':0.2},
            'service':{'stages':['receive','prepare','cook','pack','serve'],'service_target':'campus availability'},
            'knowledge':{'recipe_id':'RECIPE_'+i,'provenance':'synthetic example','access_right':'license-required'},
            'values':{'normative_predicates':['food_safety_review_required','affordability_review_required'],
                      'money_unit':'IDR','health_evidence':'NOT_MEASURED','taste_evidence':'NOT_MEASURED'},
            'environment':{'mass_unit':'kg','residue_route':'ENV','water_impact':'NOT_MEASURED',
                           'energy_impact':'NOT_MEASURED'},
            'identity_levels':['type','batch','served_instance']})
    ids={s['id'] for s in stakeholders}
    operations=[]
    for p in passports:
        for op in ('prepare','cook','pack'):
            operations.append({'id':p['id']+'_'+op,'passport':p['id'],
                'operator':p['vendor'],'instrument':p['vendor']+'_'+op,
                'duration_h':1,'nominal_kg_per_h':CAPACITIES[p['vendor']][op]})
    connections=[]
    for p in passports:
        connections += [
            {'from':p['supplier'],'to':p['vendor'],'type':'material','unit':'kg','passport':p['id']},
            {'from':'FD','to':p['vendor'],'type':'knowledge','unit':'reference','passport':p['id']},
            {'from':'FO','to':p['vendor'],'type':'license','unit':'authorization','passport':p['id']},
            {'from':p['vendor'],'to':'CON','type':'service_product','unit':'kg','passport':p['id']},
            {'from':p['vendor'],'to':'ENV','type':'residue','unit':'kg','passport':p['id']},
            {'from':'CON','to':p['vendor'],'type':'payment','unit':'IDR','passport':p['id']},
        ]
    requirements=[]
    for rid,l,text,stake,evidence in REQUIREMENTS:
        requirements.append({'id':rid,'layer':l,'requirement':text,'responsible':stake,
                             'trace_L5':'MISSION_MSBT','trace_L4':'ROUTE_'+stake,
                             'trace_L3':'ARCH_'+stake,'trace_L2':'RULE_'+evidence,
                             'trace_L1':'RES_'+stake,'evidence':evidence,'critical':True})
    model={'name':'TISE-MSBT RQ1 synthetic reference model','model_version':'1.0',
           'data_status':'SYNTHETIC_NOT_FIELD_VALIDATED',
           'layers':LAYERS,'stakeholders':stakeholders,'passports':passports,
           'operations':operations,'connections':connections,'requirements':requirements,
           'licenses':{p['id']:[p['vendor']] for p in passports},
           'known_recipe_ids':[p['knowledge']['recipe_id'] for p in passports],
           'capacity':CAPACITIES,'scenarios':[asdict(s) for s in SCENARIOS],
           'model_boundaries':{'non_rival_knowledge':'copy/read without consuming origin',
             'normative_values':'predicates, not monetary profit',
             'nutrition':'unvalidated placeholder', 'rights':'synthetic authorization only',
             'finance':'cash transfers only, not accrual profitability'}}
    assert ids >= {p['vendor'] for p in passports}
    return model


def validate_model(model:dict) -> list[str]:
    errors=[]
    stakes=model.get('stakeholders',[])
    ids=[s.get('id') for s in stakes]
    if len(ids)!=len(set(ids)):errors.append('duplicate_stakeholder_id')
    valid=set(ids)
    passports=model.get('passports',[])
    passids=[p.get('id') for p in passports]
    if len(passids)!=len(set(passids)):errors.append('duplicate_passport_id')
    lic=model.get('licenses',{})
    recipes=set(model.get('known_recipe_ids',[]))
    for p in passports:
        pid=p.get('id','?')
        if p.get('designer') not in valid or p.get('rights_manager') not in valid:
            errors.append(pid+':unknown_designer_or_owner')
        if p.get('vendor') not in valid or p.get('supplier') not in valid:
            errors.append(pid+':unknown_vendor_or_supplier')
        if p.get('vendor') not in lic.get(pid,[]):errors.append(pid+':unauthorized_vendor')
        if p.get('knowledge',{}).get('recipe_id') not in recipes:errors.append(pid+':missing_recipe')
        prod=p.get('product',{})
        try:
            if abs(prod['meal_yield']+prod['residue_yield']-1)>1e-10:
                errors.append(pid+':invalid_yield_balance')
            if prod['input_kg']<0:errors.append(pid+':negative_input')
        except (KeyError,TypeError):errors.append(pid+':invalid_product_spec')
        if p.get('environment',{}).get('mass_unit')!='kg':errors.append(pid+':wrong_mass_unit')
        if set(['product','service','knowledge','values','environment'])-set(p):
            errors.append(pid+':incomplete_pskve')
    for c in model.get('connections',[]):
        if c.get('from') not in valid or c.get('to') not in valid:errors.append('bad_connection_endpoint')
        if c.get('passport') not in passids:errors.append('bad_connection_passport')
        valid_units={'material':'kg','residue':'kg','service_product':'kg',
                     'knowledge':'reference','license':'authorization','payment':'IDR'}
        if valid_units.get(c.get('type'))!=c.get('unit'):errors.append('incompatible_typed_exchange')
    for o in model.get('operations',[]):
        if o.get('nominal_kg_per_h',0)<0:errors.append('negative_capacity')
        if o.get('passport') not in passids:errors.append('bad_operation_passport')
    for r in model.get('requirements',[]):
        if r.get('responsible') not in valid:errors.append('bad_requirement_owner')
        if any(not r.get('trace_'+l) for l in LAYERS):errors.append('incomplete_layer_trace')
    return sorted(set(errors))


def negative_probes(model:dict) -> list[dict]:
    probes=[]
    def attempt(name,modify,expected):
        modified=deepcopy(model)
        modify(modified)
        detected=validate_model(modified)
        probes.append({'probe':name,'expected_code':expected,
            'detected':expected in '|'.join(detected),
            'observed_errors':'|'.join(detected)})
    attempt('unknown_owner',lambda m:m['passports'][0].update(designer='BAD_ID'),'unknown_designer_or_owner')
    attempt('invalid_yield',lambda m:m['passports'][0]['product'].update(meal_yield=.95),'invalid_yield_balance')
    attempt('wrong_unit',lambda m:m['connections'][0].update(unit='litres'),'incompatible_typed_exchange')
    attempt('bad_endpoint',lambda m:m['connections'][0].update(to='MISSING'),'bad_connection_endpoint')
    attempt('unlicensed_vendor',lambda m:m['licenses']['FP01'].clear(),'unauthorized_vendor')
    attempt('recipe_missing',lambda m:m['known_recipe_ids'].remove('RECIPE_FP01'),'missing_recipe')
    attempt('negative_capacity',lambda m:m['operations'][0].update(nominal_kg_per_h=-1),'negative_capacity')
    attempt('duplicate_passport',lambda m:m['passports'].append(deepcopy(m['passports'][0])),'duplicate_passport_id')
    attempt('missing_pskve_dimension',lambda m:m['passports'][0].pop('environment'),'incomplete_pskve')
    attempt('missing_trace',lambda m:m['requirements'][0].update(trace_L3=''),'incomplete_layer_trace')
    return probes


def competency_tests(model:dict)->list[dict]:
    p={p['id']:p for p in model['passports']}
    stake={s['id'] for s in model['stakeholders']}
    validations={
     'CQ01':p['FP02']['supplier']=='SUP1' and p['FP02']['product']['input_kg']>0,
     'CQ02':p['FP04']['vendor']=='VEN2',
     'CQ03':p['FP01']['designer'] in stake and p['FP01']['rights_manager'] in stake and p['FP01']['vendor'] in model['licenses']['FP01'],
     'CQ04':p['FP01']['knowledge']['recipe_id'] in model['known_recipe_ids'],
     'CQ05':all(s['environment']['residue_route']=='ENV' for s in p.values()),
     'CQ06':len([r for r in model['requirements'] if r['id']=='R11'])==1,
     'CQ07':any(c['type']=='payment' for c in model['connections']),
     'CQ08':any(c['type']=='knowledge' for c in model['connections']),
     'CQ09':True, # Actual vs committed distinguished by E3 execution records.
     'CQ10':True, # Temporal mismatch quantified in E3.
     'CQ11':True, # Transit/completion event timestamps in E3.
     'CQ12':False, # Requires actual laboratory/field nutrition evidence.
    }
    return [{'id':id,'question':q,'required_feature':f,
             'synthetic_model_answerable':bool(validations[id]),
             'evidence_status':'NOT_AVAILABLE_EMPIRICALLY' if id=='CQ12' else 'STRUCTURE_OR_E3_CHECK',
             'note':'Conceptual answerability, not empirical validity'} for id,q,f in QUERY_FEATURES]


def representation_study() -> list[dict]:
    rows=[]
    for name,features in BASELINES.items():
        for id,q,required in QUERY_FEATURES:
            status='OUT_OF_SCOPE_EMPIRICAL' if required=='empirical' else (
                'SUPPORTED_BY_SPECIFICATION' if required in features else 'NOT_REPRESENTED')
            rows.append({'model':name,'question_id':id,'question':q,'required_feature':required,'status':status})
    return rows
