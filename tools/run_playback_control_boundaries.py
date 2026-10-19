"""Link the complete production C++ control owner into an isolated native child."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[1]
SOURCES=('sdk/backend/live/sv_live.c','sdk/backend/live/sv_scalar_setters.cpp',
         'sdk/backend/live/sv_layout.h','sdk/backend/live/sv_internal.h',
         'sdk/backend/live/sv_thunk_tables.h','sdk/backend/live/sv_thunk_tables.c','sdk/include/sv_sdk.h',
         'sdk/core/sv_voice_contract.h','sdk/core/sv_database_contract.h',
         'sdk/tests/test_playback_control_admission.c')

def run(out):
    out=Path(out).resolve()
    out.mkdir(parents=True,exist_ok=True)
    report={'status':'incomplete','sources':[],'commands':[],
            'limits':['Complete production C++ TU, unrelated retained PE sections use fail-on-use link stubs. Native transport cores and pure time conversion are child stubs. No host audio, native wrapper creation or live parity proof.']}
    try:
        for relative in SOURCES:
            source,target=ROOT/relative,out/'sources'/relative
            target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
            report['sources'].append({'path':relative,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        (out/'tool.py').write_bytes(Path(__file__).read_bytes())
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        assert hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
        native_header=[]
        for label,relative in (('play','static-v1/PLAYBACK_PLAY_NATIVE.json'),('pause','static-v1/PLAYBACK_PAUSE_NATIVE.json'),('fallback','static-v2/pauseFallback.json')):
            path=ROOT/'captures/revalidation-20261018/playback-v1'/relative
            evidence=json.loads(path.read_bytes());start,end=int(evidence['va'],16),int(evidence['end_va'],16)
            body=bytes.fromhex(evidence['bytes_hex']);assert body==image[start-0x140000000:end-0x140000000]
            shutil.copyfile(path,out/(label+'-native-evidence.json'))
            native_header.append('static const unsigned char native_'+label+'_bytes[]={'+','.join(str(x) for x in body)+'};')
            if label=='fallback':native_header.append('static const uintptr_t native_fallback_address='+hex(start)+'ULL;')
        (out/'playback_control_native_fixture.h').write_text('\n'.join(native_header)+'\n',encoding='utf-8')
        source=(out/'sources/sdk/backend/live/sv_live.c').read_text(encoding='utf-8')
        begin=source.index('/* Playback control ABI:');end=source.index('/* RV STATIC build131585 playback-v1/static-v1/seekBody',begin)
        (out/'playback_controls_under_test.c').write_text(source[begin:end],encoding='utf-8')
        (out/'control_test_proxy.h').write_text('#include "sv_internal.h"\nextern "C" bool control_test_readable(const void*,size_t);\nextern "C" bool control_test_host_object(const void*,size_t);\n#define sv_memory_readable control_test_readable\n#define sv_is_host_object control_test_host_object\n',encoding='utf-8')
        def command(argv,timeout=60):
            result=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=timeout)
            report['commands'].append({'argv':argv,'exit':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
            return result
        include=['-I',str(out),'-I',str(out/'sources/sdk/include'),'-I',str(out/'sources/sdk/backend/live')]
        common=['-O2','-Wall','-Wextra','-Werror','-ffunction-sections','-fdata-sections',*include]
        owner=out/'control_owner.o';fixture=out/'fixture.o';catalog=out/'catalog.o';target=out/'test_controls.exe'
        command(['g++','-std=c++20','-fno-exceptions','-fno-rtti',*common,'-include',str(out/'control_test_proxy.h'),'-c',str(out/'sources/sdk/backend/live/sv_scalar_setters.cpp'),'-o',str(owner)]).check_returncode()
        command(['gcc','-std=c11',*common,'-c',str(out/'sources/sdk/tests/test_playback_control_admission.c'),'-o',str(fixture)]).check_returncode()
        command(['gcc','-std=c11',*common,'-c',str(out/'sources/sdk/backend/live/sv_thunk_tables.c'),'-o',str(catalog)]).check_returncode()
        command(['g++','-Wl,--gc-sections,--disable-dynamicbase,--image-base,0x140000000',str(fixture),str(owner),str(catalog),'-o',str(target)]).check_returncode()
        executed=command([str(target)],30)
        (out/'stdout.log').write_text(executed.stdout,encoding='utf-8');(out/'stderr.log').write_text(executed.stderr,encoding='utf-8')
        report.update(status='passed' if executed.returncode==0 else 'failed_boundary_expectations',exit_code=executed.returncode)
        print(executed.stdout,end='')
        return executed.returncode
    except Exception as exc:
        report.update(status='tool_failure',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    out=parser.parse_args().out.resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists()
    raise SystemExit(run(out))

if __name__=='__main__':main()
