# DecompileTargets.py — Ghidra headless postScript：批量反编译 SV2 目标函数并落盘。
#
# 目标来源（会话 1-3 结论，见 docs/WORKLOG.md）：
#   - 注册 helpers：0x140eee270（逐名字注册+二分）、0x140805450（intern 字符串）
#   - 注册原语：0x140f43900（转发到虚注册器）、0x140f2dc40（绑定注册表 push_back）
#   - 闭包 userdata 构造：0x140f360e0、单例 getter：0x140f08af0
#   - 6 个注册器：0x140b972f0 / 0x140ba7dd0 / 0x140bb2b40 / 0x140bca890 / 0x140bcf0b0
#   - 直挂族实现：0x140761330（共享 placement-construct 分发器）
#   - 闭包表 slot 函数（setCurrentGroup 表 0x14159a650 的全部槽）
# 输出：captures/ghidra-decompile/<name>_<va>.c 逐个函数伪代码 + summary.json
#
# Ghidra headless 运行（tools/run_ghidra_decompile.ps1 包装）：
#   analyzeHeadless <proj> SV2 -import synthv-unpacked-fixed.exe -postScript DecompileTargets.py -deleteProject
# @category SV2
# @runtime Jython
import json
import os

from ghidra.app.decompiler import DecompInterface
from ghidra.util.task import ConsoleTaskMonitor

BASE = 0x140000000
OUT_DIR = os.path.join(os.environ["SV2_CAPTURES"], "ghidra-decompile")

TARGETS = {
    "helper_objfactory": 0x140EEE270,
    "helper_view": 0x140805450,
    "register_primitive": 0x140F43900,
    "binding_vector_push": 0x140F2DC40,
    "ctor_userdata": 0x140F360E0,
    "static_init_getter": 0x140F08AF0,
    "reg_maineditorview": 0x140B972F0,
    "reg_trackmixer": 0x140BA7DD0,
    "reg_pitchcurve": 0x140BB2B40,
    "reg_objectfactory": 0x140BCA890,
    "reg_sv_namespace": 0x140BCF0B0,
    "shared_construct_dispatch": 0x140761330,
    "formb_impl_a": 0x140B824F0,
    "formb_impl_b": 0x140B96010,
    # setCurrentGroup 闭包表槽
    "scg_slot0": 0x140B91AF0,
    "scg_slot2": 0x140B91B30,
    "scg_slot3": 0x140B91B60,
    "scg_slot5": 0x140B91B70,
}

fm = currentProgram.getFunctionManager()
di = DecompInterface()
di.openProgram(currentProgram)
monitor = ConsoleTaskMonitor()

if not os.path.isdir(OUT_DIR):
    os.makedirs(OUT_DIR)

summary = []
for name, va in sorted(TARGETS.items()):
    addr = currentProgram.getAddressFactory().getAddress("0x%X" % va)
    func = fm.getFunctionContaining(addr)
    if func is None:
        # 无函数定义则强制创建
        body = currentProgram.getAddressSet(addr, addr.add(0x400))
        try:
            createFunction(addr, name)
            func = fm.getFunctionContaining(addr)
        except:
            pass
    rec = {"name": name, "va": "0x%X" % va}
    if func is None:
        rec["error"] = "no function at address"
        summary.append(rec)
        continue
    rec["ghidra_name"] = func.getName()
    rec["entry"] = str(func.getEntryPoint())
    res = di.decompileFunction(func, 120, monitor)
    if res.decompileCompleted():
        code = res.getDecompiledFunction().getC()
        path = os.path.join(OUT_DIR, "%s_%X.c" % (name, va))
        with open(path, "w") as f:
            f.write(code)
        rec["lines"] = code.count("\n")
        rec["file"] = path
    else:
        rec["error"] = str(res.getErrorMessage())
    summary.append(rec)

with open(os.path.join(OUT_DIR, "summary.json"), "w") as f:
    json.dump(summary, f, indent=1)

print("SV2 decompile done: %d targets -> %s" % (len(summary), OUT_DIR))
