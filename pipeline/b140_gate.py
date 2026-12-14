import argparse,json,hashlib
from pathlib import Path
def main():
 p=argparse.ArgumentParser();p.add_argument('--index',required=True);p.add_argument('--benchmark',required=True);p.add_argument('--student',required=True);p.add_argument('--out',required=True);a=p.parse_args();b=json.load(open(a.benchmark));s=json.load(open(a.student));idx=json.load(open(a.index))
 checks={'historical_index_nonempty':bool(idx),'diagnostic_f1_improved':b['macro_at5']['hybrid']['f1']>b['macro_at5']['baseline']['f1'],'diagnostic_f1_at_least_0_80':b['macro_at5']['hybrid']['f1']>=.80,'independent_reference_benchmark_complete':False,'independent_translation_campaign_complete':s['independent_translations']>=42,'historical_distribution_rights_verified':False,'holdout_semantic_accuracy_validated':False,'pwa_integration_and_offline_tests_passed':False}
 report={'candidate':'B140-experimental','release_allowed':all(checks.values()),'public_version_unchanged':'B130','checks':checks,'index_sha256':hashlib.sha256(Path(a.index).read_bytes()).hexdigest(),'status':'blocked_by_quality_gates'};Path(a.out).write_text(json.dumps(report,indent=2));print(report)
if __name__=='__main__':main()
