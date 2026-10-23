"""Build and run native boundary regressions without launching Synthesizer V."""
from pathlib import Path
import subprocess
import sys
import tempfile
import importlib.util

ROOT = Path(__file__).resolve().parents[2]


def main():
    subprocess.run([sys.executable, "-X", "utf8", "tools/run_playback_read_boundaries.py"], cwd=ROOT, check=True)
    for compiler, standard in (("gcc", "c11"), ("g++", "c++20")):
        subprocess.run([compiler, f"-std={standard}", "-Wall", "-Wextra", "-Werror",
                        "-fsyntax-only", "-I", "sdk/include", "-I", "sdk/backend/live",
                        "-x", "c++" if compiler == "g++" else "c", "-"],
                       input='#include "sv_sdk.h"\n#include "sv_mock.h"\n#include "sv_rpc_dispatcher.h"\n#include "sv_layout.h"\n',
                       text=True, cwd=ROOT, check=True)

    with tempfile.TemporaryDirectory(prefix="sv2-regressions-") as directory:
        cache_test=Path(directory)/'test_probe_thunk_cache.exe'
        subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror',
                        'adapter/tests/test_probe_thunk_cache.c','-o',str(cache_test)],cwd=ROOT,check=True)
        subprocess.run([str(cache_test)],cwd=directory,check=True,timeout=30)
        cores=(ROOT/'sdk/backend/live/sv_cores.c').read_text(encoding='utf-8')
        start=cores.index('static volatile LONG s_initialized;')
        end=cores.index('/* Root/editor and Project read snapshots',start)
        (Path(directory)/'init_under_test.c').write_text('#include "sv_internal.h"\n'+cores[start:end],encoding='utf-8')
        adapter=(ROOT/'adapter/src/main.c').read_text(encoding='utf-8')
        start=adapter.index('static DWORD WINAPI AdapterInitThread(')
        end=adapter.index('/* ============================================================================',start)
        (Path(directory)/'adapter_init_under_test.c').write_text(adapter[start:end],encoding='utf-8')
        for label,source in (('live','sdk/tests/test_initialization.c'),('adapter','adapter/tests/test_initialization.c'),
                             ('mock','sdk/tests/test_mock_initialization.c'),
                             ('mock_lifecycle','sdk/tests/test_mock_lifecycle.c')):
            target=Path(directory)/('test_initialization_'+label+'.exe')
            command=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',directory,
                     '-I','sdk/include','-I','sdk/backend/live',source,'-o',str(target)]
            if label in ('mock','mock_lifecycle'):command[1:1]=['-Wno-unused-function','-Wno-missing-field-initializers']
            subprocess.run(command,cwd=ROOT,check=True)
            subprocess.run([str(target)]+([str(ROOT/'captures/synthv-unpacked-fixed.exe')] if label=='live' else []),
                           cwd=directory,check=True,timeout=30)
        control_spec = importlib.util.spec_from_file_location("playback_controls", ROOT / "tools/run_playback_control_boundaries.py")
        control_module = importlib.util.module_from_spec(control_spec)
        control_spec.loader.exec_module(control_module)
        if control_module.run(Path(directory) / "playback-controls"):
            raise RuntimeError("Playback control admission failed")
        database=Path(directory)/"test_database_contract.exe"
        database_mock=Path(directory)/"database_mock.o"
        # Match the production mock flags: this legacy TU has pre-existing
        # initializer/unused-function warnings. Keep the new test itself strict.
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-I","sdk/include","-c",
                        "sdk/backend/mock/sv_mock.c","-o",str(database_mock)],cwd=ROOT,check=True)
        math_source=(ROOT/'sdk/backend/live/sv_live.c').read_text(encoding='utf-8')
        start=math_source.index('#include "../../core/sv_math_contract.h"')
        end=math_source.index('/* ============================================================================',start)
        math_native=Path(directory)/'math_under_test.c'
        math_native.write_text(math_source[start:end].replace('../../core/sv_math_contract.h',
            (ROOT/'sdk/core/sv_math_contract.h').as_posix()),encoding='utf-8')
        for backend,implementation in (('mock',database_mock),('live',math_native)):
            target=Path(directory)/('test_math_'+backend+'.exe')
            subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I','sdk/include',
                            'sdk/tests/test_math.c',str(implementation),'-o',str(target)],cwd=ROOT,check=True)
            subprocess.run([str(target)],cwd=directory,check=True,timeout=30)
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-I","sdk/include",
                        "sdk/tests/test_database_contract.c",str(database_mock),"-o",str(database)],cwd=ROOT,check=True)
        subprocess.run([str(database)],cwd=directory,check=True,timeout=30)
        automation_contract=Path(directory)/"test_automation_contract.exe"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-I","sdk/include",
                        "sdk/tests/test_automation_contract.c",str(database_mock),"-o",str(automation_contract)],cwd=ROOT,check=True)
        subprocess.run([str(automation_contract)],cwd=directory,check=True,timeout=30)
        note_contract=Path(directory)/"test_mock_note_contract.exe"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-I","sdk/include",
                        "sdk/tests/test_mock_note_contract.c",str(database_mock),"-o",str(note_contract)],cwd=ROOT,check=True)
        subprocess.run([str(note_contract)],cwd=directory,check=True,timeout=30)
        for name,extra in (("project_singers",[]),("rpc_singers",["sdk/core/sv_rpc_singers.c","sdk/core/sv_bridge_json.c","sdk/third_party/yyjson/yyjson.c"])):
            target=Path(directory)/("test_"+name+".exe")
            subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-I","sdk/include",
                            "sdk/tests/test_"+name+".c",*extra,"-o",str(target)],cwd=ROOT,check=True)
            subprocess.run([str(target)],cwd=directory,check=True,timeout=30)
        voice = Path(directory) / "test_voice_reads.exe"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_voice_reads.c", "-o", str(voice)], cwd=ROOT, check=True)
        subprocess.run([str(voice)], cwd=directory, check=True, timeout=30)
        installed_database = Path(directory) / "test_installed_database.exe"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_installed_database.c",
                        "-o", str(installed_database)], cwd=ROOT, check=True)
        subprocess.run([str(installed_database)], cwd=directory, check=True, timeout=30)
        installed_rpc = Path(directory) / "test_rpc_installed_database.exe"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", "sdk/include",
                        "sdk/tests/test_rpc_installed_database.c", "sdk/core/sv_rpc_installed_database.c",
                        "sdk/core/sv_bridge_json.c", "sdk/third_party/yyjson/yyjson.c", "-o", str(installed_rpc)],
                       cwd=ROOT, check=True)
        subprocess.run([str(installed_rpc)], cwd=directory, check=True, timeout=30)
        voice_arguments=Path(directory)/"test_voice_arguments.exe"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-Wl,--disable-dynamicbase,--image-base,0x140000000","-I","sdk/include","-I","sdk/backend/live",
                        "sdk/tests/test_voice_arguments.c","-o",str(voice_arguments)],cwd=ROOT,check=True)
        subprocess.run([str(voice_arguments)],cwd=directory,check=True,timeout=30)
        selection_source = (ROOT / "sdk/backend/live/sv_live.c").read_text(encoding="utf-8")
        f0_start = selection_source.index('typedef struct {', selection_source.index(' * Acoustic Trajectory Sampling Implementation'))
        f0_end = selection_source.index('/* ============================================================================\n * Mathematical Calculations', f0_start)
        (Path(directory) / 'computed_pitch_under_test.c').write_text(selection_source[f0_start:f0_end], encoding='utf-8')
        f0_exe = Path(directory) / 'test_computed_pitch.exe'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', directory,
                        '-I', 'sdk/include', '-I', 'sdk/backend/live', 'sdk/tests/test_computed_pitch.c',
                        'sdk/backend/live/sv_thunk_tables.c', '-o', str(f0_exe)], cwd=ROOT, check=True)
        subprocess.run([str(f0_exe)], cwd=directory, check=True, timeout=30)
        selection_start = selection_source.index("/* Editor selection ABI:")
        selection_end = selection_source.index("/* End Editor selection ABI. */", selection_start)
        (Path(directory) / "editor_selection_under_test.c").write_text(selection_source[selection_start:selection_end], encoding="utf-8")
        for test, extra in (("editor_selection", ["sdk/backend/live/sv_thunk_tables.c"]), ("thunk_object_setter", []),
                            ("track_creation", ["sdk/backend/live/sv_thunk_tables.c"])):
            target = Path(directory) / ("test_"+test+".exe")
            subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                            "-Wl,--disable-dynamicbase,--image-base,0x140000000", "-I", directory,
                            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_"+test+".c", *extra, "-o", str(target)], cwd=ROOT, check=True)
            subprocess.run([str(target)], cwd=directory, check=True, timeout=30)
        session_source = (ROOT / "sdk/backend/live/sv_cores.c").read_text(encoding="utf-8")
        history_start = session_source.index("/* Project history ABI:")
        history_end = session_source.index("/* End Project history ABI. */", history_start)
        (Path(directory) / "history_under_test.c").write_text(session_source[history_start:history_end], encoding="utf-8")
        history_exe = Path(directory) / "test_history_boundary.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", directory, "-I", "sdk/include", "-I", "sdk/backend/live",
            "sdk/tests/test_history_boundary.c", "-o", str(history_exe),
        ], cwd=ROOT, check=True)
        subprocess.run([str(history_exe)], cwd=directory, check=True, timeout=30)
        session_start = session_source.index("/* Script session ABI lives in sv_layout.h.")
        session_end = session_source.index("/* ---- end script session ABI", session_start)
        (Path(directory) / "session_under_test.c").write_text(session_source[session_start:session_end], encoding="utf-8")
        session_exe = Path(directory) / "test_session_lifecycle.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", directory, "-I", "sdk/include", "-I", "sdk/backend/live",
            "sdk/tests/test_session_lifecycle.c", "-o", str(session_exe),
        ], cwd=ROOT, check=True)
        subprocess.run([str(session_exe)], cwd=directory, check=True, timeout=30)

        # Compile the actual JSON boundary separately from unrelated legacy RPCs.
        project_source = (ROOT / "sdk/backend/live/sv_rpc_legacy.c").read_text(encoding="utf-8")
        def legacy_function(signature):
            start = project_source.index(signature)
            return project_source[start:project_source.index('\n}', start) + 2]
        diag_start = project_source.index("typedef struct { char result[512]; sv_error_t status; } DiagChainRead;")
        diag_end = project_source.index("/* Lightweight JSON string helper", diag_start)
        (Path(directory) / "diag_chain_under_test.c").write_text(project_source[diag_start:diag_end], encoding="utf-8")
        diagnostic = Path(directory) / "test_diag_chain.exe"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-I", directory, "-I", "sdk/include", "-I", "sdk/backend/live",
                        "sdk/tests/test_diag_chain.c", "sdk/third_party/yyjson/yyjson.c",
                        "-o", str(diagnostic)], cwd=ROOT, check=True)
        subprocess.run([str(diagnostic)], cwd=directory, check=True, timeout=30)
        chain_start = project_source.index("typedef struct {\n    char steps[1024];")
        chain_end = project_source.index("typedef struct {\n    const char* source;", chain_start)
        (Path(directory) / "invoke_chain_under_test.c").write_text(project_source[chain_start:chain_end], encoding="utf-8")
        chain = Path(directory) / "test_invoke_chain_arity.exe"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-I", directory, "-I", "sdk/include", "-I", "sdk/backend/live",
                        "sdk/tests/test_invoke_chain_arity.c", "sdk/backend/live/sv_thunk_tables.c",
                        "sdk/core/sv_bridge_json.c",
                        "sdk/third_party/yyjson/yyjson.c", "-o", str(chain)], cwd=ROOT, check=True)
        subprocess.run([str(chain)], cwd=directory, check=True, timeout=30)
        project_start = project_source.index("static void project_open_rpc(")
        project_end = project_source.index("/* Track-add JSON boundary:", project_start)
        (Path(directory) / "project_open_under_test.c").write_text(
            project_source[project_start:project_end], encoding="utf-8")
        project_json = Path(directory) / "test_rpc_project.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", directory, "-I", "sdk/include", "sdk/tests/test_rpc_project.c",
            "sdk/core/sv_bridge_json.c", "sdk/third_party/yyjson/yyjson.c", "-o", str(project_json),
        ], cwd=ROOT, check=True)
        subprocess.run([str(project_json)], cwd=directory, check=True, timeout=30)
        add_start = project_source.index("typedef struct { const char* name; int index; sv_error_t status; } AddTrackRpc;")
        add_end = project_source.index("\nint sv_rpc_dispatch(", add_start)
        (Path(directory) / "track_add_under_test.c").write_text(
            legacy_function('static bool rpc_unique_fields(') + '\n' + project_source[add_start:add_end], encoding="utf-8")
        track_json = Path(directory) / "test_rpc_track_add.exe"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-I", directory, "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_rpc_track_add.c",
                        "sdk/core/sv_bridge_json.c", "sdk/third_party/yyjson/yyjson.c", "-o", str(track_json)], cwd=ROOT, check=True)
        subprocess.run([str(track_json)], cwd=directory, check=True, timeout=30)

        executable = Path(directory) / "test_bridge_json.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_bridge_json.c",
            "sdk/backend/live/sv_thunk_tables.c", "sdk/core/sv_bridge_json.c", "sdk/third_party/yyjson/yyjson.c",
            "-o", str(executable),
        ], cwd=ROOT, check=True)
        subprocess.run([str(executable)], cwd=directory, check=True, timeout=30)

        result_pages = Path(directory) / 'test_bridge_results.exe'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
                        '-I', 'sdk/include', '-I', 'sdk/backend/live', 'sdk/tests/test_bridge_results.c',
                        'sdk/core/sv_bridge_json.c', 'sdk/third_party/yyjson/yyjson.c',
                        '-o', str(result_pages)], cwd=ROOT, check=True)
        subprocess.run([str(result_pages)], cwd=directory, check=True, timeout=30)

        strings = Path(directory) / "test_thunk_strings.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_thunk_strings.c",
            "-o", str(strings),
        ], cwd=ROOT, check=True)
        subprocess.run([str(strings)], cwd=directory, check=True, timeout=30)

        values = Path(directory) / "test_thunk_values.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_thunk_values.c",
            "-o", str(values),
        ], cwd=ROOT, check=True)
        subprocess.run([str(values)], cwd=directory, check=True, timeout=30)

        namespace = Path(directory) / "test_sv_namespace_lifetime.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_sv_namespace_lifetime.c",
            "-o", str(namespace),
        ], cwd=ROOT, check=True)
        subprocess.run([str(namespace)], cwd=directory, check=True, timeout=30)

        automation = Path(directory) / "test_automation_reads.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_automation_reads.c",
            "sdk/backend/live/sv_thunk_tables.c", "-o", str(automation),
        ], cwd=ROOT, check=True)
        subprocess.run([str(automation)], cwd=directory, check=True, timeout=30)

        fx = Path(directory) / "test_fx_reads.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_fx_reads.c",
            "sdk/backend/live/sv_thunk_tables.c", "-o", str(fx),
        ], cwd=ROOT, check=True)
        subprocess.run([str(fx)], cwd=directory, check=True, timeout=30)

        note_text = Path(directory) / "test_note_text_reads.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_note_text_reads.c",
            "-o", str(note_text),
        ], cwd=ROOT, check=True)
        subprocess.run([str(note_text)], cwd=directory, check=True, timeout=30)

        ref_offsets = Path(directory) / "sv_scalar_setters.o"
        subprocess.run([
            "g++", "-std=c++20", "-fno-exceptions", "-fno-rtti",
            "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "-I", "sdk/backend/live", "-c", "sdk/backend/live/sv_scalar_setters.cpp",
            "-o", str(ref_offsets),
        ], cwd=ROOT, check=True)

        numeric_source = (ROOT / "sdk/backend/live/sv_access.c").read_text(encoding="utf-8")
        start = numeric_source.index("static sv_error_t note_set_pitch(")
        end = numeric_source.index("/* ---- Note text setter entrypoints ---- */", start)
        numeric = numeric_source[start:end]
        for signature in ("sv_error_t sv_note_set_pitch(", "sv_error_t sv_note_set_onset(",
                          "sv_error_t sv_note_set_duration(", "sv_error_t sv_note_set_pitch_direct("):
            start = numeric_source.index(signature)
            numeric += numeric_source[start:numeric_source.index("\n}", start)+3]
        start = numeric_source.index("static sv_error_t note_set_text(")
        end = numeric_source.index("sv_error_t sv_note_set_pitch(", start)
        numeric += numeric_source[start:end]
        for signature in ("sv_error_t sv_note_set_lyrics(", "sv_error_t sv_note_set_phonemes("):
            start = numeric_source.index(signature)
            numeric += numeric_source[start:numeric_source.index("\n}", start)+3]
        for signature in ("sv_error_t sv_note_group_add_note(", "sv_error_t sv_note_group_remove_note("):
            start = numeric_source.index(signature)
            numeric += numeric_source[start:numeric_source.index("\n}", start)+3]
        for signature in ("sv_error_t sv_track_set_muted(", "sv_error_t sv_track_set_solo(",
                          "sv_error_t sv_track_set_bounced(", "sv_error_t sv_track_set_name(",
                          "sv_error_t sv_note_group_set_name("):
            start = numeric_source.index(signature)
            numeric += numeric_source[start:numeric_source.index("\n}", start)+3]
        timeaxis_source = (ROOT / "sdk/backend/live/sv_live.c").read_text(encoding="utf-8")
        for signature in ("sv_error_t sv_timeaxis_add_tempo_mark(", "sv_error_t sv_timeaxis_remove_tempo_mark(",
                          "sv_error_t sv_timeaxis_add_meter_mark(", "sv_error_t sv_timeaxis_remove_meter_mark(",
                          "sv_error_t sv_group_ref_set_database(","sv_error_t sv_track_set_database(",
                          "sv_error_t sv_playback_seek("):
            start = timeaxis_source.index(signature)
            numeric += timeaxis_source[start:timeaxis_source.index("\n}", start)+3]
        for signature in ("sv_error_t sv_automation_add_point(", "sv_error_t sv_automation_remove_point("):
            start = timeaxis_source.index(signature)
            numeric += timeaxis_source[start:timeaxis_source.index("\n}", start)+3]
        for signature in ("sv_error_t sv_mixer_set_gain_db(", "sv_error_t sv_mixer_set_pan("):
            start = timeaxis_source.index(signature)
            numeric += timeaxis_source[start:timeaxis_source.index("\n}", start)+3]
        thunk_source = (ROOT / "sdk/backend/live/sv_thunk.c").read_text(encoding="utf-8")
        start = thunk_source.index("void sv_thunk_var_double(")
        numeric += thunk_source[start:thunk_source.index("\n}", start)+3]
        (Path(directory)/"note_numeric_under_test.c").write_text(numeric, encoding="utf-8")
        numeric_exe = Path(directory)/"test_note_numeric_setters.exe"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-Wl,--disable-dynamicbase,--image-base,0x140000000", "-I", directory,
                        "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_note_numeric_setters.c",
                        "sdk/backend/live/sv_thunk_tables.c", str(ref_offsets), "-o", str(numeric_exe)], cwd=ROOT, check=True)
        subprocess.run([str(numeric_exe)], cwd=directory, check=True, timeout=30)

        # Track/Group names are tested above through the exact public wrappers
        # and shared production C++ owner. The old raw-core fixture is archived
        # under captures/revalidation-20261018/name-setters-v1/before-v1/.
        offsets = Path(directory) / "test_native_offsets.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_native_offsets.c",
            "sdk/backend/live/sv_access.c", "sdk/backend/live/sv_cores.c", "sdk/backend/live/sv_live.c",
            "sdk/backend/live/sv_voice.c",
            "sdk/backend/live/sv_automation.c",
            "sdk/backend/live/sv_thunk_tables.c", str(ref_offsets), "-o", str(offsets),
        ], cwd=ROOT, check=True)
        subprocess.run([str(offsets)], cwd=directory, check=True, timeout=30)

        semantics = Path(directory) / "test_layout_semantics.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_layout_semantics.c",
            "sdk/backend/live/sv_access.c", "sdk/backend/live/sv_cores.c", "sdk/backend/live/sv_live.c",
            "sdk/backend/live/sv_voice.c",
            "sdk/backend/live/sv_automation.c",
            "sdk/backend/live/sv_thunk_tables.c", str(ref_offsets), "-o", str(semantics),
        ], cwd=ROOT, check=True)
        subprocess.run([str(semantics)], cwd=directory, check=True, timeout=30)

        mock = Path(directory) / "sv_mock.o"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-I", "sdk/include",
            "-c", "sdk/backend/mock/sv_mock.c", "-o", str(mock),
        ], cwd=ROOT, check=True)
        voice_rpc = Path(directory) / "test_rpc_voice.exe"
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", "sdk/include",
                        "sdk/tests/test_rpc_voice.c", str(mock), "sdk/core/sv_bridge_json.c", "sdk/third_party/yyjson/yyjson.c",
                        "-o", str(voice_rpc)], cwd=ROOT, check=True)
        subprocess.run([str(voice_rpc)], cwd=directory, check=True, timeout=30)
        rpc_offsets = Path(directory) / "test_rpc_ref.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "sdk/tests/test_rpc_ref.c", str(mock),
            "sdk/core/sv_bridge_json.c", "sdk/third_party/yyjson/yyjson.c", "-o", str(rpc_offsets),
        ], cwd=ROOT, check=True)
        subprocess.run([str(rpc_offsets)], cwd=directory, check=True, timeout=30)

        timeaxis_rpc = Path(directory) / "test_rpc_timeaxis.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", "sdk/include",
            "sdk/tests/test_rpc_timeaxis.c", "sdk/core/sv_rpc_timeaxis.c", "sdk/core/sv_bridge_json.c",
            "sdk/third_party/yyjson/yyjson.c", "-o", str(timeaxis_rpc),
        ], cwd=ROOT, check=True)
        subprocess.run([str(timeaxis_rpc)], cwd=directory, check=True, timeout=30)

        mock_bridge = Path(directory) / "test_mock_bridge.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", "sdk/include", "sdk/tests/test_mock_bridge.c", str(mock),
            "sdk/backend/mock/sv_mock_bridge.c", "sdk/core/sv_bridge_json.c",
            "sdk/core/sv_rpc_scalar.c", "sdk/core/sv_rpc_singers.c", "sdk/core/sv_rpc_installed_database.c",
            "sdk/third_party/yyjson/yyjson.c",
            "-o", str(mock_bridge),
        ], cwd=ROOT, check=True)
        subprocess.run([str(mock_bridge)], cwd=directory, check=True, timeout=30)

        # Preserve the actual mock-model text/long-list tests against the new
        # production read owner; controlled failure stubs are tested separately.
        legacy_reads = Path(directory) / 'test_rpc_legacy_reads.exe'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', directory,
                        '-I', 'sdk/include', 'sdk/tests/test_rpc_legacy_reads.c', str(mock),
                        'sdk/core/sv_bridge_json.c', 'sdk/third_party/yyjson/yyjson.c', '-o', str(legacy_reads)], cwd=ROOT, check=True)
        subprocess.run([str(legacy_reads)], cwd=directory, check=True, timeout=30)

        bind_start = project_source.index("/* Bind only a descriptor already readable")
        bind_end = project_source.index("static int rpc_dispatch_legacy(", bind_start)
        bind_source = legacy_function('static void rpc_json_result(') + '\n' + legacy_function('static bool rpc_track_index(') + '\n' + project_source[bind_start:bind_end]
        for name in ('reads', 'control', 'mixer', 'main_ref'):
            bind_source = bind_source.replace('#include "sv_rpc_'+name+'.h"', '')
        (Path(directory) / 'bind_database_under_test.c').write_text(bind_source, encoding='utf-8')
        bind = Path(directory) / 'test_rpc_bind_database.exe'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', directory,
                        '-I', 'sdk/include', 'sdk/tests/test_rpc_bind_database.c',
                        'sdk/core/sv_bridge_json.c', 'sdk/third_party/yyjson/yyjson.c', '-o', str(bind)], cwd=ROOT, check=True)
        subprocess.run([str(bind)], cwd=directory, check=True, timeout=30)

        voice_start = project_source.index("/* Acoustic scalar RPC:")
        batch_start = project_source.index("/* Batch insertion RPC:")
        batch_source = legacy_function('static void rpc_json_result(') + '\n' + legacy_function('static bool rpc_track_index(') + '\n'
        edit_start = project_source.index("/* Single-note RPC:")
        batch_source += project_source[batch_start:edit_start]
        (Path(directory) / 'add_notes_under_test.c').write_text(batch_source, encoding='utf-8')
        batch_write = Path(directory) / 'test_rpc_add_notes.exe'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', directory,
                        '-I', 'sdk/include', 'sdk/tests/test_rpc_add_notes.c',
                        'sdk/core/sv_bridge_json.c', 'sdk/third_party/yyjson/yyjson.c', '-o', str(batch_write)], cwd=ROOT, check=True)
        subprocess.run([str(batch_write)], cwd=directory, check=True, timeout=30)

        edit_source = '\n'.join(legacy_function(sig) for sig in ('static bool rpc_unique_fields(', 'static bool rpc_note_time(', 'static bool rpc_note_text('))
        edit_source += '\n' + project_source[edit_start:voice_start]
        edit_source = edit_source.replace('#include "sv_rpc_pitch.h"', '')
        (Path(directory) / 'edit_note_under_test.c').write_text(edit_source, encoding='utf-8')
        edit_write = Path(directory) / 'test_rpc_edit_note.exe'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', directory,
                        '-I', 'sdk/include', 'sdk/tests/test_rpc_edit_note.c',
                        'sdk/third_party/yyjson/yyjson.c', '-o', str(edit_write)], cwd=ROOT, check=True)
        subprocess.run([str(edit_write)], cwd=directory, check=True, timeout=30)

        pitch_write = Path(directory) / 'test_rpc_pitch.exe'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', directory,
                        '-I', 'sdk/include', 'sdk/tests/test_rpc_pitch.c',
                        'sdk/core/sv_bridge_json.c', 'sdk/third_party/yyjson/yyjson.c', '-o', str(pitch_write)], cwd=ROOT, check=True)
        subprocess.run([str(pitch_write)], cwd=directory, check=True, timeout=30)

        mixer_helpers = '\n'.join(legacy_function(sig) for sig in
            ('static bool rpc_track_index(', 'static bool rpc_unique_fields('))
        (Path(directory)/'mixer_helpers_under_test.c').write_text(mixer_helpers, encoding='utf-8')
        (Path(directory)/'main_ref_helpers_under_test.c').write_text(mixer_helpers, encoding='utf-8')
        for name in ('reads', 'control', 'mixer', 'main_ref', 'track_name', 'scalar'):
            target = Path(directory)/('test_rpc_'+name+'.exe')
            extra = ['sdk/core/sv_rpc_scalar.c'] if name == 'scalar' else []
            subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', directory,
                            '-I', 'sdk/include', 'sdk/tests/test_rpc_'+name+'.c',
                            *extra, 'sdk/core/sv_bridge_json.c', 'sdk/third_party/yyjson/yyjson.c', '-o', str(target)],
                           cwd=ROOT, check=True)
            subprocess.run([str(target)], cwd=directory, check=True, timeout=30)

        voice_source = legacy_function('static void rpc_json_result(') + '\n' + legacy_function('static bool rpc_track_index(') + '\n'
        voice_source += project_source[voice_start:bind_start]
        (Path(directory) / 'set_voice_under_test.c').write_text(voice_source, encoding='utf-8')
        voice_write = Path(directory) / 'test_rpc_set_voice.exe'
        subprocess.run(['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror', '-I', directory,
                        '-I', 'sdk/include', 'sdk/tests/test_rpc_set_voice.c',
                        'sdk/core/sv_bridge_json.c', 'sdk/third_party/yyjson/yyjson.c', '-o', str(voice_write)], cwd=ROOT, check=True)
        subprocess.run([str(voice_write)], cwd=directory, check=True, timeout=30)

        for backend, sources in (("mock", [str(mock), "sdk/backend/mock/sv_mock_bridge.c"]),
                                 ("live", ["-DTEST_LIVE_DISPATCH", "sdk/backend/live/sv_rpc_legacy.c", "sdk/core/sv_rpc_timeaxis.c",
                                           "sdk/lib/libsv_live.a", "-luser32"])):
            dispatcher = Path(directory) / ("test_rpc_dispatch_" + backend + ".exe")
            # The full legacy TU retains production's pre-existing warnings;
            # unlike the other tests this links its actual public entry/route.
            subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Wno-unused-function",
                            "-Wno-missing-field-initializers", "-I", "sdk/include", "-I", "sdk/backend/live",
                            "sdk/tests/test_rpc_dispatch.c", "sdk/core/sv_bridge_json.c",
                            "sdk/core/sv_rpc_scalar.c", "sdk/core/sv_rpc_singers.c", "sdk/core/sv_rpc_installed_database.c",
                            "sdk/third_party/yyjson/yyjson.c", *sources, "-o", str(dispatcher)], cwd=ROOT, check=True)
            subprocess.run([str(dispatcher)], cwd=directory, check=True, timeout=30)

        memory = Path(directory) / "test_memory.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-Wl,--disable-dynamicbase,--image-base,0x140000000",
            "-I", "sdk/include", "-I", "sdk/backend/live", "sdk/tests/test_memory.c", "-o", str(memory),
        ], cwd=ROOT, check=True)
        subprocess.run([str(memory)], cwd=directory, check=True, timeout=30)

        # Compile the actual handler in isolation, without DllMain or host I/O.
        source = (ROOT / "adapter/src/main.c").read_text(encoding="utf-8")
        start = source.index("static LONG WINAPI SvCrashVeh(")
        end = source.index("\n/* =====", start)
        (Path(directory) / "crash_handler_under_test.c").write_text(
            source[start:end], encoding="utf-8")
        veh = Path(directory) / "test_crash_log.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
            "-I", directory, "-I", "sdk/backend/live", "adapter/tests/test_crash_log.c", "-o", str(veh),
        ], cwd=ROOT, check=True)
        subprocess.run([str(veh)], cwd=directory, check=True, timeout=30)

        start = source.index("static HWND g_hMainWindow = NULL;")
        end = source.index("__declspec(dllexport) HRESULT WINAPI Proxy_DwmExtendFrameIntoClientArea", start)
        (Path(directory) / "dispatch_under_test.c").write_text(source[start:end], encoding="utf-8")
        dispatch = Path(directory) / "test_dispatch_completion.exe"
        subprocess.run([
            "gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function",
            "-I", directory, "adapter/tests/test_dispatch_completion.c", "-o", str(dispatch),
            "-luser32", "-lshell32",
        ], cwd=ROOT, check=True)
        subprocess.run([str(dispatch)], cwd=directory, check=True, timeout=80)

    subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover",
                    "-s", "sdk/tests", "-p", "test_bridge_live_harness.py"],
                   cwd=ROOT, check=True, timeout=30)
    subprocess.run([sys.executable, "-X", "utf8", "sdk/tests/test_mock_server.py"],
                   cwd=ROOT, check=True, timeout=90)

if __name__ == "__main__":
    main()
