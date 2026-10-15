"""
inspect_pe.py - 静态分析 synthv-studio.exe PE 结构
"""
import pefile
import datetime

EXE_PATH = r"C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe"

def analyze_pe():
    pe = pefile.PE(EXE_PATH)
    ts = datetime.datetime.fromtimestamp(pe.FILE_HEADER.TimeDateStamp, tz=datetime.timezone.utc)
    print("=" * 60)
    print(f"Target: {EXE_PATH}")
    print(f"Compile Time (UTC): {ts}")
    print(f"Machine: {hex(pe.FILE_HEADER.Machine)} (x86_64)")
    print(f"ImageBase: {hex(pe.OPTIONAL_HEADER.ImageBase)}")
    print(f"EntryPoint RVA: {hex(pe.OPTIONAL_HEADER.AddressOfEntryPoint)}")
    print("=" * 60)

    print("\n[Sections]")
    for s in pe.sections:
        name = s.Name.decode('latin1').strip('\x00')
        print(f"{name:10} VA: {hex(s.VirtualAddress):10} VSize: {hex(s.Misc_VirtualSize):10} RawSize: {s.SizeOfRawData:10} Char: {hex(s.Characteristics)}")

    print("\n[Imports]")
    for entry in pe.DIRECTORY_ENTRY_IMPORT:
        dll = entry.dll.decode('latin1')
        print(f"  {dll:32} ({len(entry.imports)} APIs)")

if __name__ == "__main__":
    analyze_pe()
