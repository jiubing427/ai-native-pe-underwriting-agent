"""Independent identities, fixed expectations and state checks."""
from datetime import date


def verify_general_lbo(inputs, model, expected=None):
    """Independent shared-core identity/state checks. Never invokes a calculator."""
    from decimal import Decimal,localcontext
    from .core import general_lbo_preflight
    checks=[];eligible=False;funding='UNRESOLVED'
    def check(name,passed,detail=''):
        checks.append({'check':name,'status':'PASS' if passed else 'FAIL','detail':detail})
    def exact(name,actual,wanted):check(name,type(actual) is type(wanted) and actual==wanted,{'actual':actual,'expected':wanted})
    def q(value):
        if not isinstance(value,str):raise ValueError('Decimal model string required')
        x=Decimal(value)
        if not x.is_finite():raise ValueError('Nonfinite model value')
        return x
    def eq(name,actual,wanted,tolerance=Decimal('1e-20')):
        if wanted is None:exact(name,actual,None)
        else:check(name,abs(q(actual)-wanted)<=tolerance,{'actual':actual,'expected':str(wanted),'tolerance':str(tolerance)})
    try:
        with localcontext() as ctx:
            ctx.prec=60
            p=general_lbo_preflight(inputs);tx=p['transaction'];tr=p['tranches'];n=p['n'];z=Decimal(0)
            ready=lambda values:all(v is not None for v in values)
            check('model_present',isinstance(model,dict))
            exact('identity',model['analysis_type'],'general-lbo-v1');exact('version',model['model_version'],3)
            exact('input_inventory',model['input_inventory'],p['inventory']);exact('missing_inputs',model['missing_inputs'],p['missing'])
            exact('horizon',model['holding_periods'],n);exact('time_basis',model['time_basis'],inputs['time_basis'])
            exact('unvalidated_calculator_state',model['calculation_status'],'UNVALIDATED')
            exact('not_investment_approval',model['investment_approval'],False);exact('not_full_underwriting',model['fully_supported_underwriting'],False)
            su=model['sources_uses'];entry_ready=ready(tx[k] for k in ('entry_ev','existing_debt','existing_cash','entry_fees','opening_cash','other_equity')) and tr is not None and ready(t['initial_balance'] for t in tr)
            sponsor=None
            if entry_ready:
                purchase=tx['entry_ev']-tx['existing_debt']+tx['existing_cash'];uses=purchase+tx['existing_debt']+tx['entry_fees']+tx['opening_cash'];new=sum((t['initial_balance'] for t in tr),z);sponsor=uses-new-tx['existing_cash']-tx['other_equity']
                for key,want in [('purchase_equity',purchase),('uses',uses),('new_debt',new),('other_equity',tx['other_equity']),('sponsor_equity',sponsor),('sources',new+tx['existing_cash']+tx['other_equity']+sponsor)]:eq('entry.'+key,su[key],want)
                check('positive_sponsor_equity',sponsor>0);eq('sources_equal_uses',su['sources'],q(su['uses']))
            else:
                for key in ('purchase_equity','uses','new_debt','sponsor_equity','sources'):exact('entry_unresolved.'+key,su[key],None)
                eq('entry.other_equity',su['other_equity'],tx['other_equity'])
            financial_missing=[x for x in p['missing'] if x!='transaction.sponsor_exit_ownership' and not x.startswith(('exit.','covenants'))]
            fin=not financial_missing and entry_ready
            op_missing=[x for x in p['missing'] if x=='opening_nwc' or (x.startswith('annual.') and x.rsplit('.',1)[-1] in ('ebitda','cash_adjustments','capex','ending_nwc'))]
            exact('operating_status',model['operating_status'],'PARTIAL' if op_missing else 'CALCULATED')
            cash=tx['opening_cash'] if fin else None;balances={t['id']:t['initial_balance'] for t in tr} if fin else None
            funding='FUNDED' if fin else 'UNRESOLVED';gap=None;nwc=p['opening_nwc'];screens=[]
            if fin and cash<tx['minimum_cash']:gap={'period':0,'funding_need':str(tx['minimum_cash']-cash)};funding='FUNDING_GAP';balances=None;cash=None
            exact('annual_count',len(model['annual']),n)
            for i,(op,row) in enumerate(zip(p['annual'],model['annual'])):
                pre=f'year{i+1}.';exact(pre+'period',row['period'],i+1)
                for key in ('ebitda','da','cash_adjustments','capex','ending_nwc'):eq(pre+'source.'+key,row[key],op[key])
                delta=None if not ready((nwc,op['ending_nwc'])) else op['ending_nwc']-nwc;eq(pre+'change_nwc',row['change_in_nwc'],delta);nwc=op['ending_nwc']
                if balances is None:
                    for key in ('beginning_cash','beginning_debt','interest','cash_taxes','cfo','cash_available_before_principal','available_liquidity','mandatory_due','draws','repayment','ending_cash','ending_debt','net_debt','net_leverage','funding_need'):exact(pre+'unresolved.'+key,row[key],None)
                    exact(pre+'unresolved_tranches',row['tranches'],[])
                    exact(pre+'status',row['status'],'BLOCKED_MISSING_FINANCIAL_INPUTS' if not fin else 'BLOCKED_PRIOR_FUNDING')
                else:
                    eq(pre+'beginning_cash',row['beginning_cash'],cash);eq(pre+'beginning_debt',row['beginning_debt'],sum(balances.values(),z))
                    fraction=p['fractions'][i];trs=row['tranches'];exact(pre+'tranche_ids',[r['id'] for r in trs],[t['id'] for t in tr])
                    dues=[];interest=z
                    for t,r in zip(tr,trs):
                        closing=p['terminal_settlement'];at_closing=closing is not None and p['timing_ready'] and closing['convention']=='SETTLEMENT_AT_EXIT_CLOSING' and i+1==n and t['maturity_period']==n and t['id'] in closing['eligible_tranche_ids']
                        b=balances[t['id']];due=b if t['maturity_period']<=i+1 and not at_closing else min(b,t['initial_balance']*t['amortization_rate']*fraction);dues.append(due)
                        eq(pre+t['id']+'.beginning',r['beginning_debt'],b);eq(pre+t['id']+'.interest',r['interest'],b*t['rates'][i]*fraction);eq(pre+t['id']+'.due',r['mandatory_due'],due);interest+=q(r['interest'])
                    eq(pre+'interest_sum',row['interest'],interest)
                    tax=op['cash_tax'] if inputs['tax_method']=='PROVIDED' else max(z,op['ebitda']-op['da']-interest)*op['tax_rate'];eq(pre+'cash_tax',row['cash_taxes'],tax)
                    cfo=op['ebitda']+op['cash_adjustments']-interest-tax-delta;fcf=cfo-op['capex'];liq=cash+fcf;due=sum(dues,z)
                    for key,value in [('cfo',cfo),('cash_available_before_principal',fcf),('available_liquidity',liq),('mandatory_due',due)]:eq(pre+key,row[key],value)
                    needed=max(z,tx['minimum_cash']+due-liq);draws=z
                    for t,r in zip(tr,trs):
                        draw=min(t['limit']-balances[t['id']],needed) if t['kind']=='REVOLVER' and t['maturity_period']>i+1 else z
                        eq(pre+t['id']+'.draw_priority_capacity',r['draw'],draw);needed-=draw;draws+=draw
                    eq(pre+'draw_sum',row['draws'],draws);eq(pre+'funding_need_exact',row['funding_need'],needed)
                    if needed>0:
                        exact(pre+'status',row['status'],'BLOCKED_FUNDING');eq(pre+'unsupported_debt',row['debt_before_unresolved_response'],sum(balances.values(),z)+draws);eq(pre+'unsupported_cash',row['liquidity_before_unresolved_response'],liq+draws)
                        for key in ('ending_cash','ending_debt','net_debt','net_leverage'):exact(pre+'null.'+key,row[key],None)
                        eq(pre+'unpaid_principal',row['repayment'],z)
                        for r in trs:
                            eq(pre+r['id']+'.unpaid_mandatory',r['mandatory_paid'],z);eq(pre+r['id']+'.no_sweep',r['sweep'],z);exact(pre+r['id']+'.unresolved_end',r['ending_debt'],None)
                        gap={'period':i+1,'funding_need':str(needed)};funding='FUNDING_GAP';balances=None;cash=None
                    else:
                        exact(pre+'status',row['status'],'CALCULATED');budget=max(z,liq+draws-due-tx['minimum_cash'])*p['sweep'];paid=z;newbalances={}
                        for t,r,d in zip(tr,trs,dues):
                            eq(pre+t['id']+'.mandatory_paid',r['mandatory_paid'],d);sweep=min(balances[t['id']]+q(r['draw'])-d,budget);eq(pre+t['id']+'.sweep_priority_cap',r['sweep'],sweep);budget-=sweep
                            end=balances[t['id']]+q(r['draw'])-d-sweep;eq(pre+t['id']+'.roll_forward',r['ending_debt'],end);check(pre+t['id']+'.capacity',0<=end<=t['limit']);newbalances[t['id']]=end;paid+=d+sweep
                        cash=liq+draws-paid;debt=sum(newbalances.values(),z);eq(pre+'repayment_sum',row['repayment'],paid);eq(pre+'cash_roll',row['ending_cash'],cash);eq(pre+'debt_sum',row['ending_debt'],debt);eq(pre+'net_debt',row['net_debt'],debt-cash);eq(pre+'net_leverage',row['net_leverage'],(debt-cash)/op['ebitda'] if op['ebitda']>0 else None);check(pre+'minimum_cash',cash>=tx['minimum_cash']);balances=newbalances
                for c in p['covenants']:
                    value=None
                    if row['status']=='CALCULATED':
                        if c['metric']=='INTEREST_COVERAGE':value=op['ebitda']/q(row['interest']) if q(row['interest'])>0 else None
                        elif op['ebitda']>0:value=q(row['ending_debt'] if c['metric']=='GROSS_LEVERAGE' else row['net_debt'])/op['ebitda']
                    limit=c['limits'][i];state='BLOCKED' if value is None or limit is None else 'PASS' if (value<=limit if c['operator']=='MAX' else value>=limit) else 'BREACH'
                    screens.append({'period':i+1,'metric':c['metric'],'definition':c['definition'],'value':None if value is None else str(value),'limit':None if limit is None else str(limit),'status':state})
            exact('funding_status',model['funding_status'],funding);exact('first_funding_gap',model['first_funding_gap'],gap)
            exact('financial_status',model['financial_status'],'CALCULATED' if fin and funding=='FUNDED' else 'BLOCKED')
            exact('covenant_screens',model['covenant_screens'],screens)
            cov_ok=inputs['covenant_policy']=='NOT_MODELED' or bool(p['covenants']) and all(r['status']=='PASS' for r in screens)
            exact('covenant_status',model['covenant_status'],'NOT_MODELED' if inputs['covenant_policy']=='NOT_MODELED' else 'PASS' if cov_ok else 'BLOCKED')
            ret=model['returns'];want={k:None for k in ret};rs='BLOCKED_MISSING_INPUTS'
            settlement=p['terminal_settlement'];ledger_want=None
            if settlement is not None:
                ledger_want={**settlement,'status':'BLOCKED_UNRESOLVED','balance_basis':'AFTER_OPERATING_PAYMENTS_BEFORE_EXIT_CLOSING',
                    **{k:None for k in ('exit_ev','pre_exit_debt','pre_exit_cash','exit_costs','closing_pool','raw_exit_equity','debt_paid_at_closing','unpaid_debt','closing_cash_shortfall','settlement_shortfall','equity_available')},'tranches':[]}
                if not p['timing_ready']:ledger_want['status']='BLOCKED_TIMING_UNRESOLVED'
                elif funding=='FUNDING_GAP':ledger_want['status']='BLOCKED_OPERATING_FUNDING'
            if fin and funding=='FUNDED' and cov_ok and p['timing_ready'] and ready((p['exit']['multiple'],p['exit']['costs'])):
                last=model['annual'][-1]
                if q(last['ebitda'])>0:
                    ev=q(last['ebitda'])*p['exit']['multiple'];equity=max(z,ev-q(last['ending_debt'])+q(last['ending_cash'])-p['exit']['costs']);want.update(exit_ev=ev,exit_equity=equity)
                    raw_equity=ev-q(last['ending_debt'])+q(last['ending_cash'])-p['exit']['costs']
                    if settlement is not None:
                        pool=ev+q(last['ending_cash'])-p['exit']['costs'];remaining=max(z,pool);payoffs=[]
                        for t in tr:
                            balance=balances[t['id']];paid=min(balance,remaining);remaining-=paid
                            payoffs.append({'id':t['id'],'pre_exit_debt':str(balance),'paid_at_closing':str(paid),'unpaid_at_closing':str(balance-paid)})
                        paid=sum((q(r['paid_at_closing']) for r in payoffs),z);unpaid=sum((q(r['unpaid_at_closing']) for r in payoffs),z)
                        ledger_want.update(exit_ev=str(ev),pre_exit_debt=last['ending_debt'],pre_exit_cash=last['ending_cash'],exit_costs=str(p['exit']['costs']),closing_pool=str(pool),raw_exit_equity=str(raw_equity),debt_paid_at_closing=str(paid),unpaid_debt=str(unpaid),closing_cash_shortfall=str(max(z,-pool)),settlement_shortfall=str(max(z,-raw_equity)),equity_available=str(max(z,raw_equity)),tranches=payoffs,
                            status='BLOCKED_INSUFFICIENT_EXIT_PROCEEDS' if raw_equity<0 else 'CALCULATED_CONDITIONAL' if settlement['timing_status']=='APPROVED_HYPOTHETICAL' else 'CALCULATED_DOCUMENTED_ORDER')
                        check('closing_debt_claim_conservation',paid+unpaid==q(last['ending_debt']))
                        check('closing_proceeds_conservation',ev+q(last['ending_cash'])+max(z,-pool)==p['exit']['costs']+paid+max(z,raw_equity))
                    if settlement is not None and raw_equity<0:
                        want['exit_equity']=None;rs='BLOCKED_INSUFFICIENT_EXIT_PROCEEDS'
                    elif tx['sponsor_exit_ownership'] is not None:
                        proceeds=equity*tx['sponsor_exit_ownership'];years=Decimal(n) if inputs['time_basis']=='SYNTHETIC_ANNUAL' else Decimal((date.fromisoformat(inputs['dates'][-1])-date.fromisoformat(inputs['dates'][0])).days)/365
                        want.update(sponsor_proceeds=proceeds,moic=proceeds/sponsor,holding_years=years)
                        if proceeds>0:
                            check('finite_IRR_domain',q(ret['irr'])>-1);eq('independent_IRR_NPV',str(proceeds/(1+q(ret['irr']))**years-sponsor),z);want['irr']=q(ret['irr']);rs='CALCULATED_GROSS'
                        else:rs='BLOCKED_ZERO_PROCEEDS_NO_FINITE_IRR'
                else:rs='BLOCKED_EXIT_MULTIPLE_DOMAIN'
            if funding=='FUNDING_GAP':rs='BLOCKED_FUNDING'
            elif not cov_ok:rs='BLOCKED_COVENANT'
            elif not p['timing_ready']:rs='BLOCKED_TIMING_UNRESOLVED'
            if ledger_want is not None:
                ledger=model['terminal_settlement'];exact('closing_ledger_fields',sorted(ledger),sorted(ledger_want))
                numeric={'exit_ev','pre_exit_debt','pre_exit_cash','exit_costs','closing_pool','raw_exit_equity','debt_paid_at_closing','unpaid_debt','closing_cash_shortfall','settlement_shortfall','equity_available'}
                for key,value in ledger_want.items():
                    if key in numeric:eq('closing.'+key,ledger[key],None if value is None else q(value))
                    else:exact('closing.'+key,ledger[key],value)
            exact('return_fields',sorted(ret),sorted({'exit_ev','exit_equity','sponsor_proceeds','moic','irr','holding_years'}))
            for key,value in want.items():eq('returns.'+key,ret[key],value)
            exact('returns_status',model['returns_status'],rs)
            expected_flows=[{'period':0,'date':None if inputs['time_basis']=='SYNTHETIC_ANNUAL' or inputs.get('dates') is None else inputs['dates'][0],'amount':None if sponsor is None else str(-sponsor)},{'period':n,'date':None if inputs['time_basis']=='SYNTHETIC_ANNUAL' or inputs.get('dates') is None else inputs['dates'][-1],'amount':ret['sponsor_proceeds']}]
            exact('cash_flows',model['cash_flows'],expected_flows)
            eligible=fin and not op_missing and rs=='CALCULATED_GROSS' and cov_ok
            exact('publication_eligibility',model['publication_eligible'],eligible);exact('aggregate_status',model['status'],'CALCULATED' if eligible else 'BLOCKED')
            check('blocked_reason_evidence',eligible or bool(model['blocked_reasons']))
            if expected is not None:
                def compare(actual,wanted,path='independent'):
                    if isinstance(wanted,dict):
                        for k,value in wanted.items():compare(actual[k],value,path+'.'+k)
                    elif isinstance(wanted,list):
                        exact(path+'.length',len(actual),len(wanted))
                        for j,(a,b) in enumerate(zip(actual,wanted)):compare(a,b,path+'.'+str(j))
                    elif isinstance(wanted,str):
                        try:w=Decimal(wanted)
                        except Exception:exact(path,actual,wanted)
                        else:eq(path,actual,w,Decimal('1e-15') if path.endswith('.irr') else Decimal('1e-20'))
                    else:exact(path,actual,wanted)
                compare({**su,**ret,'annual':model['annual']},expected)
    except Exception as error:check('verification_completed',False,str(error))
    correct=bool(checks) and all(c['status']=='PASS' for c in checks)
    return {'status':'FAIL' if not correct else 'PASS' if eligible else 'BLOCKED','calculation_status':'PASS' if correct else 'FAIL','funding_status':funding,'publication_eligible':correct and eligible,'fully_supported_underwriting':False,'investment_approval':False,'checks':checks,'scope':'GENERAL_ANNUAL_CONDITIONAL_CALCULATION_VERIFICATION'}
