"""Reusable annual LBO functions extracted without formula changes."""
from datetime import date


def general_lbo_preflight(inputs):
    """Normalize the shared annual contract; absence/null never becomes numeric zero."""
    from decimal import Decimal
    if not isinstance(inputs, dict) or inputs.get('analysis_type') != 'general-lbo-v1' or type(inputs.get('model_version')) is not int or inputs['model_version'] != 3:
        raise ValueError('Explicit general-lbo-v1 / integer model_version 3 required')
    allowed = {'analysis_type','model_version','holding_periods','currency','units','authority','assumptions','operating_context','ebitda_definition','time_basis','dates','transaction','opening_nwc','annual','tax_method','tranches','sweep_fraction','covenant_policy','covenants','exit','terminal_settlement'}
    if set(inputs)-allowed: raise ValueError('Unsupported general LBO fields: '+str(sorted(set(inputs)-allowed)))
    n=inputs.get('holding_periods')
    if type(n) is not int or n<1: raise ValueError('Positive integer annual holding_periods required')
    if inputs.get('units')!='millions' or not isinstance(inputs.get('currency'),str) or len(inputs['currency'])!=3 or not inputs['currency'].isascii() or not inputs['currency'].isalpha() or not inputs['currency'].isupper():
        raise ValueError('Explicit single currency and units millions required')
    if not isinstance(inputs.get('authority'),str) or not inputs['authority'].strip() or not isinstance(inputs.get('assumptions'),list) or not inputs['assumptions'] or any(not isinstance(x,str) or not x.strip() for x in inputs['assumptions']) or not isinstance(inputs.get('ebitda_definition'),str) or not inputs['ebitda_definition'].strip():
        raise ValueError('Authority, assumptions and comparable EBITDA definition required')
    missing=[];inventory={}
    def number(obj,key,path,signed=False,rate=False,needed=True):
        if not isinstance(obj,dict): raise ValueError('Object required: '+path)
        value=obj.get(key);inventory[path]={'state':'ABSENT' if key not in obj else 'NULL' if value is None else 'VALUE','value':value}
        if value is None:
            if needed:missing.append(path)
            return None
        if not isinstance(value,str): raise ValueError('Decimal string or explicit null required: '+path)
        try:v=Decimal(value)
        except Exception as exc:raise ValueError('Invalid decimal: '+path) from exc
        if not v.is_finite() or (not signed and v<0) or (rate and not 0<=v<=1):raise ValueError('Invalid number/rate: '+path)
        return v
    time=inputs.get('time_basis');dates=inputs.get('dates');fractions=None
    if time=='SYNTHETIC_ANNUAL':
        if 'dates' not in inputs or dates is not None:raise ValueError('Synthetic annual requires explicit dates null; no fabricated calendar')
        fractions=[Decimal(1)]*n
    elif time=='ACTUAL_365':
        if dates is None:missing.append('dates');inventory['dates']={'state':'ABSENT' if 'dates' not in inputs else 'NULL','value':None}
        else:
            if not isinstance(dates,list) or len(dates)!=n+1:raise ValueError('Actual dates require N+1 boundaries')
            ds=[date.fromisoformat(x) for x in dates]
            if any(d.isoformat()!=raw for d,raw in zip(ds,dates)) or any(y<=x for x,y in zip(ds,ds[1:])):raise ValueError('Strict chronological ISO date boundaries required')
            fractions=[Decimal((y-x).days)/365 for x,y in zip(ds,ds[1:])]
    else:raise ValueError('Explicit SYNTHETIC_ANNUAL or ACTUAL_365 required')
    tx=inputs.get('transaction')
    if tx is None:tx={}
    names=('entry_ev','existing_debt','existing_cash','entry_fees','opening_cash','minimum_cash','other_equity','sponsor_exit_ownership')
    if not isinstance(tx,dict) or set(tx)-set(names):raise ValueError('Invalid transaction fields')
    tx={k:number(tx,k,'transaction.'+k,rate=k=='sponsor_exit_ownership') for k in names}
    opening=number(inputs,'opening_nwc','opening_nwc',signed=True)
    sweep=number(inputs,'sweep_fraction','sweep_fraction',rate=True)
    tax=inputs.get('tax_method')
    if tax not in ('PROVIDED','SIMPLE_PROXY'):raise ValueError('Explicit cash-tax method required')
    annual=inputs.get('annual')
    if not isinstance(annual,list) or len(annual)!=n:raise ValueError('N normalized annual operating rows required')
    parsed=[];anames={'ebitda','da','cash_adjustments','capex','ending_nwc','cash_tax','tax_rate'}
    for i,row in enumerate(annual):
        if not isinstance(row,dict) or set(row)-anames:raise ValueError('Invalid annual operating fields')
        if tax=='SIMPLE_PROXY' and row.get('cash_tax') is not None:raise ValueError('Proxy tax rejects a simultaneous provided tax amount')
        parsed.append({k:number(row,k,f'annual.{i+1}.{k}',signed=k in ('ebitda','cash_adjustments','ending_nwc'),rate=k=='tax_rate',needed=k not in ('cash_tax','tax_rate','da') or k==('cash_tax' if tax=='PROVIDED' else 'tax_rate') or (k=='da' and tax=='SIMPLE_PROXY')) for k in anames})
    tr=inputs.get('tranches');tranches=None
    if tr is None:missing.append('tranches');inventory['tranches']={'state':'ABSENT' if 'tranches' not in inputs else 'NULL','value':None}
    else:
        if not isinstance(tr,list):raise ValueError('Explicit tranche list or null required')
        tranches=[];ids=set();priorities=set()
        for t in tr:
            required={'id','kind','initial_balance','limit','rates','amortization_rate','priority','maturity_period'}
            if not isinstance(t,dict) or set(t)-required or not isinstance(t.get('id'),str) or not t['id'] or t['id'] in ids:raise ValueError('Invalid/duplicate tranche identity')
            if t.get('kind') is not None and t['kind'] not in ('TERM','REVOLVER'):raise ValueError('Invalid tranche kind')
            for field in ('priority','maturity_period'):
                if t.get(field) is not None and (type(t[field]) is not int or t[field]<1):raise ValueError('Invalid tranche priority/maturity')
            if t.get('priority') is not None and t['priority'] in priorities:raise ValueError('Duplicate tranche priority')
            ids.add(t['id']);priorities.add(t.get('priority'));p={k:t.get(k) for k in ('id','kind','priority','maturity_period')};prefix='tranches.'+t['id']
            for field in ('kind','priority','maturity_period'):
                if t.get(field) is None:missing.append(prefix+'.'+field)
                inventory[prefix+'.'+field]={'state':'ABSENT' if field not in t else 'NULL' if t[field] is None else 'VALUE','value':t.get(field)}
            for k in ('initial_balance','limit','amortization_rate'):p[k]=number(t,k,prefix+'.'+k,rate=k=='amortization_rate')
            rates=t.get('rates');inventory[prefix+'.rates']={'state':'ABSENT' if 'rates' not in t else 'NULL' if rates is None else 'VALUE','value':rates}
            if rates is None:rates=[None]*n
            if not isinstance(rates,list) or len(rates)!=n:raise ValueError('N tranche rates required')
            p['rates']=[number({'rate':v},'rate',prefix+f'.rates.{i+1}',rate=True) for i,v in enumerate(rates)]
            if p['initial_balance'] is not None and p['limit'] is not None:
                if p['initial_balance']>p['limit'] or (p['kind']=='TERM' and p['initial_balance']!=p['limit']):raise ValueError('Tranche funded amount/capacity invalid')
            tranches.append(p)
        if all(t['priority'] is not None for t in tranches):tranches.sort(key=lambda t:t['priority'])
    policy=inputs.get('covenant_policy');cov=inputs.get('covenants')
    if policy not in ('NOT_MODELED','REQUIRED'):raise ValueError('Explicit covenant policy required')
    if policy=='NOT_MODELED' and cov!=[]:raise ValueError('NOT_MODELED requires explicit empty covenant list')
    if cov is None:missing.append('covenants');cov=[]
    if not isinstance(cov,list):raise ValueError('Covenant list required')
    screens=[]
    for i,c in enumerate(cov):
        if not isinstance(c,dict) or set(c)!={'metric','operator','limits','definition'} or c['metric'] not in ('GROSS_LEVERAGE','NET_LEVERAGE','INTEREST_COVERAGE') or c['operator'] not in ('MAX','MIN') or not c['definition'] or not isinstance(c['limits'],list) or len(c['limits'])!=n:raise ValueError('Invalid supplied covenant screen')
        screens.append({**c,'limits':[number({'limit':x},'limit',f'covenants.{i}.{j}',signed=True) for j,x in enumerate(c['limits'])]})
    ex=inputs.get('exit')
    if ex is None:ex={}
    if not isinstance(ex,dict) or set(ex)-{'multiple','costs'}:raise ValueError('Invalid exit fields')
    ex={k:number(ex,k,'exit.'+k) for k in ('multiple','costs')}
    settlement=None;timing_ready=True
    if 'terminal_settlement' in inputs:
        settlement=inputs['terminal_settlement']
        fields={'convention','timing_status','authority','eligible_tranche_ids'}
        if not isinstance(settlement,dict) or set(settlement)-fields or settlement.get('convention') not in ('MATURITY_BEFORE_EXIT','SETTLEMENT_AT_EXIT_CLOSING'):
            raise ValueError('Explicit valid terminal settlement convention/object required')
        for field in ('timing_status','authority','eligible_tranche_ids'):
            value=settlement.get(field);inventory['exit.terminal_settlement.'+field]={'state':'ABSENT' if field not in settlement else 'NULL' if value is None else 'VALUE','value':value}
        status=settlement.get('timing_status');authority=settlement.get('authority');eligible=settlement.get('eligible_tranche_ids')
        if status is not None and status not in ('DOCUMENTED_ORDER','APPROVED_HYPOTHETICAL','UNRESOLVED'):raise ValueError('Invalid terminal timing status')
        if authority is not None and not isinstance(authority,str):raise ValueError('Timing authority must be a reference string or null')
        if eligible is not None and (not isinstance(eligible,list) or any(not isinstance(x,str) for x in eligible) or len(set(eligible))!=len(eligible)):
            raise ValueError('Explicit unique eligible tranche IDs required')
        if eligible is not None and tranches is not None and set(eligible)-{t['id'] for t in tranches}:raise ValueError('Unknown eligible settlement tranche')
        for field,unresolved in [('timing_status',status in (None,'UNRESOLVED')),('authority',not authority or not authority.strip()),('eligible_tranche_ids',eligible is None)]:
            if unresolved:missing.append('exit.terminal_settlement.'+field);timing_ready=False
        settlement={**settlement,'eligible_tranche_ids':eligible or []}
    return {'n':n,'transaction':tx,'annual':parsed,'opening_nwc':opening,'sweep':sweep,'tranches':tranches,'fractions':fractions,'exit':ex,'covenants':screens,'missing':missing,'inventory':inventory,'terminal_settlement':settlement,'timing_ready':timing_ready}


def calculate_general_lbo(inputs):
    """Shared annual corporate LBO core; no industry forecasts, company files or answers."""
    from decimal import Decimal,localcontext
    with localcontext() as ctx:
        ctx.prec=60
        p=general_lbo_preflight(inputs);n=p['n'];tx=p['transaction'];tr=p['tranches'];z=Decimal(0)
        ready=lambda values:all(x is not None for x in values)
        su={'purchase_equity':None,'uses':None,'new_debt':None,'other_equity':tx['other_equity'],'sponsor_equity':None,'sources':None}
        if ready(tx[k] for k in ('entry_ev','existing_debt','existing_cash','entry_fees','opening_cash','other_equity')) and tr is not None and ready(t['initial_balance'] for t in tr):
            purchase=tx['entry_ev']-tx['existing_debt']+tx['existing_cash']
            if purchase<0:raise ValueError('Negative purchase equity needs a separately approved restructuring')
            uses=purchase+tx['existing_debt']+tx['entry_fees']+tx['opening_cash'];new=sum((t['initial_balance'] for t in tr),z);sponsor=uses-new-tx['existing_cash']-tx['other_equity']
            if sponsor<=0:raise ValueError('Positive residual sponsor contribution required')
            su.update(purchase_equity=purchase,uses=uses,new_debt=new,sponsor_equity=sponsor,sources=new+tx['existing_cash']+tx['other_equity']+sponsor)
        financial_missing=[x for x in p['missing'] if x!='transaction.sponsor_exit_ownership' and not x.startswith(('exit.','covenants'))]
        finance_ready=not financial_missing and su['sources'] is not None
        operating_missing=[x for x in p['missing'] if x=='opening_nwc' or (x.startswith('annual.') and x.rsplit('.',1)[-1] in ('ebitda','cash_adjustments','capex','ending_nwc'))]
        op_status='PARTIAL' if operating_missing else 'CALCULATED'
        cash=tx['opening_cash'] if finance_ready else None;balances={t['id']:t['initial_balance'] for t in tr} if finance_ready else None
        gap=None;funding='FUNDED' if finance_ready else 'UNRESOLVED';blocked=list(p['missing']);nwc=p['opening_nwc'];schedule=[];screen_rows=[]
        if finance_ready and cash<tx['minimum_cash']:
            gap={'period':0,'funding_need':tx['minimum_cash']-cash};funding='FUNDING_GAP';cash=None;balances=None
        for i,op in enumerate(p['annual']):
            row={'period':i+1,'ebitda':op['ebitda'],'da':op['da'],'cash_adjustments':op['cash_adjustments'],'capex':op['capex'],'ending_nwc':op['ending_nwc'],'change_in_nwc':None if not ready((nwc,op['ending_nwc'])) else op['ending_nwc']-nwc,'beginning_cash':None,'beginning_debt':None,'interest':None,'cash_taxes':None,'cfo':None,'cash_available_before_principal':None,'available_liquidity':None,'mandatory_due':None,'draws':None,'repayment':None,'ending_cash':None,'ending_debt':None,'net_debt':None,'net_leverage':None,'funding_need':None,'tranches':[],'status':'BLOCKED_MISSING_FINANCIAL_INPUTS' if not finance_ready else 'BLOCKED_PRIOR_FUNDING'}
            nwc=op['ending_nwc']
            if balances is not None:
                fraction=p['fractions'][i];rows=[]
                for t in tr:
                    defer_terminal=(p['terminal_settlement'] is not None and p['timing_ready'] and p['terminal_settlement']['convention']=='SETTLEMENT_AT_EXIT_CLOSING' and i+1==n and t['maturity_period']==n and t['id'] in p['terminal_settlement']['eligible_tranche_ids'])
                    balance=balances[t['id']];due=balance if t['maturity_period']<=i+1 and not defer_terminal else min(balance,t['initial_balance']*t['amortization_rate']*fraction)
                    rows.append({'id':t['id'],'beginning_debt':balance,'interest':balance*t['rates'][i]*fraction,'mandatory_due':due,'draw':z,'mandatory_paid':z,'sweep':z,'ending_debt':None})
                interest=sum((r['interest'] for r in rows),z);tax=op['cash_tax'] if inputs['tax_method']=='PROVIDED' else max(z,op['ebitda']-op['da']-interest)*op['tax_rate']
                cfo=op['ebitda']+op['cash_adjustments']-interest-tax-row['change_in_nwc'];fcf=cfo-op['capex'];liquidity=cash+fcf;due=sum((r['mandatory_due'] for r in rows),z)
                needed=max(z,tx['minimum_cash']+due-liquidity)
                for t,r in zip(tr,rows):
                    if t['kind']=='REVOLVER' and t['maturity_period']>i+1:
                        r['draw']=min(t['limit']-r['beginning_debt'],needed);needed-=r['draw']
                draws=sum((r['draw'] for r in rows),z)
                row.update(beginning_cash=cash,beginning_debt=sum(balances.values(),z),interest=interest,cash_taxes=tax,cfo=cfo,cash_available_before_principal=fcf,available_liquidity=liquidity,mandatory_due=due,draws=draws,tranches=rows,funding_need=needed)
                if needed>0:
                    gap={'period':i+1,'funding_need':needed};funding='FUNDING_GAP';row.update(status='BLOCKED_FUNDING',debt_before_unresolved_response=sum(balances.values(),z)+draws,liquidity_before_unresolved_response=liquidity+draws,repayment=z);balances=None;cash=None
                else:
                    surplus=max(z,liquidity+draws-due-tx['minimum_cash'])*p['sweep']
                    for t,r in zip(tr,rows):
                        r['mandatory_paid']=r['mandatory_due'];r['sweep']=min(r['beginning_debt']+r['draw']-r['mandatory_paid'],surplus);surplus-=r['sweep'];r['ending_debt']=r['beginning_debt']+r['draw']-r['mandatory_paid']-r['sweep']
                    paid=sum((r['mandatory_paid']+r['sweep'] for r in rows),z);cash=liquidity+draws-paid;balances={r['id']:r['ending_debt'] for r in rows};debt=sum(balances.values(),z)
                    row.update(status='CALCULATED',repayment=paid,ending_cash=cash,ending_debt=debt,net_debt=debt-cash,net_leverage=(debt-cash)/op['ebitda'] if op['ebitda']>0 else None)
            for c in p['covenants']:
                value=None
                if row['status']=='CALCULATED':
                    if c['metric']=='INTEREST_COVERAGE':value=row['ebitda']/row['interest'] if row['interest']>0 else None
                    elif row['ebitda']>0:value=(row['ending_debt'] if c['metric']=='GROSS_LEVERAGE' else row['net_debt'])/row['ebitda']
                limit=c['limits'][i];status='BLOCKED' if value is None or limit is None else 'PASS' if (value<=limit if c['operator']=='MAX' else value>=limit) else 'BREACH'
                screen_rows.append({'period':i+1,'metric':c['metric'],'definition':c['definition'],'value':value,'limit':limit,'status':status})
            schedule.append(row)
        cov_ok=inputs['covenant_policy']=='NOT_MODELED' or bool(p['covenants']) and all(r['status']=='PASS' for r in screen_rows)
        if not cov_ok:blocked.append('Required covenant screens unresolved or breached; no waiver assumed')
        if gap:blocked.append('Funding gap: no financing response assumed')
        returns={k:None for k in ('exit_ev','exit_equity','sponsor_proceeds','moic','irr','holding_years')};rs='BLOCKED_MISSING_INPUTS'
        settlement=None
        if p['terminal_settlement'] is not None:
            settlement={**p['terminal_settlement'],'status':'BLOCKED_UNRESOLVED','balance_basis':'AFTER_OPERATING_PAYMENTS_BEFORE_EXIT_CLOSING',
                **{k:None for k in ('exit_ev','pre_exit_debt','pre_exit_cash','exit_costs','closing_pool','raw_exit_equity','debt_paid_at_closing','unpaid_debt','closing_cash_shortfall','settlement_shortfall','equity_available')},'tranches':[]}
            if not p['timing_ready']:settlement['status']='BLOCKED_TIMING_UNRESOLVED'
            elif funding=='FUNDING_GAP':settlement['status']='BLOCKED_OPERATING_FUNDING'
        if finance_ready and funding=='FUNDED' and cov_ok and p['timing_ready'] and ready((p['exit']['multiple'],p['exit']['costs'])):
            last=schedule[-1]
            if last['ebitda']>0:
                ev=last['ebitda']*p['exit']['multiple'];equity=ev-last['ending_debt']+last['ending_cash']-p['exit']['costs'];returns.update(exit_ev=ev,exit_equity=max(z,equity))
                if settlement is not None:
                    pool=ev+last['ending_cash']-p['exit']['costs'];remaining=max(z,pool);payoffs=[]
                    for t in tr:
                        debt=balances[t['id']];paid=min(debt,remaining);remaining-=paid
                        payoffs.append({'id':t['id'],'pre_exit_debt':debt,'paid_at_closing':paid,'unpaid_at_closing':debt-paid})
                    settlement.update(exit_ev=ev,pre_exit_debt=last['ending_debt'],pre_exit_cash=last['ending_cash'],exit_costs=p['exit']['costs'],closing_pool=pool,raw_exit_equity=equity,
                        debt_paid_at_closing=sum((r['paid_at_closing'] for r in payoffs),z),unpaid_debt=sum((r['unpaid_at_closing'] for r in payoffs),z),closing_cash_shortfall=max(z,-pool),settlement_shortfall=max(z,-equity),equity_available=max(z,equity),tranches=payoffs,
                        status='BLOCKED_INSUFFICIENT_EXIT_PROCEEDS' if equity<0 else 'CALCULATED_CONDITIONAL' if settlement['timing_status']=='APPROVED_HYPOTHETICAL' else 'CALCULATED_DOCUMENTED_ORDER')
                if settlement is not None and equity<0:
                    returns['exit_equity']=None;rs='BLOCKED_INSUFFICIENT_EXIT_PROCEEDS'
                elif tx['sponsor_exit_ownership'] is not None:
                    proceeds=max(z,equity)*tx['sponsor_exit_ownership'];moic=proceeds/su['sponsor_equity'];years=Decimal(n) if inputs['time_basis']=='SYNTHETIC_ANNUAL' else Decimal((date.fromisoformat(inputs['dates'][-1])-date.fromisoformat(inputs['dates'][0])).days)/365
                    returns.update(sponsor_proceeds=proceeds,moic=moic,holding_years=years)
                    if proceeds>0:returns['irr']=moic**(1/years)-1;rs='CALCULATED_GROSS'
                    else:rs='BLOCKED_ZERO_PROCEEDS_NO_FINITE_IRR'
            else:rs='BLOCKED_EXIT_MULTIPLE_DOMAIN'
        if funding=='FUNDING_GAP':rs='BLOCKED_FUNDING'
        elif not cov_ok:rs='BLOCKED_COVENANT'
        elif not p['timing_ready']:rs='BLOCKED_TIMING_UNRESOLVED'
        eligible=finance_ready and op_status=='CALCULATED' and rs=='CALCULATED_GROSS' and cov_ok
        if not eligible and rs not in blocked:blocked.append(rs)
        def out(v):
            if isinstance(v,Decimal):return str(v)
            if isinstance(v,dict):return {k:out(x) for k,x in v.items()}
            if isinstance(v,list):return [out(x) for x in v]
            return v
        flows=[{'period':0,'date':None if inputs['time_basis']=='SYNTHETIC_ANNUAL' or inputs.get('dates') is None else inputs['dates'][0],'amount':None if su['sponsor_equity'] is None else -su['sponsor_equity']},{'period':n,'date':None if inputs['time_basis']=='SYNTHETIC_ANNUAL' or inputs.get('dates') is None else inputs['dates'][-1],'amount':returns['sponsor_proceeds']}]
        return out({'analysis_type':'general-lbo-v1','model_version':3,'status':'CALCULATED' if eligible else 'BLOCKED','calculation_status':'UNVALIDATED','publication_eligible':eligible,'fully_supported_underwriting':False,'investment_approval':False,'operating_status':op_status,'financial_status':'CALCULATED' if finance_ready and funding=='FUNDED' else 'BLOCKED','funding_status':funding,'returns_status':rs,'covenant_status':'NOT_MODELED' if inputs['covenant_policy']=='NOT_MODELED' else 'PASS' if cov_ok else 'BLOCKED','input_inventory':p['inventory'],'missing_inputs':p['missing'],'blocked_reasons':blocked,'sources_uses':su,'annual':schedule,'first_funding_gap':gap,'covenant_screens':screen_rows,'returns':returns,'cash_flows':flows,'holding_periods':n,'time_basis':inputs['time_basis'],'scope':'CONDITIONAL_ANNUAL_GROSS_CALCULATIONS_NOT_FINANCING_OR_INVESTMENT_APPROVAL',**({'terminal_settlement':settlement} if settlement is not None else {})})
