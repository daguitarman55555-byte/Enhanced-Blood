"""Compile and exercise the enhanced compiler on the actual native host.
The official v0.0.26 release asset hashes are recorded in the workflow.
Never count emulated or skipped checks as a native pass.
"""
import hashlib, os, pathlib, platform, shutil, subprocess, sys, tarfile, urllib.request, zipfile
root=pathlib.Path(__file__).resolve().parents[1]
up=root/'upstream'
work=pathlib.Path(os.environ['RUNNER_TEMP'])/'blood-native-gate'
work.mkdir(exist_ok=False)
target=os.environ['TARGET_PLATFORM']
actual=platform.machine()
assert actual.lower()==os.environ['HOST_ARCH'].lower(),(target,actual)
windows=platform.system()=='Windows'
suffix='.exe' if windows else ''
archive_name=f"blood-0.0.26-{target}"+('.zip' if windows else '.tar.gz')
archive=work/archive_name
url='https://github.com/anomalyco/blood/releases/download/v0.0.26/'+archive_name
print('Host:',platform.platform(),actual,'seed:',url,flush=True)
with urllib.request.urlopen(url,timeout=180) as response, archive.open('wb') as out:
    shutil.copyfileobj(response,out)
with archive.open('rb') as src:
    digest=hashlib.file_digest(src,'sha256').hexdigest()
assert digest==os.environ['SEED_HASH'],digest
seed_dir=work/'seed';seed_dir.mkdir()
if windows:
    with zipfile.ZipFile(archive) as z: z.extractall(seed_dir)
else:
    with tarfile.open(archive) as t: t.extractall(seed_dir,filter='data')
seeds=list(seed_dir.rglob('blood'+suffix))
assert len(seeds)==1,seeds
seed=seeds[0].resolve()
env=dict(os.environ)
env['PATH']=str(seed.parent)+os.pathsep+env['PATH']
env['BLOOD_STD_STORE']='0'
def run(args,cwd=root,custom_env=env):
    args=list(map(str,args)); print('+',*args,flush=True)
    subprocess.run(args,cwd=cwd,env=custom_env,check=True)
run([seed,'--version'])
stage1=work/('blood-stage1'+suffix)
stage2=work/('blood-stage2'+suffix)
# macOS upstream's pinned bootstrap explicitly uses the --dev route.
if platform.system()=='Darwin':
    staged=work/'bootstrap-ws'
    run(['sh','tools/stage-bootstrap-ws.sh',staged],up)
    run([seed,'--db',work/'db1','build','--dev','blood.drive.main','-o',stage1],staged)
else:
    run([seed,'--db',work/'db1','build','blood.drive.main','-o',stage1],up)
run([stage1,'--version'])
run([stage1,'--db',work/'db2','build','blood.drive.main','-o',stage2],up)
run([stage2,'--version'])
std=work/'std-store'
run([stage2,'build','--std-store',std],up)
assert (std/'sysroot.k2').is_file()
env['BLOOD_STD_STORE']=str(std)
run([stage2,'check','exact.main'])
run([stage2,'test','packages/exact'])
run([stage2,'test','pkg/blas/quantized_tests.blood','pkg/blas/quantized_rows4_tests.blood','pkg/blas/row_sums_u32_tests.blood','pkg/blas/quantized_gemm_parallel_tests.blood','pkg/blas/row_sums_simd_tests.blood','std/sort_simd_candidate_tests.blood','std/bigint_tests.blood','pkg/rational'],up)
exe=work/('exact'+suffix)
run([stage2,'build','exact.main','-o',exe])
for suite in ('differential','algebra_differential','json_contract','algebra_v6','resultant_oracle','congruence_oracle','diophantine_oracle'):
    run([sys.executable,root/'tests'/f'{suite}.py',exe])
print('PASS: native stage-2, patched standard library, selected arithmetic tests and independent exact oracles',target,actual,flush=True)
