#!/usr/bin/env python3
"""Matched finite-trace cost sensitivity, not a provider scheduler or qualification.

All durations, outcomes, admission and extra work are analyst supplied. No
random draws, network, writes or authority. Python 3.9+ standard library.
"""
import argparse
from fractions import Fraction
import math
import json
from pathlib import Path
import re
import sys


class Hold(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Hold(message)


def fields(obj, keys):
    require(isinstance(obj, dict) and set(obj) == set(keys.split()), 'unexpected schema')


def ident(value):
    require(isinstance(value, str) and 0 < len(value) <= 120 and value == value.strip(), 'invalid identity')
    return value


def seconds(value):
    require(type(value) is int and 0 <= value <= 10**9, 'invalid seconds')
    return value


def bounded(rows, low, high):
    require(isinstance(rows, list) and low <= len(rows) <= high, 'invalid list size')
    return rows


def index(rows, key):
    result = {}
    for row in rows:
        k = ident(row[key])
        require(k not in result, 'duplicate identity')
        result[k] = row
    return result


def member_cost(m):
    return m['gate_seconds'] + m['extra_seconds'] + (m['repair_gate_seconds'] if m['failed'] else 0)


def evaluate(doc):
    fields(doc, 'schema_version revision scenarios strategies')
    require(type(doc['schema_version']) is int and doc['schema_version'] == 1, 'unsupported schema')
    require(isinstance(doc['revision'], str) and re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', doc['revision']), 'exact revision required')
    scenarios = index(bounded(doc['scenarios'], 1, 100), 'id')
    inputs = {}
    for sid, scenario in scenarios.items():
        fields(scenario, 'id members')
        members = index(bounded(scenario['members'], 1, 100), 'id')
        for m in members.values():
            fields(m, 'id gate_seconds extra_seconds repair_gate_seconds post_seconds failed urgent')
            for key in ('gate_seconds', 'extra_seconds', 'repair_gate_seconds', 'post_seconds'):
                seconds(m[key])
            require(m['gate_seconds'] > 0 and type(m['failed']) is bool and type(m['urgent']) is bool, 'invalid member outcome')
            require(m['repair_gate_seconds'] > 0 if m['failed'] else m['repair_gate_seconds'] == 0, 'invalid repair cost')
        base = sum(member_cost(m) + m['post_seconds'] for m in members.values())
        inputs[sid] = (members, base)
    results = []
    for strategy in index(bounded(doc['strategies'], 1, 20), 'id').values():
        fields(strategy, 'id kind traces')
        kind = strategy['kind']
        require(kind in ('direct', 'batch', 'speculative'), 'unsupported strategy')
        traces = index(bounded(strategy['traces'], 1, 100), 'scenario')
        require(set(traces) == set(inputs), 'incomplete matched scenario set')
        rows = []
        all_waits = []
        for sid, (members, base) in inputs.items():
            trace = traces[sid]
            fields(trace, 'scenario groups')
            seen = set()
            # Postmerge obligations are deliberately charged once PER MEMBER.
            cost = sum(m['post_seconds'] for m in members.values())
            waits = []
            for group in bounded(trace['groups'], 1, 100):
                fields(group, 'members admitted composite_seconds extra_seconds waits_seconds')
                mids = bounded(group['members'], 1, 100)
                require(all(isinstance(x, str) and x in members and x not in seen for x in mids) and len(set(mids)) == len(mids), 'duplicate or foreign member')
                seen.update(mids)
                require(type(group['admitted']) is bool and group['admitted'], 'group admission unproven')
                extra = seconds(group['extra_seconds'])
                w = group['waits_seconds']
                require(isinstance(w, dict) and set(w) == set(mids), 'incomplete member waits')
                waits.extend(seconds(w[x]) for x in mids)
                require(all(not members[x]['urgent'] or (len(mids) == 1 and w[x] == 0 and extra == 0) for x in mids), 'urgent bypass violated')
                if len(mids) == 1:
                    require(group['composite_seconds'] is None, 'singleton must use direct gate')
                    require(kind != 'direct' or (extra == 0 and w[mids[0]] == 0), 'direct identity mismatch')
                    require(kind != 'batch' or extra == 0, 'singleton batch extra unsupported')
                    cost += member_cost(members[mids[0]]) + extra
                else:
                    require(kind == 'batch', 'only batch may combine members')
                    composite = seconds(group['composite_seconds'])
                    require(composite > 0, 'complete composite gate cost required')
                    cost += composite + extra
                    if any(members[x]['failed'] for x in mids):
                        # Failed composite is split; every member owes a full gate.
                        cost += sum(member_cost(members[x]) for x in mids)
            require(seen == set(members), 'missing matched member')
            all_waits.extend(waits)
            rows.append(dict(scenario=sid, baseline_seconds=base, modeled_seconds=cost, delta_seconds=cost-base, member_wait_seconds=waits))
        base_total = sum(r['baseline_seconds'] for r in rows)
        total = sum(r['modeled_seconds'] for r in rows)
        results.append(dict(id=strategy['id'], kind=kind, traces=rows, baseline_seconds=base_total, modeled_seconds=total, delta_seconds=total-base_total, fraction_traces_lower_compute=sum(r['delta_seconds'] < 0 for r in rows)/len(rows), mean_member_wait_seconds=sum(all_waits)/len(all_waits), maximum_member_wait_seconds=max(all_waits)))
    return dict(status='MODELED_MATCHED_TRACES', revision=doc['revision'], strategies=results, observed_savings=None, provider_semantics_verified=False, qualification_authorized=False, assumptions=['equal trace weight; cost totals weight by work', 'fixed exogenous member outcomes', 'composite costs and extra work are supplied estimates', 'all postmerge obligations per member', 'no capacity, causal failure, temporal overlap or throughput model'])


def schedule_pool(tasks, slots):
    """Deterministic non-preemptive, work-conserving single-slot task model."""
    import heapq
    children={k:[] for k in tasks}
    pending={k:len(v['deps']) for k,v in tasks.items()}
    release={k:v['release'] for k,v in tasks.items()}
    future=[]; ready=[]; running=[]; finished={}; starts={}
    for k,v in tasks.items():
        for dep in v['deps']:
            require(dep in tasks,'cross-pool or missing task dependency')
            children[dep].append(k)
        if not pending[k]:
            heapq.heappush(future,(release[k],k))
    now=0
    while len(finished)<len(tasks):
        while running and running[0][0]<=now:
            end,k=heapq.heappop(running)
            finished[k]=end
            for child in children[k]:
                release[child]=max(release[child],end)
                pending[child]-=1
                if not pending[child]:
                    heapq.heappush(future,(release[child],child))
        while future and future[0][0]<=now:
            at,k=heapq.heappop(future)
            heapq.heappush(ready,(not tasks[k]['urgent'],at,k))
        while ready and len(running)<slots:
            _,at,k=heapq.heappop(ready)
            starts[k]=(now,now-at)
            heapq.heappush(running,(now+tasks[k]['seconds'],k))
        if len(finished)==len(tasks): break
        events=([running[0][0]] if running else [])+([future[0][0]] if future else [])
        require(bool(events),'unresolved task dependency')
        now=min(events)
    return finished,starts


def capacity_evaluate(doc):
    """Schedule the existing matched accounting model, not a provider emulator."""
    fields(doc,'schema_version matched capacity')
    require(type(doc['schema_version']) is int and doc['schema_version']==2,'unsupported capacity schema')
    matched=doc['matched']
    # A deliberately bounded deterministic experiment; no random draws.
    bounded(matched['scenarios'],1,20); bounded(matched['strategies'],2,10)
    accounting=evaluate(matched)
    scenarios=index(matched['scenarios'],'id')
    capacity=index(bounded(doc['capacity'],1,20),'scenario')
    require(set(capacity)==set(scenarios),'missing capacity scenario')
    inputs={}
    for sid,scenario in scenarios.items():
        c=capacity[sid]
        fields(c,'scenario pools members')
        pools=index(bounded(c['pools'],1,20),'id')
        for p in pools.values():
            fields(p,'id slots')
            require(type(p['slots']) is int and 1<=p['slots']<=100,'invalid pool slots')
        members=index(scenario['members'],'id')
        timing=index(bounded(c['members'],1,100),'id')
        require(set(timing)==set(members),'missing capacity member')
        for row in timing.values():
            fields(row,'id arrival_seconds pool')
            seconds(row['arrival_seconds'])
            require(ident(row['pool']) in pools,'unknown runner pool')
        inputs[sid]=(members,timing,pools)
    outputs=[]
    for strategy,account in zip(matched['strategies'],accounting['strategies']):
        traces=index(strategy['traces'],'scenario')
        rows=[]
        for sid,(members,timing,pools) in inputs.items():
            tasks={}; gate_done={}; lifecycle_done={}; failures=[]; staging={}
            extra_work=0; failed_composite_work=0
            def add(pool,kind,duration,release,deps,urgent):
                # Zero-duration tasks preserve ordering, never charge slots.
                k=len(tasks)
                tasks[k]=dict(pool=pool,kind=kind,seconds=duration,release=release,
                              deps=deps,urgent=urgent)
                return k
            for group in traces[sid]['groups']:
                mids=group['members']
                pool=timing[mids[0]]['pool']
                require(all(timing[x]['pool']==pool for x in mids),'composite crosses runner pools')
                releases={timing[x]['arrival_seconds']+group['waits_seconds'][x] for x in mids}
                require(len(releases)==1,'inconsistent group release time')
                at=releases.pop()
                for x in mids: staging[x]=group['waits_seconds'][x]
                urgent=any(members[x]['urgent'] for x in mids)
                dep=[]
                if group['extra_seconds']:
                    extra_work+=group['extra_seconds']
                    dep=[add(pool,'strategy-extra',group['extra_seconds'],at,[],urgent)]
                if len(mids)>1:
                    composite=add(pool,'composite',group['composite_seconds'],at,dep,urgent)
                    if any(members[x]['failed'] for x in mids):
                        failures.append(composite)
                        failed_composite_work+=group['composite_seconds']
                        dep=[composite]
                    else:
                        for x in mids:
                            gate_done[x]=composite
                            lifecycle_done[x]=add(pool,'post',members[x]['post_seconds'],at,[composite],urgent)
                        continue
                for x in mids:
                    member=members[x]
                    first=add(pool,'gate',member['gate_seconds']+member['extra_seconds'],at,dep,member['urgent'])
                    done=first
                    if member['failed']:
                        failures.append(first)
                        done=add(pool,'repair',member['repair_gate_seconds'],at,[first],member['urgent'])
                    gate_done[x]=done
                    lifecycle_done[x]=add(pool,'post',member['post_seconds'],at,[done],member['urgent'])
            # Same accounting as v1: every postmerge obligation remains charged.
            modeled=sum(task['seconds'] for task in tasks.values())
            reference=next(r['modeled_seconds'] for r in account['traces'] if r['scenario']==sid)
            require(modeled==reference,'capacity and matched accounting disagree')
            finished={}; starts={}
            pool_rows=[]
            for pool,p in pools.items():
                assigned={k:v for k,v in tasks.items() if v['pool']==pool}
                end,begin=schedule_pool(assigned,p['slots'])
                finished.update(end); starts.update(begin)
                pool_rows.append(dict(pool=pool,slots=p['slots'],
                                      modeled_runner_seconds=sum(v['seconds'] for v in assigned.values()),
                                      modeled_queue_seconds=sum(q for _,q in begin.values())))
            member_rows=[]
            for x in members:
                arrived=timing[x]['arrival_seconds']
                member_rows.append(dict(member=x,staging_seconds=staging[x],
                                        modeled_gate_latency_seconds=finished[gate_done[x]]-arrived,
                                        modeled_lifecycle_latency_seconds=finished[lifecycle_done[x]]-arrived,
                                        urgent=members[x]['urgent']))
            rows.append(dict(scenario=sid,modeled_runner_seconds=modeled,
                             modeled_queue_seconds=sum(q for _,q in starts.values()),
                             modeled_failed_composite_seconds=failed_composite_work,
                             supplied_strategy_extra_seconds=extra_work,
                             modeled_first_failure_at_seconds=min((finished[k] for k in failures),default=None),
                             modeled_lifecycle_makespan_seconds=max(finished.values())-min(r['arrival_seconds'] for r in timing.values()),
                             members=member_rows,pools=pool_rows))
        outputs.append(dict(id=strategy['id'],kind=strategy['kind'],traces=rows))
    direct=[x for x in outputs if x['kind']=='direct']
    require(len(direct)==1,'exactly one direct comparator required')
    baseline={x['scenario']:x for x in direct[0]['traces']}
    for strategy in outputs:
        for row in strategy['traces']:
            b=baseline[row['scenario']]
            row['delta_runner_seconds']=row['modeled_runner_seconds']-b['modeled_runner_seconds']
            row['delta_lifecycle_makespan_seconds']=row['modeled_lifecycle_makespan_seconds']-b['modeled_lifecycle_makespan_seconds']
            previous={x['member']:x for x in b['members']}
            for member in row['members']:
                member['delta_gate_latency_seconds']=member['modeled_gate_latency_seconds']-previous[member['member']]['modeled_gate_latency_seconds']
    return dict(status='MODELED_MATCHED_CAPACITY',revision=matched['revision'],strategies=outputs,
                observed_savings=None,provider_semantics_verified=False,qualification_authorized=False,
                assumptions=['fixed finite trace and fixed pools shared by strategies',
                             'each aggregate duration occupies one slot serially; not a parallel job graph',
                             'urgent priority only among ready tasks; no preemption',
                             'strategy extra work serialized before gate; not a speculative overlap predictor',
                             'zero repair and dispatch delay outside supplied durations',
                             'postmerge work begins after modeled gate, not actual merge',
                             'no price, external arrivals, capacity changes, causal failure or throughput proof'])


def elapsed_invalidation(doc):
    """Matched direct/speculative sensitivity; elapsed windows never use compute."""
    fields(doc,'schema_version matched windows')
    require(type(doc['schema_version']) is int and doc['schema_version']==3,'unsupported elapsed schema')
    matched=doc['matched']
    accounting=evaluate(matched)
    strategies=matched['strategies']
    require(len(strategies)==2 and {s['kind'] for s in strategies}=={'direct','speculative'},
            'exactly one direct and one speculative strategy required')
    spec=next(s for s in strategies if s['kind']=='speculative')
    trace_map=index(spec['traces'],'scenario')
    baseline=next(s for s in accounting['strategies'] if s['kind']=='direct')
    direct={r['scenario']:r['modeled_seconds'] for r in baseline['traces']}
    windows=index(bounded(doc['windows'],1,100),'scenario')
    require(set(windows)==set(direct),'elapsed scenario coverage mismatch')
    rows=[]
    for scenario in matched['scenarios']:
        sid=scenario['id'];w=windows[sid]
        fields(w,'scenario basis ancestry_complete members')
        require(w['basis'] in ('arrival-plus-span-proxy','historical-half-open'),
                'elapsed basis required')
        require(w['ancestry_complete'] is True,'independent ancestry coverage required')
        members=index(scenario['members'],'id')
        timing=index(bounded(w['members'],1,100),'id')
        require(set(timing)==set(members),'elapsed member coverage mismatch')
        order={m['id']:i for i,m in enumerate(scenario['members'])}
        waits={}
        for g in trace_map[sid]['groups']:
            require(len(g['members'])==1 and g['extra_seconds']==0,
                    'explicit speculative extra would double-count invalidation')
            waits.update(g['waits_seconds'])
        intervals={};ancestry={}
        for k,t in timing.items():
            fields(t,'id arrival_seconds span_seconds start_seconds end_seconds predecessors')
            arrival=seconds(t['arrival_seconds'])
            release=arrival+waits[k]
            if w['basis']=='arrival-plus-span-proxy':
                require(t['start_seconds'] is None and t['end_seconds'] is None,
                        'proxy cannot mix historical windows')
                span=seconds(t['span_seconds'])
                require(span>0,'positive elapsed span required')
                start,end=release,release+span
            else:
                require(t['span_seconds'] is None,'historical window cannot mix proxy span')
                start,end=seconds(t['start_seconds']),seconds(t['end_seconds'])
                require(release<=start<end,'historical window before admission or empty')
            parents=t['predecessors']
            require(isinstance(parents,list) and len(parents)<=100 and
                    all(isinstance(x,str) and x in members and order[x]<order[k] for x in parents)
                    and len(set(parents))==len(parents),'invalid predecessor inventory')
            require(not parents or not members[k]['urgent'],'urgent bypass has speculative dependencies')
            require(all(not members[x]['urgent'] for x in parents),'urgent bypass used as predecessor')
            intervals[k]=(start,end);ancestry[k]=set(parents)
        # Input lists ALL speculative ancestors, not only immediate parents.
        # Reject an omitted transitive dependency instead of undercharging.
        for k,parents in ancestry.items():
            require(all(ancestry[x]<=parents for x in parents),'incomplete transitive predecessor inventory')
        edges=[];invalidations=[]
        for k,parents in sorted(ancestry.items()):
            lo,hi=intervals[k]
            for x in sorted(parents):
                a,b=intervals[x]
                if max(a,lo)<min(b,hi):
                    edge=dict(predecessor=x,successor=k)
                    edges.append(edge)
                    if members[x]['failed']:invalidations.append(edge)
        targets={e['successor'] for e in invalidations}
        # Full successor gate plus its fixed gate overhead; do not charge
        # postmerge work again. Both assumptions use the identical edges.
        rerun={k:members[k]['gate_seconds']+members[k]['extra_seconds'] for k in members}
        per_edge=sum(rerun[e['successor']] for e in invalidations)
        coalesced=sum(rerun[k] for k in targets)
        base=direct[sid]
        rows.append(dict(scenario=sid,elapsed_basis=w['basis'],
                         windows=[dict(member=k,start_seconds=a,end_seconds=b)
                                  for k,(a,b) in sorted(intervals.items())],
                         overlap_edges=edges,failed_predecessor_edges=invalidations,
                         invalidated_members=sorted(targets),direct_runner_seconds=base,
                         per_edge=dict(additional_full_gates=len(invalidations),
                             additional_runner_seconds=per_edge,modeled_runner_seconds=base+per_edge),
                         coalesced=dict(additional_full_gates=len(targets),
                             additional_runner_seconds=coalesced,modeled_runner_seconds=base+coalesced)))
    return dict(status='MODELED_MATCHED_ELAPSED_INVALIDATION',revision=matched['revision'],
                traces=rows,observed_savings=None,provider_semantics_verified=False,
                qualification_authorized=False,actual_invalidation_verified=False,
                assumptions=['matched finite member outcomes and fixed initial/repair/post costs',
                             'half-open elapsed overlap only on independently declared speculative ancestry',
                             'per-edge and coalesced are distinct charging assumptions, not upper/lower proof',
                             'full successor rerun gate and gate overhead; no extra postmerge charge',
                             'no cancellation credit, cascading rerun windows, capacity or queue-delay prediction',
                             'direct gating default; no universal threshold'])


def distribution(values):
    """Finite empirical distribution, not an inferred population confidence interval."""
    if not values:
        return None
    values=sorted(values)
    n=len(values)
    return dict(count=n,mean=sum(values)/n,minimum=values[0],maximum=values[-1],
                p95=values[(95*n+99)//100-1],
                population_stddev=math.sqrt(sum((x-sum(values)/n)**2 for x in values)/n))


def rational(value):
    return dict(numerator=value.numerator,denominator=value.denominator)


def governed_batching(doc):
    """FR-10/11/12: finite matched scenarios with explicit custody and resolution."""
    fields(doc,'schema_version matched input_basis evidence scenarios plans')
    require(type(doc['schema_version']) is int and doc['schema_version']==4,'unsupported governed batching schema')
    require(doc['input_basis'] in ('attributed-member','cohort-proxy','synthetic-sensitivity'),
            'explicit failure input basis required')
    ident(doc['evidence'])
    matched=doc['matched']
    reference=evaluate(matched)
    strategies=index(matched['strategies'],'id')
    require(sum(s['kind']=='direct' for s in strategies.values())==1 and
            all(s['kind'] in ('direct','batch') for s in strategies.values()),
            'one direct comparator; use elapsed mode for speculation')
    scenarios=index(matched['scenarios'],'id')
    evidence=index(bounded(doc['scenarios'],1,100),'scenario')
    require(set(evidence)==set(scenarios),'matched cause scenario coverage mismatch')
    def identities(v):
        require(isinstance(v,list) and len(v)<=512 and all(isinstance(x,str) and ident(x) for x in v)
                and len(set(v))==len(v),'invalid obligation identities')
        return set(v)
    def tree(value):
        require(isinstance(value,str) and re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}',value),
                'exact tree required')
        return value
    frozen={}
    for sid,sc in scenarios.items():
        ev=evidence[sid];fields(ev,'scenario members incidents')
        members=index(sc['members'],'id')
        causes=index(bounded(ev['members'],1,100),'id')
        require(set(causes)==set(members),'failure attribution coverage mismatch')
        for k,c in causes.items():
            fields(c,'id cause evidence gate_obligations post_obligations')
            require(c['cause'] in ('none','deterministic','infrastructure','conflict','unknown'),
                    'invalid failure cause')
            require((c['cause']!='none')==members[k]['failed'],'cause disagrees with matched outcome')
            ident(c['evidence'])
            require(identities(c['gate_obligations']),'complete gate obligation roster required')
            identities(c['post_obligations'])
            if doc['input_basis']=='attributed-member':
                require(c['cause']!='unknown','unattributed member failure')
        incidents=index(bounded(ev['incidents'],0,512),'id')
        for inc in incidents.values():
            fields(inc,'id kind affected_members evidence')
            require(inc['kind'] in ('conflict','invalidation','infrastructure'),'invalid incident kind')
            affected=identities(inc['affected_members'])
            require(affected and affected<=set(members),'foreign incident members')
            ident(inc['evidence'])
        frozen[sid]=(members,causes,incidents)
    plans=index(bounded(doc['plans'],1,20),'strategy')
    require(set(plans)==set(strategies),'strategy plan coverage mismatch')
    outputs=[]
    for key,s in strategies.items():
        plan=plans[key];fields(plan,'strategy traces')
        traces=index(bounded(plan['traces'],1,100),'scenario')
        require(set(traces)==set(scenarios),'strategy scenario coverage mismatch')
        legacy={x['scenario']:x for x in s['traces']}
        rows=[];all_wait=[];batched_wait=[]
        for sid,(members,causes,incidents) in frozen.items():
            t=traces[sid];fields(t,'scenario groups incident_effects')
            groups=legacy[sid]['groups']
            group_keys={tuple(sorted(g['members'])):g for g in groups}
            receipts={}
            for g in bounded(t['groups'],0,100):
                fields(g,'members tree gate_obligations evidence resolution resolution_tree resolution_seconds resolution_obligations post_policy post_seconds post_obligations')
                mids=tuple(sorted(identities(g['members'])))
                require(len(mids)>1 and mids in group_keys and mids not in receipts,'foreign or duplicate composite receipt')
                receipts[mids]=g
            require(set(receipts)=={k for k in group_keys if len(k)>1},'composite receipt coverage mismatch')
            # Every exogenous incident must be considered by every policy.
            effects=index(bounded(t['incident_effects'],0,512),'id')
            require(set(effects)==set(incidents),'matched incident coverage mismatch')
            charges={k:0 for k in group_keys}
            for i,e in effects.items():
                fields(e,'id charges reason')
                ident(e['reason'])
                used=set()
                for c in bounded(e['charges'],0,100):
                    fields(c,'members seconds')
                    k=tuple(sorted(identities(c['members'])))
                    require(k in group_keys and k not in used and
                            set(k)&set(incidents[i]['affected_members']),
                            'incident charge outside affected group')
                    charge=seconds(c['seconds']);require(charge>0,'positive incident charge required')
                    used.add(k);charges[k]+=charge
            cost=0;post_cost=0;resolution_cost=0;composites=[]
            for mids,g in group_keys.items():
                require(charges[mids]==g['extra_seconds'],'incident and group extra accounting mismatch')
                wait=[g['waits_seconds'][x] for x in mids]
                all_wait.extend(wait)
                if len(mids)==1:
                    x=mids[0];cost+=member_cost(members[x])+charges[mids]
                    post_cost+=members[x]['post_seconds']
                    continue
                batched_wait.extend(wait)
                c=receipts[mids];tree(c['tree']);ident(c['evidence'])
                required=set().union(*(set(causes[x]['gate_obligations']) for x in mids))
                require(identities(c['gate_obligations'])==required,'composite gate obligation mismatch')
                cost+=g['composite_seconds']+charges[mids]
                failed=any(members[x]['failed'] for x in mids)
                resolution=c['resolution']
                require(resolution in ('none','split-full','retry-composite'),'unknown composite resolution')
                require((resolution!='none')==failed,'failed composite resolution missing or spurious')
                if resolution=='retry-composite':
                    tree(c['resolution_tree'])
                    require(identities(c['resolution_obligations'])==required and
                            seconds(c['resolution_seconds'])>0,'full composite retry required')
                    require(c['resolution_tree']!=c['tree'] or all(
                        causes[x]['cause']=='infrastructure' for x in mids if members[x]['failed']),
                        'non-infrastructure repair requires new composite tree')
                    rc=c['resolution_seconds']
                else:
                    require(c['resolution_tree'] is None and c['resolution_seconds'] is None and
                            c['resolution_obligations']==[],'unexpected resolution receipt')
                    rc=sum(member_cost(members[x]) for x in mids) if failed else 0
                resolution_cost+=rc;cost+=rc
                expected_post=set().union(*(set(causes[x]['post_obligations']) for x in mids))
                require(identities(c['post_obligations'])==expected_post,'postmerge obligation mismatch')
                require(c['post_policy'] in ('per-member','per-composite'),'unknown postmerge policy')
                if c['post_policy']=='per-member':
                    require(c['post_seconds'] is None,'per-member post cost comes from frozen members')
                    post_cost+=sum(members[x]['post_seconds'] for x in mids)
                else:
                    require(not failed,'failed composite cannot assume shared postmerge execution')
                    post=seconds(c['post_seconds'])
                    require(post>0 or not expected_post,'shared postmerge cost missing')
                    post_cost+=post
                composites.append(dict(members=list(mids),tree=c['tree'],resolution=resolution,
                                       resolution_runner_seconds=rc,post_policy=c['post_policy']))
            base=next(x['baseline_seconds'] for x in reference['strategies'][0]['traces'] if x['scenario']==sid)
            total=cost+post_cost
            rows.append(dict(scenario=sid,baseline_seconds=base,modeled_seconds=total,
                             delta_seconds=total-base,postmerge_seconds=post_cost,
                             resolution_seconds=resolution_cost,composites=composites))
        deltas=[x['delta_seconds'] for x in rows]
        ratios=[Fraction(x['modeled_seconds'],x['baseline_seconds']) for x in rows]
        n=len(rows)
        outputs.append(dict(id=key,kind=s['kind'],traces=rows,
            compute_delta_seconds=distribution(deltas),
            win_tie_loss=dict(wins=sum(x<0 for x in deltas),ties=sum(x==0 for x in deltas),
                              losses=sum(x>0 for x in deltas),trials=n,
                              win_fraction=sum(x<0 for x in deltas)/n,
                              tie_fraction=sum(x==0 for x in deltas)/n,
                              loss_fraction=sum(x>0 for x in deltas)/n),
            mean_trial_cost_ratio=rational(sum(ratios,Fraction(0))/n),
            ratio_of_mean_costs=rational(Fraction(sum(x['modeled_seconds'] for x in rows),
                                                     sum(x['baseline_seconds'] for x in rows))),
            staging_all_members_seconds=distribution(all_wait),
            staging_batched_members_seconds=distribution(batched_wait)))
    return dict(status='GOVERNED_MATCHED_BATCHING_AS_SUPPLIED',revision=matched['revision'],
                input_basis=doc['input_basis'],strategies=outputs,
                recommendation='DIRECT_DEFAULT_UNTIL_INDEPENDENT_VALIDATION',
                proxy_caveat=doc['input_basis']!='attributed-member',
                assumptions=['equal-weight finite matched scenarios, not inferred probability distribution',
                             'common member outcomes and incident roster; policy-specific effects as supplied',
                             'nearest-rank p95 and population standard deviation of finite traces',
                             'complete composite gate and declared resolution/postmerge policy',
                             'tree and obligation evidence declared, not authenticated'],
                actual_savings=None,composite_custody_authenticated=False,
                failure_attribution_authenticated=False,qualification_authorized=False)


def unique(pairs):
    result = {}
    for k,v in pairs:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', required=True, type=Path)
    args = p.parse_args()
    path = args.input.absolute()
    require(path.is_file() and path.stat().st_size <= 4*1024*1024 and not any(x.is_symlink() for x in (path,*path.parents)), 'unsafe or oversized input')
    with path.open(encoding='utf-8') as f:
        doc = json.load(f, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(Hold('nonfinite JSON')))
    version=doc.get('schema_version') if isinstance(doc,dict) else None
    result=(governed_batching(doc) if version==4 else
            elapsed_invalidation(doc) if version==3 else
            capacity_evaluate(doc) if version==2 else evaluate(doc))
    print(json.dumps(result,sort_keys=True,allow_nan=False))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as err:
        print('CI_MATCHED_STRATEGY_HOLD: '+str(err), file=sys.stderr)
        sys.exit(2)
