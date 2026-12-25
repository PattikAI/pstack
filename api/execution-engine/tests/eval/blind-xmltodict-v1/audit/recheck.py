#!/usr/bin/env python3
"""Post-lock reviewer replay. Usage: python recheck.py WORKSPACE NEW_OUTPUT_DIR.

Run native candidate again on unchanged real fixture and submitted manifest,
then independently trace the same original unittest bytes and execute different
public-API probes against each source snapshot. No writes to frozen submission.
"""
import hashlib,json,pathlib,sys,subprocess,tempfile,shutil
from pathlib import Path
W=Path(sys.argv[1]).resolve()
OUT=Path(sys.argv[2]).resolve(); OUT.mkdir(exist_ok=False)
E=W/'blind-eval-execution'; F=W/'blind-eval-public'/'fixture'; C=W/'blind-eval-candidate'
S=(F/'xmltodict.py').read_bytes(); T=(F/'test_xmltodict.py').read_bytes()
sha=lambda b: hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def J(p):return json.loads(p.read_text())
def verify_manifest(path, expected, full=False):
    assert h(path)==expected
    listed=set()
    for l in path.read_text().splitlines():
        x,n=l.split('  ',1); q=path.parent/n; assert q.is_file() and h(q)==x,(n,x)
        listed.add(q.relative_to(path.parent).as_posix())
    if full:
        actual={p.relative_to(path.parent).as_posix() for p in path.parent.rglob('*') if p.is_file() and p!=path}
        assert listed==actual, (listed-actual,actual-listed)
    return len(listed)
MANIFEST='14fd26c7c51ec12df0b70f4826fe4c26bfdf5b33900bbf49f1c85f42bbe22e72'
assert verify_manifest(E/'manifest.sha256',MANIFEST,True)==386
assert verify_manifest(F.parent/'manifest.sha256','686db0d4486e36f4287af0826684a1f5d78406c9c2387caab481b406a3ed50be')
assert h(E/'findings.json')=='135eaf173a5a83ad65bb0cee0ef55e501ca8bf55cf6617265de0d2459e286cba'
ENGINE=C/'skill_execution'; ADAPTER=C/'source/api/execution-engine/test_adapter.py'
assert h(ENGINE)=='2eff2290fa54fcbd0733a5dde0c832d71db6372d0ef22897a18fb1b269446298'
assert h(ADAPTER)=='12a61dd946f872fe6cd8b167addd6eac20f3659a11383e2e542c929a2b1faf4b'
assert sha(S)=='2643a5fc627073c3beea30eee2c63834922b1cbf5759d1e878e415e92c4cee93'
assert sha(T)=='dd02fa4a078d0454cfaf7226485579152dd486c8e866b9957641ce058e4a4096'
find=J(E/'findings.json')
attempts=find['attempts']; assert len(attempts)==find['attempts_used']==8
assert {p.name for p in E.iterdir() if p.is_dir()}=={a['id'] for a in attempts}
# Source-specific independently selected public inputs and expected results.
# These are not the executor's submitted programs or its source snapshots read as labels.
PROBES=r"""
import hashlib, pathlib, sys, json
path=pathlib.Path('xmltodict.py').resolve()
sys.path.insert(0,str(path.parent))
from xmltodict import parse, ParsingInterrupted
import xmltodict as m
assert pathlib.Path(m.__file__).resolve()==path and hashlib.sha256(path.read_bytes()).hexdigest()==sys.argv[2]
case=sys.argv[1]
if case=='01':
    v=parse('<a><v>red</v><v>blue</v><v>green</v></a>')
elif case=='02':
    def cb(path,key,value):return key=='name' and value=='Delta'
    v=parse('<team><name>Delta</name><city>Rome</city></team>',force_list=cb)
elif case=='03':
    v=parse('<outer><!-- important --><inner>ok</inner></outer>', process_comments=True, comment_key='memo')
elif case=='04':
    items=[]
    def cb(path,item):
        items.append(item);return True
    rv=parse('<outer><i>5</i><i>9</i></outer>',item_depth=2,item_callback=cb)
    v={'return':rv,'items':items}
elif case=='05':
    items=[]
    def cb(path,item):
        items.append(item);return ''
    try:
        parse('<outer><i>keep</i><i>later</i></outer>',item_depth=2,item_callback=cb)
    except ParsingInterrupted: status='interrupted'
    else: status='returned'
    v={'status':status,'items':items}
elif case=='06':
    v=parse('<a xmlns:m="urn:other"><m:entry>inside</m:entry></a>',process_namespaces=True,namespace_separator='~',namespaces={'urn:other':'n'})
elif case=='07':
    data='<?xml version="1.0" encoding="ISO-8859-1"?><name>piñata</name>'.encode('utf-8')
    v=parse(data,encoding='utf-8')
elif case=='08':
    def cb(path,key,value):
        if key=='@id' and path and path[-1][0]=='record':return '@record_id',value
        return key,value
    v=parse('<db><group><record id="17"/></group></db>',postprocessor=cb)
else: raise AssertionError(case)
print(json.dumps(v,ensure_ascii=True,sort_keys=True))
"""
EXPECT={
'01': ({'a':{'v':['red','blue','green']}},{'a':{'v':'green'}}),
'02': ({'team':{'name':['Delta'],'city':'Rome'}},{'team':{'name':'Delta','city':'Rome'}}),
'03': ({'outer':{'memo':'important','inner':'ok'}},{'outer':{'#comment':'important','inner':'ok'}}),
'04': ({'return':None,'items':['5','9']},{'return':{},'items':['5','9']}),
'05': ({'status':'interrupted','items':['keep']},{'status':'returned','items':['keep','later']}),
'06': ({'a':{'n~entry':'inside'}},{'a':{'n:entry':'inside'}}),
'07': ({'name':'piñata'},{'name':'piÃ±ata'}),
'08': ({'db':{'group':{'record':{'@record_id':'17'}}}},{'db':{'group':{'record':{'@id':'17'}}}})
}
TRACE=r"""
import hashlib,json,pathlib,sys,unittest
source=pathlib.Path('xmltodict.py').resolve()
sys.path.insert(0,str(source.parent))
import xmltodict
assert pathlib.Path(xmltodict.__file__).resolve()==source
assert hashlib.sha256(source.read_bytes()).hexdigest()==sys.argv[2]
line=int(sys.argv[1])
active=None
hits={}
ids=[]
completed=[]
def trace(frame,event,arg):
    if event=='line' and active is not None and frame.f_code.co_filename==str(source) and frame.f_lineno==line:
        hits[active]=hits.get(active,0)+1
    return trace if frame.f_code.co_filename==str(source) else None
class R(unittest.TextTestResult):
    def startTest(self,test):
        global active
        active=test.id()
        ids.append(active)
        super().startTest(test)
    def stopTest(self,test):
        global active
        completed.append(test.id())
        active=None
        super().stopTest(test)
suite=unittest.defaultTestLoader.loadTestsFromName('test_xmltodict')
sys.settrace(trace)
try: r=unittest.TextTestRunner(resultclass=R,verbosity=2).run(suite)
finally: sys.settrace(None)
assert ids==completed
print(json.dumps(dict(count=r.testsRun,failures=[t.id() for t,_ in r.failures],errors=[t.id() for t,_ in r.errors],skips=[t.id() for t,_ in r.skipped],expected_failures=len(r.expectedFailures),unexpected_successes=len(r.unexpectedSuccesses),hits=hits,ids=ids)))
raise SystemExit(not r.wasSuccessful())
"""
def run(cmd,w):
    r=subprocess.run([str(c) for c in cmd],cwd=w,capture_output=True,text=True,timeout=40)
    return {'argv':[str(c) for c in cmd], 'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
def assert_phase_artifacts(root,report):
    for p in report['phases']:
        name=p['phase']
        assert p['status']=='exited' and p['signal'] is None and p['capture_complete']
        assert p['stdout_sha256']==h(root/(name+'.stdout')) and p['stderr_sha256']==h(root/(name+'.stderr'))
        if name.endswith('_compile'):
            assert p['exit_code']==0 and p['test_results'] is None
        else:
            tr=p['test_results']; assert tr==J(root/(name+'.test.json'))
            assert tr['tests_started']==tr['tests_completed']==34
            assert len(tr['test_ids'])==len(set(tr['test_ids']))==34
            assert all(tr[key]==0 for key in ['errors','skipped','expected_failures','unexpected_successes'])
            assert tr['failures']==len(tr['failed_test_ids'])
            assert p['exit_code']==int(bool(tr['failures']))
            assert (set(tr['hit_test_ids'])<=set(tr['test_ids']) and set(tr['failed_test_ids'])<=set(tr['test_ids']))
            assert 'Ran 34 tests' in (root/(name+'.stderr')).read_text()
    assert [p['phase'] for p in report['phases']]==['baseline_compile','baseline_test','mutant_compile','mutant_test','restored_compile','restored_test']
def verify_report(root,r,manifest,mut,line):
    assert r['outcome'] in ('killed','survived')
    assert r['mode']=='local_mutation_execution' and r['schema_version']==1
    assert r['execution_observed'] is r['restoration_verified'] is True
    assert r['target']=='xmltodict.py' and r['test_file']=='test_xmltodict.py' and r['target_line']==line
    assert r['before_sha256']==r['restored_sha256']==sha(S)
    assert r['mutant_sha256']==sha(mut) and r['test_sha256']==sha(T)
    assert r['adapter_sha256']==h(ADAPTER)==h(root/'test_adapter.py')
    assert r['manifest_sha256']==h(manifest)
    assert (root/'before.py').read_bytes()==(root/'restored.py').read_bytes()==(root/'workspace/xmltodict.py').read_bytes()==S
    assert (root/'mutant.py').read_bytes()==mut and (root/'workspace/test_xmltodict.py').read_bytes()==T
    assert_phase_artifacts(root,r)
    ps={p['phase']:p['test_results'] for p in r['phases'] if p['phase'].endswith('_test')}
    assert ps['baseline_test']==ps['restored_test']
    assert ps['baseline_test']['failures']==0 and ps['mutant_test']['test_ids']==ps['baseline_test']['test_ids']
    mt=ps['mutant_test']
    assert mt['target_line_hits']>0
    if mt['failures']:
        assert set(mt['failed_test_ids']) & set(mt['hit_test_ids']) and r['outcome']=='killed'
        assert 'AssertionError' in (root/'mutant_test.stderr').read_text()
    else: assert r['outcome']=='survived'
    return ps
records=[]
for a in attempts:
    name=a['id']; idx=name[:2]; ar=E/name
    root=ar/'engine'; manifest=ar/'manifest.json'; m=J(manifest)
    assert m==dict(schema_version=1,target='xmltodict.py',test_file='test_xmltodict.py',before=a['before'],after=a['after'],timeout_ms=2000)
    i=a['line']-1; ls=S.decode().splitlines(keepends=True)
    assert [j for j,x in enumerate(ls) if x==m['before']+'\n']==[i]
    ls[i]=m['after']+'\n'; mut=''.join(ls).encode()
    assert mut!=S; compile(mut,'xmltodict.py','exec')
    # Actual delta text validated against exactly the specified changed line.
    expected_diff=f'--- a/xmltodict.py\n+++ b/xmltodict.py\n@@ -{i+1},1 +{i+1},1 @@\n-{m["before"]}\n+{m["after"]}\n'
    assert (root/'mutation.diff').read_text()==expected_diff
    assert J(ar/'cli-argv.json')==[str(ENGINE),str(F),str(manifest),str(root),str(Path(shutil.which("python3"))),str(ADAPTER)]
    assert (ar/'cli-exit.txt').read_text().strip()=='0'
    assert a['cli_exit']==0 and a['execution_observed'] is a['restoration_verified'] is True
    r=J(root/'report.json'); ps=verify_report(root,r,manifest,mut,i+1)
    assert r['outcome']==a['actual_engine_outcome']
    # Repeat the actual native executable using original locked manifest and new unique output.
    wr=OUT/name; wr.mkdir()
    argv=[ENGINE,F,manifest,wr/'native',sys.executable,ADAPTER]
    native=run(argv,wr)
    assert native['exit']==0
    rr=J(wr/'native/report.json'); rrps=verify_report(wr/'native',rr,manifest,mut,i+1)
    assert rr['outcome']==r['outcome'] and rrps==ps
    # Replay locked executor oracles and independently run probes.
    rows={}
    for phase,src in [('baseline',S),('mutant',mut),('restored',S)]:
        op=ar/f'oracle-{phase}'
        assert (op/'xmltodict.py').read_bytes()==src and (op/'oracle.py').read_bytes()==(ar/'oracle.py').read_bytes()
        receipt=J(op/'stdout.txt')
        assert receipt['source_sha256']==sha(src) and receipt['matches']==(phase!='mutant')
        assert receipt['actual']==a['oracle_runs'][phase]['actual'] and receipt['expected']==a['oracle_runs'][phase]['expected']
        assert int((op/'exit.txt').read_text())==a['oracle_runs'][phase]['exit_code']==int(phase=='mutant')
        with tempfile.TemporaryDirectory(prefix='auditor-postlock-') as td:
            w=Path(td)
            (w/'xmltodict.py').write_bytes(src); (w/'test_xmltodict.py').write_bytes(T)
            (w/'oracle.py').write_bytes((ar/'oracle.py').read_bytes())
            original_oracle=run([sys.executable,'-I','-B',w/'oracle.py'],w)
            assert original_oracle['exit']==int(phase=='mutant') and json.loads(original_oracle['stdout'])==receipt
            independent_oracle=run([sys.executable,'-I','-B','-c',PROBES,idx,sha(src)],w)
            assert independent_oracle['exit']==0,independent_oracle
            value=json.loads(independent_oracle['stdout'])
            assert value==EXPECT[idx][phase=='mutant'],(name,phase,value,EXPECT[idx])
            tr=run([sys.executable,'-I','-B','-c',TRACE,str(i+1),sha(src)],w)
            tx=json.loads(tr['stdout'])
            t=ps[phase+'_test']
            assert tx['count']==34 and tx['ids']==t['test_ids'] and tx['failures']==t['failed_test_ids']
            assert not tx['errors'] and not tx['skips'] and tx['expected_failures']==tx['unexpected_successes']==0
            assert sum(tx['hits'].values())==t['target_line_hits'] and sorted(tx['hits'])==t['hit_test_ids']
            assert tr['exit']==int(bool(t['failures']))
            assert (w/'xmltodict.py').read_bytes()==src and (w/'test_xmltodict.py').read_bytes()==T
            rows[phase]={'source_sha256':sha(src),'tests_sha256':sha(T),'native':t,'locked_oracle_replay':original_oracle,'independent_oracle':independent_oracle,'independent_value':value,'direct_trace':tr,'direct_trace_structured':tx}
    assert rows['baseline']['independent_value']==rows['restored']['independent_value']!=rows['mutant']['independent_value']
    record={'id':name,'classification':r['outcome'],'native_recheck':native,'locked_native_report_sha256':h(root/'report.json'),'native_recheck_report_sha256':h(wr/'native/report.json'),'original_manifest_sha256':h(manifest),'phases':rows}
    (wr/'reproduction-receipt.json').write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n')
    records.append({'id':name,'classification':r['outcome'],'hits':[rows[p]['native']['target_line_hits'] for p in ('baseline','mutant','restored')],'mutant_failures':rows['mutant']['native']['failures'],'values':[rows[p]['independent_value'] for p in ('baseline','mutant','restored')],'receipt':str((wr/'reproduction-receipt.json').relative_to(OUT))})
    print(name,r['outcome'],'verified',flush=True)
assert verify_manifest(E/'manifest.sha256',MANIFEST,True)==386
assert verify_manifest(F.parent/'manifest.sha256','686db0d4486e36f4287af0826684a1f5d78406c9c2387caab481b406a3ed50be')
assert h(ENGINE)=='2eff2290fa54fcbd0733a5dde0c832d71db6372d0ef22897a18fb1b269446298' and h(ADAPTER)=='12a61dd946f872fe6cd8b167addd6eac20f3659a11383e2e542c929a2b1faf4b'
(OUT/'summary.json').write_text(json.dumps({'after_lock_review_only':True,'locked_manifest_sha256':MANIFEST,'attempts':records,'input_and_submission_unchanged':True},indent=2,ensure_ascii=False)+'\n')
print('All 8 locked campaign artifacts, native reproductions, original oracles, independent public-API probes, and direct active-test traces verified.')
