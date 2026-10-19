"""Compile actual Playback getter block into an isolated native test process."""
from pathlib import Path
import hashlib
import json
import subprocess
import tempfile
import capstone
from capstone.x86_const import X86_OP_IMM

ROOT=Path(__file__).resolve().parents[1]
def run(directory):
    directory=Path(directory)
    source=(ROOT/'sdk/backend/live/sv_live.c').read_text(encoding='utf-8')
    start=source.index('/* Playback read ABI:')
    end=source.index('/* Playback control ABI:',start)
    (directory/'playback_reads_under_test.c').write_text(source[start:end],encoding='utf-8')
    evidence=json.loads((ROOT/'captures/revalidation-20261018/playback-v1/static-v1/PLAYBACK_HEAD_NATIVE.json').read_bytes())
    image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    assert hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
    begin,end=int(evidence['va'],16),int(evidence['end_va'],16)
    native=bytes.fromhex(evidence['bytes_hex']);assert native==image[begin-0x140000000:end-0x140000000]
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);decoder.detail=True
    for instruction in decoder.disasm(native,begin):
        if (instruction.mnemonic=='call' or instruction.mnemonic.startswith('j')) and instruction.operands[0].type==X86_OP_IMM:
            assert begin<=instruction.operands[0].imm<end, 'Fixture must not call external host code'
    (directory/'playback_native_fixture.h').write_text('static const unsigned char native_head_bytes[] = {'+','.join(str(x) for x in native)+'};\n',encoding='utf-8')
    target=directory/'test_playback_reads.exe'
    command=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-Wl,--disable-dynamicbase,--image-base,0x140000000',
             '-I',str(directory),'-I','sdk/include','-I','sdk/backend/live','sdk/tests/test_playback_reads.c','-o',str(target)]
    subprocess.run(command,cwd=ROOT,check=True)
    return subprocess.run([str(target)],cwd=directory,timeout=30).returncode
if __name__=='__main__':
    with tempfile.TemporaryDirectory(prefix='sv2-playback-reads-') as temporary: raise SystemExit(run(temporary))
