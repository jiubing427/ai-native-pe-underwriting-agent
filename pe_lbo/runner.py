"""Controlled public I/O adapter; financial calculations stay in core.py."""
import argparse
import hashlib
import json
import math
import shutil
import sys
import uuid
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def _evidence_value(value):
    """Preserve invalid values descriptively; never serialize them as financial numbers."""
    if isinstance(value, dict):
        return {str(key): _evidence_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_evidence_value(item) for item in value]
    if isinstance(value, float) and not math.isfinite(value):
        return {'nonfinite_value': repr(value)}
    if value is None or type(value) in (str, bool, int, float):
        return value
    return {'unsupported_type': type(value).__name__, 'representation': repr(value)}


def _write_v2_json(path, payload, diagnostic=False):
    content = json.dumps(_evidence_value(payload) if diagnostic else payload,
                         indent=2, allow_nan=False) + '\n'
    candidate = path.with_name('.' + path.name + '-' + uuid.uuid4().hex + '.tmp')
    try:
        candidate.write_text(content, encoding='utf-8')
        candidate.replace(path)
    finally:
        candidate.unlink(missing_ok=True)


def _preserve_v2_files(destination):
    records = []
    history = destination / 'historical' / (datetime.now().strftime('%Y%m%d-%H%M%S-%f') + '-' + uuid.uuid4().hex)
    for name in ('validated_model.json', 'validation_report.json', 'calculated_model.json'):
        source = destination / name
        if source.exists():
            history.mkdir(parents=True, exist_ok=True)
            backup = history / name
            shutil.copy2(source, backup)
            original_hash = hashlib.sha256(source.read_bytes()).hexdigest()
            if hashlib.sha256(backup.read_bytes()).hexdigest() != original_hash:
                raise OSError('Historical backup verification failed: ' + name)
            records.append({'file': name, 'backup': backup.relative_to(ROOT).as_posix(), 'sha256': original_hash})
    return records


def run_general_lbo(inputs_path, output_dir, disallowed_arguments=()):
    """Opt-in shared annual core; never reads company cases or acceptance answers."""
    from .core import calculate_general_lbo
    from .verification import verify_general_lbo
    allowed=(ROOT/'output/generalized-lbo').resolve()
    destination=Path(output_dir).resolve()
    if not destination.is_relative_to(allowed):
        raise ValueError('General LBO output must remain under output/generalized-lbo; outside destinations are forbidden')
    destination.mkdir(parents=True,exist_ok=True)
    publication=destination/'validated_model.json';model=None;inputs=None
    metadata={'model_version':3,'resolved_inputs':None,'authority_files':{},'historical_backups':[],
              'stale_validated_publication_removed':False,'diagnostic_model_status':'DIAGNOSTIC_UNVALIDATED',
              'validated_model_published':False,'investment_approval':False,'fully_supported_underwriting':False}
    backed_up=False
    try:
        metadata['historical_backups']=_preserve_v2_files(destination);backed_up=True
        existed=publication.exists();publication.unlink(missing_ok=True)
        metadata['stale_validated_publication_removed']=existed and not publication.exists()
        (destination/'calculated_model.json').unlink(missing_ok=True)
        if disallowed_arguments:raise ValueError('General LBO rejects legacy/fixture/answer arguments: '+', '.join(disallowed_arguments))
        path=Path(inputs_path).resolve()
        if not path.is_relative_to(ROOT):raise ValueError('Inputs must remain inside this public project')
        raw=path.read_bytes();inputs=json.loads(raw.decode('utf-8-sig'));metadata['resolved_inputs']=inputs
        metadata['authority_files']['inputs']={'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(raw).hexdigest()}
        metadata['implementation']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'pe_lbo/core.py',ROOT/'pe_lbo/verification.py',Path(__file__).resolve()]}
        model=calculate_general_lbo(inputs);result=verify_general_lbo(inputs,model)
        checks_pass=bool(result.get('checks')) and all(c['status']=='PASS' for c in result['checks'])
        closing=model.get('terminal_settlement')
        closing_ok=('terminal_settlement' not in inputs or isinstance(closing,dict) and closing.get('status') in ('CALCULATED_CONDITIONAL','CALCULATED_DOCUMENTED_ORDER'))
        funded=(checks_pass and result.get('status')=='PASS' and result.get('calculation_status')=='PASS'
                and closing_ok
                and result.get('publication_eligible') is True and result.get('funding_status')=='FUNDED'
                and model.get('publication_eligible') is True and model.get('status')=='CALCULATED'
                and model.get('financial_status')=='CALCULATED' and model.get('operating_status')=='CALCULATED'
                and model.get('returns_status')=='CALCULATED_GROSS' and model.get('funding_status')=='FUNDED'
                and model.get('investment_approval') is False and model.get('fully_supported_underwriting') is False)
        blocked=(checks_pass and result.get('status')=='BLOCKED' and result.get('calculation_status')=='PASS'
                 and result.get('publication_eligible') is False and model.get('publication_eligible') is False and model.get('status')=='BLOCKED')
        if not funded and not blocked and result.get('status')!='FAIL':
            result.update(status='FAIL',calculation_status='FAIL',publication_eligible=False)
            result['checks'].append({'check':'general_publication_gate_consistency','status':'FAIL','detail':'Model/verifier/component gates do not agree'})
        result.update(metadata)
        result['publication_eligible']=funded
        _write_v2_json(destination/'calculated_model.json',{'status':'DIAGNOSTIC_UNVALIDATED','inputs':inputs,'model':model,'publication_eligible':False},diagnostic=True)
        if funded:
            _write_v2_json(publication,{'status':'VALIDATED_CONDITIONAL_CALCULATIONS','model_version':3,'inputs':inputs,'model':model,'validation_status':'PASS','publication_eligible':True,'fully_supported_underwriting':False,'investment_approval':False})
            result['validated_model_published']=True
        _write_v2_json(destination/'validation_report.json',result,diagnostic=True)
    except Exception as exc:
        if backed_up:publication.unlink(missing_ok=True)
        result={'status':'FAIL','calculation_status':'FAIL','funding_status':'UNRESOLVED','publication_eligible':False,
                'checks':[{'check':'general_controlled_workflow','status':'FAIL','detail':str(exc).replace(str(ROOT), '<project>')}],**metadata}
        if model is not None:_write_v2_json(destination/'calculated_model.json',{'status':'DIAGNOSTIC_UNVALIDATED','inputs':inputs,'model':model,'publication_eligible':False},diagnostic=True)
        _write_v2_json(destination/'validation_report.json',result,diagnostic=True)
    return result

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        result=run_general_lbo(args.inputs,args.output_dir)
    except ValueError as error:
        print('FAIL: '+str(error).replace(str(ROOT),'<project>'))
        return 1
    print(result['status']+': validated publication='+str(result['validated_model_published']))
    return 0 if result['status']=='PASS' else 2 if result['status']=='BLOCKED' else 1
