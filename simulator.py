"""Conservative, deterministic one-day food ecosystem thin slice.

Synthetic equivalent material units only. No nutrition, behavior or market
calibration is claimed. All masses have units kg. Finances are cash transfers.
"""
from __future__ import annotations
from copy import deepcopy
from dataclasses import asdict
from math import exp, isclose
import random
from typing import Any
from model import PRODUCTS, CAPACITIES, Case

PROD={p[0]:dict(name=p[1],input_kg=p[2],vendor=p[3],supplier=p[4],
                target_meals_kg=0.8*p[2]) for p in PRODUCTS}


def demand_profile() -> list[float]:
    # Illustrative campus lunch + dinner + a modest morning peak, not measured.
    weights=[0.12*exp(-0.5*((h-8)/1.4)**2)
             +1.0*exp(-0.5*((h-12)/2.0)**2)
             +0.42*exp(-0.5*((h-18)/1.8)**2) for h in range(24)]
    s=sum(weights)
    return [v/s for v in weights]


def mission_intensity(kind:str,hr:int,case:Case) -> float:
    if kind=='supplier':return 1.0 if 0<=hr<10 else .2
    if kind=='prepare':
        if case.early_mig:return 1.0 if hr<9 else .08
        return .90 if 1<=hr<17 else .10
    if kind=='cook':
        if case.early_mig:return 1.0 if hr<9 else .08
        return .95 if 2<=hr<18 else .10
    if kind=='pack':
        if case.early_mig:return 1.0 if hr<10 else .08
        return 1.0 if 3<=hr<19 else .20
    raise ValueError(kind)


def run_case(case:Case,seed:int=42,hours:int=24,
             store_events:bool=True) -> dict[str,Any]:
    rng=random.Random(seed)
    products=list(PROD)
    # Seed affects synthetic demand, held common across scenario methods.
    product_demand_variation={p:rng.uniform(.94,1.06) for p in products}
    mass_initial={p:float(PROD[p]['input_kg'])*(case.raw_shock_factor if p in case.raw_shock_fps else 1.0)
                  for p in products}
    stock={p:{'supplier':mass_initial[p], 'transit':0.0,'vendor_raw':0.0,
              'prep_wip':0.0,'prepared':0.0,'cook_wip':0.0,'cooked':0.0,
              'pack_wip':0.0,'ready':0.0,'consumed':0.0,'residue':0.0,'expired':0.0}
           for p in products}
    ready_lots={p:[] for p in products}
    queue=[]  # completions [{due,fp,stage,qty}]
    demand_hourly=demand_profile()
    demand_target={p:PROD[p]['target_meals_kg']*case.demand_factor*product_demand_variation[p]
                   for p in products}
    # Cash only: initial funding illustrative, not economic profit.
    cash={'SUP1':0.,'SUP2':0.,'VEN1':1_500_000.,'VEN2':1_500_000.,
          'CON':3_000_000.,'FO':0.}
    initial_cash=sum(cash.values())
    events=[]; mig=[]; balances=[]; trajectory=[]
    served_total=0.; missed_total=0.; demand_total=0.; cost_total=0.
    mismatches=0.; blocked_hours=0; first_sale=None
    line_id=0
    def record(hr,etype,p,qty,unit='kg',src='',dst='',description=''):
        nonlocal line_id
        if not store_events:return
        line_id+=1
        events.append(dict(event_id=f'EV{line_id:07}',hour=hr,type=etype,passport=p,
                           quantity=round(qty,9),unit=unit,sender=src,receiver=dst,
                           note=description))
    def pay(hr,src,dst,amount,why,p):
        if amount<0 or amount>cash[src]+1e-7:return False
        cash[src]-=amount; cash[dst]+=amount
        record(hr,'cash_transfer',p,amount,'IDR',src,dst,why)
        return True
    def mass_balance(hr):
        tot=sum(sum(stock[p].values()) for p in products)
        residual=tot-sum(mass_initial.values())
        balances.append(dict(hour=hr,mass_initial_kg=round(sum(mass_initial.values()),8),
            mass_accounted_kg=round(tot,8),mass_residual_kg=residual,
            cash_total_idr=sum(cash.values()),cash_residual_idr=sum(cash.values())-initial_cash,
            min_state_stock_kg=min(x for p in products for x in stock[p].values())))
        if abs(residual)>1e-7:raise AssertionError(f'mass balance {case.name} {hr}: {residual}')
        if abs(sum(cash.values())-initial_cash)>1e-7:raise AssertionError('cash ledger unbalanced')
        if min(stock[p][k] for p in products for k in stock[p])< -1e-7:
            raise AssertionError('negative stock')
        if any(abs(stock[p]['ready']-sum(x['qty'] for x in ready_lots[p]))>1e-7 for p in products):
            raise AssertionError('ready lot mismatch')

    # Synthetic license access: rights-manager permission verified locally.
    permissions={p:(p!=case.denied_recipe) for p in products}
    knowledge={p:(p!=case.missing_recipe) for p in products}
    for p in products:
        if permissions[p] and knowledge[p]:
            v=PROD[p]['vendor']
            if not pay(0,v,'FO',1000.,'illustrative_recipe_access_fee',p):
                raise AssertionError('insufficient illustrative license fee funds')
        else:
            record(0,'access_denied',p,0.,'count','FO',PROD[p]['vendor'],
                   'permission_or_recipe_missing')

    for hr in range(hours):
        # Phase 1: arrivals and stage completion (can't reuse outputs in same step).
        due=[x for x in queue if x['due']<=hr]
        queue=[x for x in queue if x['due']>hr]
        for x in due:
            p=x['fp'];q=x['qty'];stage=x['stage'];s=stock[p]
            if stage=='transit':
                s['transit']-=q;s['vendor_raw']+=q
                record(hr,'material_received',p,q,src=PROD[p]['supplier'],dst=PROD[p]['vendor'])
            elif stage=='prepare':
                s['prep_wip']-=q;s['prepared']+=q
                record(hr,'preparation_completed',p,q,dst=PROD[p]['vendor'])
            elif stage=='cook':
                s['cook_wip']-=q;s['cooked']+=.8*q;s['residue']+=.2*q
                record(hr,'cooking_completed',p,.8*q,dst=PROD[p]['vendor'])
                record(hr,'residue_recovered',p,.2*q,src=PROD[p]['vendor'],dst='ENV')
            elif stage=='pack':
                s['pack_wip']-=q;s['ready']+=q
                ready_lots[p].append({'qty':q,'birth':hr})
                record(hr,'packaging_completed',p,q,dst=PROD[p]['vendor'])
            else:raise AssertionError(stage)

        # Phase 2: perishable ready meals expire; then consumer demand arrives.
        for p in products:
            s=stock[p]
            expired=[z for z in ready_lots[p] if hr-z['birth']>=case.shelf_life]
            if expired:
                loss=sum(z['qty'] for z in expired)
                ready_lots[p]=[z for z in ready_lots[p] if hr-z['birth']<case.shelf_life]
                s['ready']-=loss;s['expired']+=loss
                record(hr,'food_expired',p,loss,src=PROD[p]['vendor'],dst='ENV')

        hour_demand=0.;hour_served=0.;hour_unmet=0.
        for p in products:
            s=stock[p]
            d=demand_target[p]*demand_hourly[hr]
            actual=min(s['ready'],d,cash['CON']/4000.)
            remain=actual
            for lot in ready_lots[p]:
                take=min(remain,lot['qty']);lot['qty']-=take;remain-=take
                if remain<1e-10:break
            ready_lots[p]=[lot for lot in ready_lots[p] if lot['qty']>1e-9]
            s['ready']-=actual;s['consumed']+=actual
            if actual>0:
                assert pay(hr,'CON',PROD[p]['vendor'],actual*4000.,'meal_sale',p)
                record(hr,'served_and_consumed',p,actual,src=PROD[p]['vendor'],dst='CON')
                if first_sale is None:first_sale=hr
            unmet=max(0,d-actual)
            hour_demand+=d;hour_served+=actual;hour_unmet+=unmet
            record(hr,'demand_observed',p,d,src='CON',dst=PROD[p]['vendor'])
        served_total+=hour_served;missed_total+=hour_unmet;demand_total+=hour_demand

        # Phase 3: resource-constrained operations; outputs released next step.
        for supplier in ('SUP1','SUP2'):
            capacity=CAPACITIES[supplier]*case.supply_factor*mission_intensity('supplier',hr,case)
            for p in products:
                if PROD[p]['supplier']!=supplier:continue
                s=stock[p]
                amt=min(capacity,s['supplier'],cash[PROD[p]['vendor']]/2000.)
                if amt<=1e-10:continue
                if not pay(hr,PROD[p]['vendor'],supplier,amt*2000.,'raw_material_purchase',p):
                    raise AssertionError('unfunded material transaction')
                s['supplier']-=amt;s['transit']+=amt
                queue.append({'due':hr+case.delay,'fp':p,'stage':'transit','qty':amt})
                record(hr,'material_dispatched',p,amt,src=supplier,dst=PROD[p]['vendor'])
                capacity-=amt
                if capacity<1e-9:break

        for vendor in ('VEN1','VEN2'):
            for stage in ('prepare','cook','pack'):
                intensity=mission_intensity(stage,hr,case)
                available=(0.0 if case.vendor_outage and vendor=='VEN1' and 5<=hr<12 else 1.0)
                if stage=='cook':available*=case.cooking_factor
                cap=CAPACITIES[vendor][stage]*intensity*available
                used=0.
                for p in products:
                    if PROD[p]['vendor']!=vendor:continue
                    s=stock[p]
                    raw_stage={'prepare':'vendor_raw','cook':'prepared','pack':'cooked'}[stage]
                    if stage=='pack':
                        # package cap is in cooked-meal kg, other two are in input kg.
                        qty=min(cap,s[raw_stage])
                    else:
                        qty=min(cap,s[raw_stage])
                    if not permissions[p] or not knowledge[p]:qty=0.
                    if qty<=1e-10:continue
                    s[raw_stage]-=qty
                    wip={'prepare':'prep_wip','cook':'cook_wip','pack':'pack_wip'}[stage]
                    s[wip]+=qty
                    queue.append({'due':hr+1,'fp':p,'stage':stage,'qty':qty})
                    record(hr,stage+'_started',p,qty,src=vendor,dst=vendor)
                    cap-=qty;used+=qty
                    if cap<1e-9:break
                planned=CAPACITIES[vendor][stage]*intensity*available
                if planned>0:mismatches+=max(0,planned-used)
                if planned>0 and used<1e-9:blocked_hours+=1
                mig.append({'scenario':case.name,'seed':seed,'hour':hr,'agent':vendor,
                            'operation':stage,'planned_intensity':intensity,
                            'capacity_availability':available,
                            'committed_rate_kg_h':round(planned,6),
                            'actual_rate_kg_h':round(used,6),
                            'actual_nominal_intensity':used/CAPACITIES[vendor][stage]})
        for supplier in ('SUP1','SUP2'):
            mig.append({'scenario':case.name,'seed':seed,'hour':hr,'agent':supplier,
                'operation':'dispatch','planned_intensity':mission_intensity('supplier',hr,case),
                'capacity_availability':case.supply_factor,
                'committed_rate_kg_h':CAPACITIES[supplier]*case.supply_factor*mission_intensity('supplier',hr,case),
                'actual_rate_kg_h':sum(e['quantity'] for e in events if e['hour']==hr and e['type']=='material_dispatched' and e['sender']==supplier) if store_events else None,
                'actual_nominal_intensity':None})
        mig.append({'scenario':case.name,'seed':seed,'hour':hr,'agent':'CON',
            'operation':'demand','planned_intensity':demand_hourly[hr]/max(demand_hourly),
            'capacity_availability':1.,'committed_rate_kg_h':hour_demand,
            'actual_rate_kg_h':hour_served,'actual_nominal_intensity':None})
        mass_balance(hr)
        trajectory.append({'scenario':case.name,'seed':seed,'hour':hr,
            'demand_kg':hour_demand,'served_kg':hour_served,'unmet_kg':hour_unmet,
            'cumulative_consumed_kg':sum(stock[p]['consumed'] for p in products),
            'cumulative_residue_kg':sum(stock[p]['residue'] for p in products),
            'cumulative_expired_kg':sum(stock[p]['expired'] for p in products),
            'ready_stock_kg':sum(stock[p]['ready'] for p in products),
            'vendor_raw_kg':sum(stock[p]['vendor_raw'] for p in products)})

    summary={'scenario':case.name,'seed':seed,'hours':hours,'initial_raw_kg':sum(mass_initial.values()),
        'target_demand_kg':demand_total,'served_kg':served_total,'unmet_kg':missed_total,
        'service_rate':served_total/demand_total if demand_total>0 else None,
        'production_residue_kg':sum(stock[p]['residue'] for p in products),
        'expired_food_kg':sum(stock[p]['expired'] for p in products),
        'unfinished_and_unsold_kg':sum(
           stock[p][k] for p in products for k in ('supplier','transit','vendor_raw',
               'prep_wip','prepared','cook_wip','cooked','pack_wip','ready')),
        'cash_total_idr':sum(cash.values()),'cash_balance_error_idr':sum(cash.values())-initial_cash,
        'max_abs_mass_error_kg':max(abs(z['mass_residual_kg']) for z in balances),
        'first_service_hour':first_sale,'aggregate_activity_gap_kg':mismatches,
        'zero_output_despite_commanded_activity_count':blocked_hours,
        'nutrition_validated':False,'taste_validated':False,'field_validated':False,
        'note':'All quantities, requests and decisions synthetic. Cash transfers are not net profit.'}
    per_product=[{'scenario':case.name,'seed':seed,'passport':p,
         'initial_raw_kg':mass_initial[p],'served_kg':stock[p]['consumed'],
         'residue_kg':stock[p]['residue'],'expired_kg':stock[p]['expired'],
         'unprocessed_or_unsold_kg':sum(stock[p][k] for k in (
           'supplier','transit','vendor_raw','prep_wip','prepared','cook_wip',
           'cooked','pack_wip','ready'))} for p in products]
    return {'summary':summary,'events':events,'mig':mig,'balance':balances,
            'trajectory':trajectory,'products':per_product,'stock_final':stock,'cash_final':cash}


def finite_state_transition_oracle() -> list[dict]:
    """Exhaustively check 10 states x 32 binary controls = 320 state-control pairs.

    Both algorithms reproduce a restricted finite-state abstraction described in
    paper-02.pdf. This is not verification of the general hybrid ecosystem.
    """
    from itertools import product
    rows=[]
    for raw in range(4):
        for prepared in range(4-raw):
            finished=3-raw-prepared
            for prep_on,cook_on,capacity,knowledge,permission in product((0,1),repeat=5):
                # Oracle: direct task priority logic.
                free=capacity
                raw2=raw;prep2=prepared;fin2=finished
                if prep_on and free and raw2:
                    raw2-=1;prep2+=1;free-=1
                if cook_on and knowledge and permission and free and prepared:
                    prep2-=1;fin2+=1;free-=1
                # Reference numerical form uses original preparation state for cooking.
                u=min(raw,prep_on,capacity)
                v=min(prepared,cook_on,max(0,capacity-u),knowledge,permission)
                comp=(raw-u,prepared+u-v,finished+v)
                oracle=(raw2,prep2,fin2)
                rows.append({'raw':raw,'prepared':prepared,'finished':finished,
                  'prep_on':prep_on,'cook_on':cook_on,'shared_cap':capacity,
                  'recipe_present':knowledge,'authorized':permission,
                  'reference_result':'|'.join(map(str,comp)),
                  'oracle_result':'|'.join(map(str,oracle)),
                  'passed':comp==oracle and sum(comp)==3 and min(comp)>=0})
    assert len(rows)==320
    return rows
