# -*- coding: utf-8 -*-
"""Quan ly ung dung chay ngam - Background App Manager for Windows.

Trang web nho liet ke CAC UNG DUNG BAN TU VIET dang chay ngam (python/node/bat... nam tren o D:, E:...),
khong phai toan bo Windows. Moi ung dung co nut Dong / Mo lai, kem % CPU, RAM, GPU (VRAM) no dang dung.

Chay:  python may_chu.py            -> mo http://127.0.0.1:3099
       python may_chu.py --demo     -> du lieu gia (de chup anh / thu giao dien)
       python may_chu.py --quet     -> in danh sach ra man hinh (JSON)
       python may_chu.py --cong 3100 -> doi cong
Chi dung thu vien chuan cua Python 3.8+ 64-bit (ctypes goi Win32). Khong can cai them gi.
Cau hinh: bam nut "Cai dat" tren trang, hoac chep cau_hinh.vi_du.json thanh cau_hinh.json roi sua.
"""
__version__ = "1.2.0"
import ctypes
import ctypes.wintypes as wt
import json
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if sys.platform != "win32":
    sys.exit("Cong cu nay chi chay tren Windows. / Windows only.")
if ctypes.sizeof(ctypes.c_void_p) != 8:
    sys.exit("Can Python 64-bit (doc bo nho tien trinh 64-bit). / 64-bit Python required.")

if getattr(sys, "frozen", False):   # ban .exe dong goi bang PyInstaller
    THU_MUC = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))   # trang.html nam trong goi
    THU_MUC_DU_LIEU = os.path.dirname(sys.executable)                     # du lieu ghi canh file .exe
else:
    THU_MUC = THU_MUC_DU_LIEU = os.path.dirname(os.path.abspath(__file__))
# Bien moi truong QLCN_DU_LIEU: de du lieu (cau hinh, da thay, log) o thu muc khac - dung khi tu kiem tra
THU_MUC_DU_LIEU = os.environ.get("QLCN_DU_LIEU") or THU_MUC_DU_LIEU
TEP_DA_THAY = os.path.join(THU_MUC_DU_LIEU, "da_thay.json")   # luu cach mo lai ung dung - KHONG dua len git
TEP_CAU_HINH = os.path.join(THU_MUC_DU_LIEU, "cau_hinh.json")


def _doc_cau_hinh():
    try:
        with open(TEP_CAU_HINH, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except Exception as e:
        print("cau_hinh.json loi, dung mac dinh:", e)
        return {}


def _ghi_cau_hinh(d):
    tam = TEP_CAU_HINH + ".tmp"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    os.replace(tam, TEP_CAU_HINH)


def _doi_so(ten, mac_dinh=None):
    if ten in sys.argv:
        i = sys.argv.index(ten)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return mac_dinh


CAU_HINH = _doc_cau_hinh()
CONG = int(_doi_so("--cong") or CAU_HINH.get("cong", 3099))
TU_TAT_SAU = int(CAU_HINH.get("tu_tat_sau_giay", 600))  # khong ai mo trang bay lau thi trang tu tat (0 = khong tat)
_lan_cuoi = time.time()
NO_WINDOW = 0x08000000
DEMO = "--demo" in sys.argv

# ---------------------------------------------------------------- Win32
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
ntdll = ctypes.WinDLL("ntdll")
psapi = ctypes.WinDLL("psapi")

TH32CS_SNAPPROCESS = 0x2
PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_VM_READ = 0x0010


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD),
                ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


class PBI(ctypes.Structure):
    _fields_ = [("Reserved1", ctypes.c_void_p), ("PebBaseAddress", ctypes.c_void_p),
                ("Reserved2", ctypes.c_void_p * 2), ("UniqueProcessId", ctypes.c_void_p),
                ("Reserved3", ctypes.c_void_p)]


class PMC(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("a", ctypes.c_size_t), ("b", ctypes.c_size_t), ("c", ctypes.c_size_t),
                ("d", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]


k32.OpenProcess.restype = wt.HANDLE
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE


def danh_sach_tien_trinh():
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    e = PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(e)
    ra = {}
    ok = k32.Process32FirstW(snap, ctypes.byref(e))
    while ok:
        ra[e.th32ProcessID] = {"pid": e.th32ProcessID, "ppid": e.th32ParentProcessID, "ten": e.szExeFile}
        ok = k32.Process32NextW(snap, ctypes.byref(e))
    k32.CloseHandle(snap)
    return ra


def _doc(h, dia_chi, so_byte):
    buf = ctypes.create_string_buffer(so_byte)
    n = ctypes.c_size_t()
    if not k32.ReadProcessMemory(h, ctypes.c_void_p(dia_chi), buf, so_byte, ctypes.byref(n)):
        return None
    return buf.raw[:n.value]


def _chuoi(h, dia_chi_us):
    raw = _doc(h, dia_chi_us, 16)
    if not raw:
        return ""
    do_dai = int.from_bytes(raw[0:2], "little")
    con_tro = int.from_bytes(raw[8:16], "little")
    if not do_dai or not con_tro:
        return ""
    s = _doc(h, con_tro, do_dai)
    return s.decode("utf-16-le", "replace") if s else ""


def chi_tiet(pid):
    """Duong dan exe, lenh chay, thu muc lam viec, bien moi truong, RAM, gio bat dau."""
    ct = {"exe": "", "lenh": "", "cwd": "", "env": {}, "ram": 0, "bat_dau": 0, "cpu_s": 0.0}
    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    han_che = False
    if not h:
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        han_che = True
    if not h:
        return ct
    try:
        buf = ctypes.create_unicode_buffer(1024)
        n = wt.DWORD(1024)
        if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            ct["exe"] = buf.value
        ft = [wt.FILETIME() for _ in range(4)]
        if k32.GetProcessTimes(h, *[ctypes.byref(f) for f in ft]):
            t = (ft[0].dwHighDateTime << 32) | ft[0].dwLowDateTime
            ct["bat_dau"] = t / 1e7 - 11644473600
            ct["cpu_s"] = (((ft[2].dwHighDateTime << 32) | ft[2].dwLowDateTime) +
                           ((ft[3].dwHighDateTime << 32) | ft[3].dwLowDateTime)) / 1e7
        pmc = PMC()
        pmc.cb = ctypes.sizeof(pmc)
        if psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            ct["ram"] = pmc.WorkingSetSize
        if han_che:
            return ct
        pbi = PBI()
        if ntdll.NtQueryInformationProcess(h, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None) != 0:
            return ct
        raw = _doc(h, pbi.PebBaseAddress + 0x20, 8)
        if not raw:
            return ct
        pp = int.from_bytes(raw, "little")
        ct["cwd"] = _chuoi(h, pp + 0x38).rstrip("\\") or ""
        ct["lenh"] = _chuoi(h, pp + 0x70)
        env_ptr = int.from_bytes(_doc(h, pp + 0x80, 8) or b"\0" * 8, "little")
        env_size = int.from_bytes(_doc(h, pp + 0x3F0, 8) or b"\0" * 8, "little")
        if env_ptr and 0 < env_size < 1 << 20:
            blk = _doc(h, env_ptr, env_size)
            if blk:
                for dong in blk.decode("utf-16-le", "replace").split("\0"):
                    if "=" in dong[1:]:
                        k, v = dong.split("=", 1) if not dong.startswith("=") else ("", "")
                        if k:
                            ct["env"][k] = v
    finally:
        k32.CloseHandle(h)
    return ct


def pham_vi_dia_chi(ip):
    """'may' = chi may nay goi duoc (127.x, ::1); 'mang' = may khac trong mang LAN/Internet cung goi duoc."""
    ip = ip.strip("[]").lower()
    if ip.startswith("127.") or ip in ("::1", "localhost"):
        return "may"
    return "mang"


def phan_tich_netstat(out):
    """Doc 'netstat -ano' -> {pid: [{"giao_thuc","dia_chi","cong","pham_vi"}]} cho cong dang NGHE (TCP) / dang GIU (UDP).
    Khong dua vao chu LISTENING (Windows ngon ngu khac dich chu nay): TCP dang nghe co dia chi ben kia la x:0."""
    ra = {}
    for d in out.splitlines():
        p = d.split()
        if len(p) < 4 or p[0].upper() not in ("TCP", "UDP"):
            continue
        giao_thuc = p[0].upper()
        try:
            dia_chi, cong = p[1].rsplit(":", 1)
            cong, pid = int(cong), int(p[-1])
        except ValueError:
            continue
        if giao_thuc == "TCP":
            if len(p) < 5 or not p[2].endswith(":0"):
                continue   # ket noi dang mo toi noi khac, khong phai cong dang nghe
        elif cong >= 49152:
            continue       # UDP cong tam (hoi DNS...) - nhieu va khong co y nghia
        muc = {"giao_thuc": giao_thuc, "dia_chi": dia_chi, "cong": cong, "pham_vi": pham_vi_dia_chi(dia_chi)}
        if muc not in ra.setdefault(pid, []):
            ra[pid].append(muc)
    return ra


def cong_dang_nghe():
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             creationflags=NO_WINDOW, timeout=10).stdout
    except Exception:
        return {}
    return phan_tich_netstat(out)


# ---------------------------------------------------------------- Phan loai
TRINH_THONG_DICH = {"python.exe", "pythonw.exe", "node.exe", "cmd.exe", "powershell.exe", "pwsh.exe",
                    "uv.exe", "uvicorn.exe", "deno.exe", "bun.exe", "java.exe", "javaw.exe",
                    "wscript.exe", "cscript.exe", "bash.exe", "conhost.exe"}
# Tien trinh do cac cong cu nay sinh ra thi bo qua (Claude Code, VS Code, Antigravity...)
TO_TIEN_BO_QUA = {"claude.exe", "code.exe", "antigravity.exe", "language_server.exe", "cursor.exe"}
VO_LENH = {"cmd.exe", "powershell.exe", "pwsh.exe", "bash.exe", "openconsole.exe", "windowsterminal.exe"}
LENH_BO_QUA = re.compile(r"npm-cache\\_npx|\\npm\\node_modules\\npm\\bin|\\\.gemini\\|antigravity|"
                         r"claude-code|\\Microsoft VS Code\\", re.I)
# Noi chua ung dung cua ban. Mac dinh: moi o dia tru C: (D:\ E:\ ...) + thu muc con trong thu muc nguoi dung
# (C:\Users\ten\projects\...), tru AppData va thu muc an (.vscode, .cache...). Doi trong "thu_muc_goc".
_NHA = os.path.expanduser("~").rstrip("\\")
MAC_DINH_GOC = r"(?<![A-Za-z])[D-Zd-z]:\\|" + re.escape(_NHA + "\\") + r"(?!AppData\\|\.)[^\\]+\\"
TEN_SAN = [
    (r"ollama", "Ollama", False),
    (r"ComfyUI", "ComfyUI", False),
    (r"stable-diffusion-webui", "Stable Diffusion WebUI", False),
    (r"jupyter", "Jupyter", False),
]


def nap_cau_hinh():
    """Doc lai cau_hinh.json vao cac bien dung khi quet (goi lai sau khi luu Cai dat tren trang)."""
    global CAU_HINH, DUONG_DE, TEN_BIET, TEN_EXE_CUA_BAN, TEN_PHAN_MEM_KHAC, THU_MUC_AN
    CAU_HINH = _doc_cau_hinh()
    goc = [g for g in CAU_HINH.get("thu_muc_goc") or [] if g.strip()]
    DUONG_DE = (re.compile("|".join(re.escape(g.strip().rstrip("\\/") + "\\") for g in goc), re.I) if goc
                else re.compile(MAC_DINH_GOC, re.I))
    ds = CAU_HINH.get("ten_ung_dung", [])
    # Ten dat tren trang (theo thu muc) dung truoc, roi toi mau regex tu viet, roi ten co san.
    # can_than = True: hoi ky hon truoc khi Dong.
    TEN_BIET = ([(re.escape(x["thu_muc"].rstrip("\\") + "\\"), x["ten"], bool(x.get("can_than")))
                 for x in ds if x.get("thu_muc")] +
                [(x["mau"], x["ten"], bool(x.get("can_than"))) for x in ds if x.get("mau")] + TEN_SAN)
    # Chuong trinh .exe tu viet (khong phai python/node...) muon xep vao "ung dung cua ban"
    TEN_EXE_CUA_BAN = {x["ten"] for x in ds if x.get("exe_cua_ban")}
    # Ten muon xep vao muc "phan mem cai them" du chay bang python/node
    TEN_PHAN_MEM_KHAC = {x["ten"] for x in ds if x.get("phan_mem_khac")}
    # Thu muc nguoi dung bam "An" tren trang
    THU_MUC_AN = {t.lower().rstrip("\\") for t in CAU_HINH.get("an", [])}


nap_cau_hinh()
GIU_KIN = re.compile(r"KEY|TOKEN|SECRET|PASS|AUTH|COOKIE|CRED|SESSION", re.I)


def la_console_tran(p):
    """cmd/powershell mo tay, khong chay script nao."""
    ten = p["ten"].lower()
    if ten not in ("cmd.exe", "powershell.exe", "pwsh.exe", "conhost.exe"):
        return False
    l = p.get("lenh", "")
    return not re.search(r"\.(bat|cmd|ps1|py|js|mjs)\b|/c\s|/k\s|-File", l, re.I)


def tim_ten(chuoi):
    for mau, ten, can_than in TEN_BIET:
        if re.search(mau, chuoi, re.I):
            return ten, can_than
    return None, False


def thu_muc_du_an(p):
    """Thu muc hien thi: thu muc script, goc venv, hoac thu muc lam viec.
    Script truoc venv: script o D:\\bot dung chung venv cua D:\\du-an-khac thi van la 'bot'."""
    exe = p.get("exe", "")
    lenh = p.get("lenh", "")
    for m in re.finditer(r'"?([A-Za-z]:\\[^"]*?\.(?:py|pyw|js|mjs|cjs|bat|cmd|ps1|ts))"?', lenh, re.I):
        dg = m.group(1)
        if DUONG_DE.match(dg):
            return os.path.dirname(dg)
    m = re.search(r"^(.*?)\\\.?venv[^\\]*\\Scripts\\", exe, re.I)
    if m and DUONG_DE.match(m.group(1) + "\\"):
        return m.group(1)
    if p.get("cwd") and DUONG_DE.match(p["cwd"] + "\\"):
        return p["cwd"]
    if DUONG_DE.match(exe):
        return os.path.dirname(exe)
    return p.get("cwd", "")


# Chinh trang nay (ban .py hoac .exe) khong tu liet ke minh
_TU_BO_QUA = {x.lower() for x in (THU_MUC, THU_MUC_DU_LIEU, os.path.dirname(os.path.abspath(sys.argv[0] or ".")))
              if x and len(x) > 3}


def quet():
    ds = danh_sach_tien_trinh()
    toi = os.getpid()
    cong = cong_dang_nghe()
    luc_quet = time.time()
    gpu_pid = dict(gpu_theo_pid)
    env_goc = moi_truong_goc(ds)

    def to_tien(pid, gioi_han=40):
        chuoi = []
        while gioi_han and pid in ds:
            pid = ds[pid]["ppid"]
            if pid in chuoi or pid not in ds:
                break
            chuoi.append(pid)
            gioi_han -= 1
        return chuoi

    _lenh_cache = {}

    def la_terminal(a):
        """Cua so lenh tuong tac (terminal ban go lenh), khong phai 'cmd /c lenh' do cong cu tu chay."""
        if ds[a]["ten"].lower() not in VO_LENH:
            return False
        if a not in _lenh_cache:
            _lenh_cache[a] = chi_tiet(a)["lenh"]
        l = _lenh_cache[a]
        return bool(re.search(r"(^|\s)(/k|-noexit|-i|--login)(\s|$)", l, re.I)) or \
            not re.search(r"(^|\s)(/c|-c|-command|-file|-encodedcommand)(\s|$)", l, re.I)

    ung_vien = {}
    hop_le = {}
    for pid, p in ds.items():
        if pid in (0, 4) or pid == toi:
            continue
        tt = to_tien(pid)
        if toi in tt:
            tt = tt[:tt.index(toi)]   # do chinh trang nay mo -> luon la ung dung cua ban
        # Tien trinh ma VS Code / Cursor / Claude... sinh THANG ra (extension, language server) thi bo.
        # Nhung chuong trinh ban chay trong terminal cua chung (co cmd/powershell/bash o giua) thi giu.
        cong_cu = next((i for i, a in enumerate(tt) if ds[a]["ten"].lower() in TO_TIEN_BO_QUA), None)
        if cong_cu is not None and not any(la_terminal(a) for a in tt[:cong_cu]):
            continue
        if p["ten"].lower() in TO_TIEN_BO_QUA:
            continue
        p.update(chi_tiet(pid))
        exe, lenh, cwd = p["exe"], p["lenh"], p["cwd"]
        if "__CLAUDE_MARK_PATH" in p["env"]:  # vo lenh cua Claude Code, khong phai ung dung
            continue
        if p["ten"].lower() in ("bash.exe", "sh.exe") and not re.search(r"\.sh", lenh, re.I):
            continue  # vo bash mo tay / cua cong cu, khong chay script nao
        if LENH_BO_QUA.search(lenh) or LENH_BO_QUA.search(exe) or any(x in lenh.lower() for x in _TU_BO_QUA):
            continue
        hop_le[pid] = p
        if not exe or exe.lower().startswith(("c:\\windows\\", "c:\\program files")) and \
                p["ten"].lower() not in TRINH_THONG_DICH:
            continue
        thong_dich = p["ten"].lower() in TRINH_THONG_DICH
        if thong_dich:
            tham_chieu = bool(DUONG_DE.search(lenh)) or bool(DUONG_DE.match(exe)) or \
                (cwd and DUONG_DE.match(cwd + "\\") and not re.search(r"\\AppData\\", lenh, re.I))
            if not tham_chieu:
                continue
            p["loai"] = "cua_ban"
        elif DUONG_DE.match(exe):
            ten_biet, _ = tim_ten(exe + " " + lenh)
            # exe tu viet nam trong thu muc du an -> cua ban; con lai la phan mem cai them
            p["loai"] = "cua_ban" if ten_biet in TEN_EXE_CUA_BAN else "khac"
        else:
            continue
        ung_vien[pid] = p

    # Tien trinh con cua ung dung (vd. python goc do venv sinh ra) cung thuoc ung dung do
    them = True
    while them:
        them = False
        for pid, p in hop_le.items():
            if pid not in ung_vien and p["ppid"] in ung_vien and p["ppid"] != pid:
                p["loai"] = ung_vien[p["ppid"]]["loai"]
                ung_vien[pid] = p
                them = True

    # Gom cay: tien trinh co cha cung nam trong danh sach -> thuoc nhom cua cha
    def goc(pid):
        while ds.get(pid, {}).get("ppid") in ung_vien and ds[pid]["ppid"] != pid:
            pid = ds[pid]["ppid"]
        return pid

    nhom = {}
    for pid in ung_vien:
        nhom.setdefault(goc(pid), []).append(pid)

    ket_qua = []
    for g, thanh_vien in nhom.items():
        tv = [ung_vien[x] for x in thanh_vien]
        # bo console tran khong co gi chay ben trong
        if len(tv) == 1 and la_console_tran(tv[0]):
            continue
        goc_p = ung_vien[g]
        # tien trinh dai dien: script that su (bo qua console tran o goc)
        chinh = goc_p
        if la_console_tran(goc_p):
            con = [x for x in tv if x["pid"] != g and not la_console_tran(x)]
            con.sort(key=lambda x: x["bat_dau"])
            if con:
                chinh = con[0]
        thu_muc = thu_muc_du_an(chinh)
        ten, can_than = tim_ten((thu_muc or "") + "\\")
        if not ten:
            ten, can_than = tim_ten(" ".join((chinh["lenh"], goc_p["lenh"], chinh["cwd"])))
        if not ten:
            ten, can_than = tim_ten(" ".join(x["lenh"] + " " + x["cwd"] for x in tv))
        if not ten:  # chi xet exe cua goc (vd. mot phan mem .exe), khong xet python cua venv du an khac
            ten, can_than = tim_ten(goc_p["exe"])
        if not ten:  # ten thu muc cua chinh ung dung (D:\tools\video-dl -> video-dl)
            ten = os.path.basename((thu_muc or "").rstrip("\\")) or chinh["ten"]
        script = ""
        m = re.search(r'([^\\/" ]+\.(?:pyw?|m?js|bat|cmd|ps1))\b', chinh["lenh"], re.I)
        if m:
            script = m.group(1)
        elif "-m " in chinh["lenh"]:
            script = "-m " + chinh["lenh"].split("-m ", 1)[1].split()[0]
        # cong mang tung tien trinh dang giu (chi doc): TCP dang nghe + UDP, kem dia chi va pham vi
        cong_ct = sorted((dict(m, pid=x) for x in thanh_vien for m in cong.get(x, ())),
                         key=lambda m: (m["giao_thuc"], m["cong"], m["dia_chi"]))
        cac_cong = sorted({m["cong"] for m in cong_ct})
        # cach mo lai: goc la console tran -> mo lai lenh cua tien trinh chinh trong cua so moi
        mo_lai = goc_p if not la_console_tran(goc_p) else chinh
        env_rieng = {k: v for k, v in mo_lai["env"].items()
                     if env_goc.get(k) != v and not GIU_KIN.search(k) and len(v) < 500
                     and not re.match(r"(__)?CLAUDE|EFC_|__PYVENV|GIT_|GCM_", k, re.I)
                     and k.upper() not in ("PROMPT", "PATH", "PSMODULEPATH", "_OLD_VIRTUAL_PATH",
                                           "_OLD_VIRTUAL_PROMPT", "VIRTUAL_ENV_PROMPT")}
        loai = "cua_ban" if any(x["loai"] == "cua_ban" for x in tv) else "khac"
        if ten in TEN_PHAN_MEM_KHAC:
            loai = "khac"
        ket_qua.append({
            "khoa": khoa_mo_lai(mo_lai["lenh"], mo_lai["cwd"], env_rieng),
            "ten": ten, "can_than": can_than, "loai": loai,
            "thu_muc": thu_muc, "script": script, "pid": g, "so_tien_trinh": len(tv),
            "cong": cac_cong, "cong_ct": cong_ct, "ram_mb": round(sum(x["ram"] for x in tv) / 2**20),
            "vram_mb": round(sum(gpu_pid.get(x, {}).get("vram", 0) for x in thanh_vien) / 2**20),
            "gpu_tai": round(sum(gpu_pid.get(x, {}).get("tai", 0) for x in thanh_vien), 1),
            "cpu_pt": cpu_nhom(tv, luc_quet),
            "bat_dau": min(x["bat_dau"] for x in tv),
            "lenh": mo_lai["lenh"], "cwd": mo_lai["cwd"], "env": env_rieng,
        })
    return ket_qua


_env_goc = {}


def moi_truong_goc(ds=None):
    """Bien moi truong cua explorer.exe = moi truong 'sach' khi bam mo 1 tep. Dung lam moc so sanh
    (khong dung os.environ cua trang nay vi no doi theo cach bat trang)."""
    global _env_goc
    if not _env_goc:
        ds = ds or danh_sach_tien_trinh()
        for pid, p in ds.items():
            if p["ten"].lower() == "explorer.exe":
                e = chi_tiet(pid)["env"]
                if e:
                    _env_goc = e
                    break
    return _env_goc or dict(os.environ)


def khoa_mo_lai(lenh, cwd, env):
    """Khoa nhan dien 1 ung dung: lenh + thu muc + bien moi truong rieng (vd. PORT khac nhau)."""
    # chi lay bien co chu PORT (vd. PORT=8000 / 8001). Bien khac ung dung tu doi khi chay -> khoa nhay lung tung
    cong = {k.upper(): v for k, v in (env or {}).items() if "PORT" in k.upper()}
    return (re.sub(r"\s+", " ", (lenh or "").strip().lower()) + "|" + (cwd or "").lower() + "|" +
            json.dumps(cong, sort_keys=True))


# ---------------------------------------------------------------- Luu da thay
khoa_luu = threading.Lock()


def doc_da_thay():
    try:
        with open(TEP_DA_THAY, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def ghi_da_thay(d):
    tam = TEP_DA_THAY + ".tmp"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, TEP_DA_THAY)


def ten_dat_rieng(thu_muc):
    """Ten nguoi dung dat tren trang cho thu muc nay: (ten, can_than) hoac None."""
    tm = (thu_muc or "").lower().rstrip(chr(92))
    for x in CAU_HINH.get("ten_ung_dung", []):
        if x.get("thu_muc") and x["thu_muc"].lower().rstrip(chr(92)) == tm:
            return x["ten"], bool(x.get("can_than"))
    return None


# ---------------------------------------------------------------- Canh bao qua tai (chi doc, khong lam gi tien trinh)
NGUONG_MAC_DINH = {
    "ram_may": 85,            # % RAM ca may
    "cpu_may": 90,            # % CPU ca may ...
    "cpu_may_giay": 60,       # ... lien tuc bao nhieu giay
    "cpu_ung_dung": 90,       # % MOT NHAN ma 1 ung dung dung (script treo vong lap = ~100% mot nhan) ...
    "cpu_ung_dung_phut": 5,   # ... lien tuc bao nhieu phut
    "ram_ung_dung_gb": 0,     # RAM 1 ung dung vuot bao nhieu GB (0 = tat)
}
GIOI_HAN_NGUONG = {"ram_may": (10, 100), "cpu_may": (10, 100), "cpu_may_giay": (1, 3600),
                   "cpu_ung_dung": (5, 100), "cpu_ung_dung_phut": (0.05, 240), "ram_ung_dung_gb": (0, 1024)}


def nguong():
    n = dict(NGUONG_MAC_DINH)
    for k, v in (CAU_HINH.get("canh_bao") or {}).items():
        if k in n and isinstance(v, (int, float)):
            n[k] = v
    return n


_qua_tai = {}   # khoa -> [luc bat dau vuot nguong CPU, luc thay gan nhat]


def danh_gia_ung_dung(a, luc=None):
    """Gan a["cpu_nhan"] (% mot nhan) va a["canh_bao"] (danh sach) cho 1 ung dung dang chay."""
    luc = luc or time.time()
    n = nguong()
    a["canh_bao"] = []
    a["cpu_nhan"] = None if a.get("cpu_pt") is None else round(a["cpu_pt"] * SO_LUONG, 1)
    a["vuot_cpu_giay"] = 0
    if a["cpu_nhan"] is not None and a["cpu_nhan"] >= n["cpu_ung_dung"]:
        cu = _qua_tai.get(a["khoa"])
        bat_dau = cu[0] if cu and luc - cu[1] < 30 else luc   # mat dau hon 30 giay thi tinh lai tu dau
        _qua_tai[a["khoa"]] = [bat_dau, luc]
        a["vuot_cpu_giay"] = round(luc - bat_dau)
        if luc - bat_dau >= n["cpu_ung_dung_phut"] * 60:
            a["canh_bao"].append({"loai": "cpu", "muc": a["cpu_nhan"], "nguong": n["cpu_ung_dung"],
                                  "giay": round(luc - bat_dau)})
    elif a.get("cpu_pt") is not None:
        _qua_tai.pop(a["khoa"], None)
    if n["ram_ung_dung_gb"] and a.get("ram_mb", 0) >= n["ram_ung_dung_gb"] * 1024:
        a["canh_bao"].append({"loai": "ram", "muc": round(a["ram_mb"] / 1024, 2), "nguong": n["ram_ung_dung_gb"]})
    return a


def dat_nguong(gia_tri):
    moi = {}
    for k, (thap, cao) in GIOI_HAN_NGUONG.items():
        if k not in (gia_tri or {}):
            continue
        try:
            v = float(gia_tri[k])
        except (TypeError, ValueError):
            return False, tb("Giá trị không hợp lệ: " + k, "Invalid value: " + k)
        if not thap <= v <= cao:
            return False, tb("%s phải từ %g đến %g." % (k, thap, cao), "%s must be between %g and %g." % (k, thap, cao))
        moi[k] = int(v) if v == int(v) else v

    def ham(d):
        d["canh_bao"] = dict(d.get("canh_bao") or {}, **moi)
    sua_cau_hinh(ham)
    return True, tb("Đã lưu ngưỡng cảnh báo.", "Alert thresholds saved.")


def khop_khoa(dang_chay, da_thay):
    """Khoa lech chut (vd. trinh chay venv bao thu muc lam viec khac) -> nhan lai theo dong lenh,
    chi khi co DUY NHAT mot ban ghi cung lenh va ban ghi do chua ung voi ung dung nao dang chay."""
    dang_khoa = {a["khoa"] for a in dang_chay}
    theo_lenh = {}
    for k in da_thay:
        theo_lenh.setdefault(k.split("|")[0], []).append(k)
    for a in dang_chay:
        if a["khoa"] not in da_thay:
            cung = [k for k in theo_lenh.get(a["khoa"].split("|")[0], []) if k not in dang_khoa]
            if len(cung) == 1:
                dang_khoa.add(cung[0])
                a["khoa"] = cung[0]
    return dang_chay


def quet_khop():
    with khoa_luu:
        da_thay = doc_da_thay()
    return khop_khoa(quet(), da_thay)


def trang_thai():
    dang_chay = quet()
    with khoa_luu:
        da_thay = doc_da_thay()
        khop_khoa(dang_chay, da_thay)
        luc = time.time()
        for a in dang_chay:
            danh_gia_ung_dung(a, luc)
        for a in dang_chay:
            # muc CAO NHAT tung thay (giu qua cac lan bat/tat): ung dung dang nghi van biet no chay bang gi
            cu = da_thay.get(a["khoa"]) or {}
            if cu.get("ten_tay") and not ten_dat_rieng(a["thu_muc"]):   # ten dat khi "Them ung dung" -> giu
                a["ten"], a["ten_tay"] = cu["ten"], True
            dinh = dict(cu.get("dinh") or {})
            for k, v in (("cpu", a["cpu_pt"]), ("ram", a["ram_mb"]), ("vram", a["vram_mb"]), ("gpu", a["gpu_tai"])):
                if v is not None and v > dinh.get(k, 0):
                    dinh[k] = v
            a["dinh"] = dinh
            da_thay[a["khoa"]] = {k: a[k] for k in ("ten", "can_than", "loai", "thu_muc", "script",
                                                   "cong", "lenh", "cwd", "env", "dinh")}
            if a.get("ten_tay"):
                da_thay[a["khoa"]]["ten_tay"] = True
            da_thay[a["khoa"]]["lan_cuoi"] = time.time()
        ghi_da_thay(da_thay)
    chay_khoa = {a["khoa"] for a in dang_chay}
    da_tat = [dict(v, khoa=k) for k, v in da_thay.items() if k not in chay_khoa]
    tu_bat = set(CAU_HINH.get("tu_bat_lai", []))
    so_an = 0
    ra_chay, ra_tat = [], []
    for ds, ra in ((dang_chay, ra_chay), (da_tat, ra_tat)):
        for a in ds:
            a.pop("env", None)
            rieng = ten_dat_rieng(a.get("thu_muc"))
            if rieng:   # doi ten tren trang ap dung ca cho ung dung dang tat
                a["ten"], a["can_than"] = rieng
            a["tu_bat_lai"] = a["khoa"] in tu_bat
            a["so_lan_bat_lai"] = len(_lan_bat_lai.get(a["khoa"], []))
            a["co_log"] = os.path.exists(tep_log(a["khoa"]))
            if (a.get("thu_muc") or "").lower().rstrip("\\") in THU_MUC_AN:
                so_an += 1
            else:
                ra.append(a)
    return {"dang_chay": ra_chay, "da_tat": ra_tat, "so_an": so_an, "luc": time.time(),
            "phien_ban": __version__}


def tb(vi, en):
    """Thong bao 2 thu tieng: trang tu chon theo ngon ngu dang dung."""
    return {"tb": vi, "tb_en": en}


def dong(pid, khoa=None):
    if khoa:
        _dung_tay.add(khoa)   # nguoi dung tu dong -> khong tu bat lai
    r = subprocess.run(["taskkill", "/PID", str(int(pid)), "/T", "/F"], capture_output=True,
                       text=True, creationflags=NO_WINDOW)
    if r.returncode == 0:
        return True, tb("Đã đóng.", "Stopped.")
    return False, tb("Không đóng được: " + (r.stdout + r.stderr).strip(), "Could not stop: " + (r.stdout + r.stderr).strip())


# ---------------------------------------------------------------- Mo lai + log
THU_MUC_LOG = os.path.join(THU_MUC_DU_LIEU, "log")


def tep_log(khoa):
    import hashlib
    return os.path.join(THU_MUC_LOG, hashlib.sha1(khoa.encode("utf-8")).hexdigest()[:16] + ".log")


def doc_log(khoa, so_dong=80):
    try:
        with open(tep_log(khoa), "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 64 * 1024))
            raw = f.read()
    except FileNotFoundError:
        return None
    try:
        chu = raw.decode("utf-8")
    except UnicodeDecodeError:   # chuong trinh Windows cu in theo bang ma he thong
        chu = raw.decode("mbcs", "replace")
    return "\n".join(chu.splitlines()[-so_dong:])


def mo(khoa):
    """Chay lai dung lenh, thu muc, bien moi truong cu. Khong mo cua so den: dau ra ghi vao log/ de xem tren trang."""
    _dung_tay.discard(khoa)
    with khoa_luu:
        rec = doc_da_thay().get(khoa)
    if not rec:
        return False, tb("Không còn thông tin để mở lại.", "Nothing saved to restart this app.")
    cwd = rec.get("cwd") or rec.get("thu_muc") or None
    if cwd and not os.path.isdir(cwd):
        return False, tb("Thư mục không còn: " + cwd, "Folder no longer exists: " + cwd)
    env = dict(moi_truong_goc())
    env.update(rec.get("env") or {})
    env.setdefault("PYTHONUNBUFFERED", "1")   # Python in ra log ngay, khong giu trong bo dem
    env.setdefault("PYTHONIOENCODING", "utf-8")
    os.makedirs(THU_MUC_LOG, exist_ok=True)
    try:
        log = open(tep_log(khoa), "ab")
        log.write(("\n===== %s  %s =====\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), rec["lenh"])).encode("utf-8"))
        log.flush()
        p = subprocess.Popen(rec["lenh"], cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=log,
                             stderr=subprocess.STDOUT, creationflags=NO_WINDOW | 0x00000200)
        log.close()
    except Exception as e:
        return False, tb("Không mở được: %s" % e, "Could not start: %s" % e)
    # Sap ngay luc mo (thieu thu vien, sai cong...) thi bao luon kem may dong log cuoi
    for _ in range(30):
        time.sleep(0.1)
        if p.poll() is not None:
            cuoi = (doc_log(khoa, 6) or "").strip()
            return False, tb("Ứng dụng thoát ngay (mã %s). Bấm ⋯ → Xem log.\n%s" % (p.returncode, cuoi[-400:]),
                             "The app exited right away (code %s). Click ⋯ → View log.\n%s" % (p.returncode, cuoi[-400:]))
    return True, tb("Đã mở.", "Started.")


def khoi_dong_lai(pid, khoa):
    ok, thong_bao = dong(pid, khoa)
    if not ok:
        return ok, thong_bao
    for _ in range(50):   # cho tien trinh cu tat han (giai phong cong) roi moi mo
        if pid not in danh_sach_tien_trinh():
            break
        time.sleep(0.1)
    time.sleep(0.5)
    return mo(khoa)


def them_ung_dung(ten, lenh, cwd):
    """Nguoi dung tu them 1 ung dung (chua chay) bang lenh + thu muc: hien o muc Da tat, bam Mo la chay."""
    lenh, cwd, ten = (lenh or "").strip(), (cwd or "").strip().rstrip("\\"), (ten or "").strip()
    if not lenh:
        return False, tb("Chưa nhập lệnh chạy.", "Command is empty.")
    if not cwd:
        m = re.search(r'"?([A-Za-z]:\\[^"]+?\.(?:pyw?|m?js|bat|cmd|ps1|exe))"?', lenh, re.I)
        cwd = os.path.dirname(m.group(1)) if m else ""
    if not cwd or not os.path.isdir(cwd):
        return False, tb("Thư mục chạy không có thật: " + cwd, "Working folder does not exist: " + cwd)
    khoa = khoa_mo_lai(lenh, cwd, {})
    m = re.search(r'([^\\/" ]+\.(?:pyw?|m?js|bat|cmd|ps1|exe))\b', lenh, re.I)
    with khoa_luu:
        d = doc_da_thay()
        d[khoa] = {"ten": ten or os.path.basename(cwd), "can_than": False, "loai": "cua_ban", "thu_muc": cwd,
                   "script": m.group(1) if m else "", "cong": [], "lenh": lenh, "cwd": cwd, "env": {},
                   "dinh": {}, "lan_cuoi": 0, "ten_tay": bool(ten)}
        ghi_da_thay(d)
    return True, tb("Đã thêm. Bấm Mở để chạy.", "Added. Click Start to run it.")


# ---------------------------------------------------------------- Tu bat lai khi sap (watchdog)
_dung_tay = set()        # khoa nguoi dung vua bam Dong -> khong tu bat lai
_lan_bat_lai = {}        # khoa -> [luc da tu bat lai]
TOI_DA_BAT_LAI = 5       # qua 5 lan trong 10 phut = sap lien tuc -> ngung, khong bat mai


def _canh_gac():
    da_chay = set()
    while True:
        time.sleep(10)
        tu_bat = set(CAU_HINH.get("tu_bat_lai", []))
        if not tu_bat or DEMO:
            da_chay.clear()
            continue
        try:
            dang = {a["khoa"] for a in quet_khop()}
        except Exception:
            continue
        for khoa in tu_bat:
            if khoa in dang:
                da_chay.add(khoa)
                continue
            if khoa not in da_chay or khoa in _dung_tay:
                continue   # chi bat lai ung dung vua chay ma TU tat (sap), khong bat cai nguoi dung tu dong
            gan_day = [t for t in _lan_bat_lai.get(khoa, []) if time.time() - t < 600]
            if len(gan_day) >= TOI_DA_BAT_LAI:
                continue
            gan_day.append(time.time())
            _lan_bat_lai[khoa] = gan_day
            da_chay.discard(khoa)
            mo(khoa)


def quen(khoa):
    with khoa_luu:
        d = doc_da_thay()
        d.pop(khoa, None)
        ghi_da_thay(d)
    return True, tb("Đã bỏ khỏi danh sách.", "Removed from the list.")


# ---------------------------------------------------------------- Cai dat tren trang (ghi cau_hinh.json)
def sua_cau_hinh(ham):
    with khoa_luu:
        d = _doc_cau_hinh()
        ham(d)
        _ghi_cau_hinh(d)
    nap_cau_hinh()


def dat_ten(thu_muc, ten, can_than):
    thu_muc = (thu_muc or "").rstrip("\\")
    if not thu_muc:
        return False, tb("Thiếu thư mục.", "Missing folder.")

    def ham(d):
        ds = [x for x in d.get("ten_ung_dung", []) if (x.get("thu_muc") or "").lower().rstrip("\\") != thu_muc.lower()]
        if (ten or "").strip():
            ds.insert(0, {"thu_muc": thu_muc, "ten": ten.strip()[:60], "can_than": bool(can_than)})
        d["ten_ung_dung"] = ds
    sua_cau_hinh(ham)
    return True, tb("Đã lưu.", "Saved.")


def dat_an(thu_muc, an):
    thu_muc = (thu_muc or "").rstrip("\\")

    def ham(d):
        ds = [t for t in d.get("an", []) if t.lower().rstrip("\\") != thu_muc.lower()]
        if an:
            ds.append(thu_muc)
        d["an"] = ds
    sua_cau_hinh(ham)
    return True, tb("Đã ẩn. Hiện lại trong ⚙ Cài đặt." if an else "Đã hiện lại.",
                    "Hidden. Unhide it in ⚙ Settings." if an else "Visible again.")


def dat_tu_bat_lai(khoa, bat):
    def ham(d):
        ds = [k for k in d.get("tu_bat_lai", []) if k != khoa]
        if bat:
            ds.append(khoa)
        d["tu_bat_lai"] = ds
    sua_cau_hinh(ham)
    _lan_bat_lai.pop(khoa, None)
    return True, tb("Sẽ tự bật lại khi ứng dụng bị sập." if bat else "Đã tắt tự bật lại.",
                    "Will restart automatically if it crashes." if bat else "Auto-restart off.")


def dat_thu_muc_goc(ds):
    ds = [x.strip() for x in ds if x.strip()]
    sai = [x for x in ds if not os.path.isdir(x)]
    if sai:
        return False, tb("Không có thư mục: " + ", ".join(sai), "Folder not found: " + ", ".join(sai))

    def ham(d):
        d["thu_muc_goc"] = ds
    sua_cau_hinh(ham)
    return True, tb("Đã lưu. Danh sách quét lại theo thư mục mới.", "Saved. Rescanning with the new folders.")


def mo_thu_muc(thu_muc):
    """Mo thu muc trong File Explorer - chi thu muc dang co trong danh sach."""
    hop_le = {(a.get("thu_muc") or "").lower() for a in list(doc_da_thay().values())}
    if (thu_muc or "").lower() not in hop_le or not os.path.isdir(thu_muc):
        return False, tb("Thư mục không có trong danh sách.", "Folder is not in the list.")
    os.startfile(thu_muc)
    return True, tb("Đã mở thư mục.", "Folder opened.")


# ---------------------------------------------------------------- Do suc may (CPU / RAM / GPU)
class _MEMSTAT(ctypes.Structure):
    _fields_ = [("dwLength", wt.DWORD), ("dwMemoryLoad", wt.DWORD), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


class _NvUtil(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]


class _NvMem(ctypes.Structure):
    _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]


_nv = None
_nv_dev = ctypes.c_void_p()
try:
    if "--khong-nvml" not in sys.argv:   # --khong-nvml: thu duong du phong cua card AMD/Intel
        _nv = ctypes.WinDLL("nvml.dll")
        if _nv.nvmlInit_v2() != 0 or _nv.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(_nv_dev)) != 0:
            _nv = None
except Exception:
    _nv = None


def _vram_tong_registry():
    """Dung luong bo nho card lon nhat (byte) doc tu registry driver man hinh - dung cho moi hang card."""
    import winreg
    lon = 0
    goc = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, goc)
    except OSError:
        return 0
    for i in range(32):
        try:
            con = winreg.EnumKey(k, i)
        except OSError:
            break
        try:
            with winreg.OpenKey(k, con) as kc:
                for ten in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
                    try:
                        v, _ = winreg.QueryValueEx(kc, ten)
                    except OSError:
                        continue
                    if isinstance(v, bytes):
                        v = int.from_bytes(v[:8], "little")
                    if isinstance(v, int) and v > lon:
                        lon = v
        except OSError:
            continue
    return lon


_VRAM_TONG = _vram_tong_registry()
gpu_may = {}

suc_may = {}
gpu_theo_pid = {}   # pid -> {"vram": byte bo nho card rieng, "tai": % GPU dang tinh (lay engine cao nhat)}
SO_LUONG = os.cpu_count() or 1
_cpu_truoc = {}     # pid -> (giay CPU da dung, luc do)


def cpu_nhom(tv, luc):
    """% CPU CA MAY ma nhom tien trinh dung tu lan quet truoc (None neu chua co lan truoc)."""
    tong, co = 0.0, False
    for x in tv:
        cu = _cpu_truoc.get(x["pid"])
        _cpu_truoc[x["pid"]] = (x["cpu_s"], luc)
        if cu and luc > cu[1] and x["cpu_s"] >= cu[0]:
            tong += (x["cpu_s"] - cu[0]) / (luc - cu[1])
            co = True
    return round(100 * tong / SO_LUONG, 1) if co else None


# PDH (bo dem hieu nang Windows): bo nho card + tai GPU theo TUNG tien trinh - nvidia-smi khong cho so nay tren Windows
pdh = ctypes.WinDLL("pdh")


class _PdhVal(ctypes.Structure):
    _fields_ = [("CStatus", wt.DWORD), ("doubleValue", ctypes.c_double)]


class _PdhItem(ctypes.Structure):
    _fields_ = [("szName", ctypes.c_wchar_p), ("FmtValue", _PdhVal)]


def _pdh_mo():
    hq = ctypes.c_void_p()
    if pdh.PdhOpenQueryW(None, 0, ctypes.byref(hq)) != 0:
        return None
    dem = {}
    for ten, duong in (("vram", r"\GPU Process Memory(*)\Dedicated Usage"),
                       ("tai", r"\GPU Engine(*)\Utilization Percentage"),
                       ("card", r"\GPU Adapter Memory(*)\Dedicated Usage")):
        hc = ctypes.c_void_p()
        if pdh.PdhAddEnglishCounterW(hq, duong, 0, ctypes.byref(hc)) == 0:
            dem[ten] = hc
    pdh.PdhCollectQueryData(hq)
    return hq, dem


def _pdh_mang(hc):
    co, so = wt.DWORD(0), wt.DWORD(0)
    pdh.PdhGetFormattedCounterArrayW(hc, 0x200 | 0x8000, ctypes.byref(co), ctypes.byref(so), None)
    if not co.value:
        return []
    buf = ctypes.create_string_buffer(co.value)
    if pdh.PdhGetFormattedCounterArrayW(hc, 0x200 | 0x8000, ctypes.byref(co), ctypes.byref(so), buf) != 0:
        return []
    mang = ctypes.cast(buf, ctypes.POINTER(_PdhItem))
    return [(mang[i].szName, mang[i].FmtValue.doubleValue) for i in range(so.value) if mang[i].FmtValue.CStatus in (0, 1)]


def _do_gpu_tung_tien_trinh(pdh_q):
    hq, dem = pdh_q
    if pdh.PdhCollectQueryData(hq) != 0:
        return
    kq = {}
    if "vram" in dem:
        for ten, v in _pdh_mang(dem["vram"]):
            m = re.match(r"pid_(\d+)_", ten or "")
            if m:
                d = kq.setdefault(int(m.group(1)), {"vram": 0, "tai": 0, "_eng": {}})
                d["vram"] += v
    if "tai" in dem:
        for ten, v in _pdh_mang(dem["tai"]):
            m = re.match(r"pid_(\d+)_.*engtype_(.+)$", ten or "")
            if m:
                d = kq.setdefault(int(m.group(1)), {"vram": 0, "tai": 0, "_eng": {}})
                d["_eng"][m.group(2)] = d["_eng"].get(m.group(2), 0) + v
    tong_eng = {}
    for d in kq.values():
        for k, v in d["_eng"].items():
            tong_eng[k] = tong_eng.get(k, 0) + v
        d["tai"] = min(100.0, max(d.pop("_eng").values() or [0]))
    gpu_theo_pid.clear()
    gpu_theo_pid.update(kq)
    # So cua ca may (du phong khi khong co NVML): tai = engine ban nhat; bo nho = adapter dung nhieu nhat
    gpu_may["gpu_tai"] = round(min(100.0, max(tong_eng.values() or [0])))
    if "card" in dem:
        dung = [v for _, v in _pdh_mang(dem["card"])]
        if dung and _VRAM_TONG:
            gpu_may["vram_dung"], gpu_may["vram_tong"] = max(dung) / 2**30, _VRAM_TONG / 2**30


def _ft(f):
    return (f.dwHighDateTime << 32) | f.dwLowDateTime


def _do_suc_may():
    """Luong nen: moi giay do CPU (GetSystemTimes), RAM (GlobalMemoryStatusEx), GPU (NVML trong driver NVIDIA)."""
    truoc = None
    pdh_q = None
    cpu_cao_tu = None
    while True:
        idle, ker, usr = wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
        k32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(ker), ctypes.byref(usr))
        nay = (_ft(idle), _ft(ker) + _ft(usr))
        cpu = None
        if truoc:
            tong = nay[1] - truoc[1]
            cpu = max(0.0, min(100.0, 100.0 * (1 - (nay[0] - truoc[0]) / tong))) if tong > 0 else 0.0
        truoc = nay
        m = _MEMSTAT()
        m.dwLength = ctypes.sizeof(m)
        k32.GlobalMemoryStatusEx(ctypes.byref(m))
        kq = {"cpu": cpu, "ram_dung": (m.ullTotalPhys - m.ullAvailPhys) / 2**30, "ram_tong": m.ullTotalPhys / 2**30}
        if _nv:
            u, me = _NvUtil(), _NvMem()
            if _nv.nvmlDeviceGetUtilizationRates(_nv_dev, ctypes.byref(u)) == 0:
                kq["gpu_tai"] = u.gpu
            if _nv.nvmlDeviceGetMemoryInfo(_nv_dev, ctypes.byref(me)) == 0:
                kq["vram_dung"], kq["vram_tong"] = me.used / 2**30, me.total / 2**30
        kq["luc"] = time.time()
        try:
            if pdh_q is None:
                pdh_q = _pdh_mo()
            elif pdh_q:
                _do_gpu_tung_tien_trinh(pdh_q)
        except Exception:
            pdh_q = False
        # Card khong phai NVIDIA (AMD, Intel): lay so cua ca may tu bo dem Windows
        if "vram_tong" not in kq and gpu_may.get("vram_tong"):
            kq.update(gpu_may)
        # Canh bao ca may: RAM vuot nguong ngay; CPU vuot nguong lien tuc N giay
        n = nguong()
        canh = []
        ram_pt = 100 * kq["ram_dung"] / kq["ram_tong"] if kq["ram_tong"] else 0
        if ram_pt >= n["ram_may"]:
            canh.append({"loai": "ram_may", "muc": round(ram_pt, 1), "nguong": n["ram_may"]})
        if cpu is not None and cpu >= n["cpu_may"]:
            cpu_cao_tu = cpu_cao_tu or kq["luc"]
            if kq["luc"] - cpu_cao_tu >= n["cpu_may_giay"]:
                canh.append({"loai": "cpu_may", "muc": round(cpu, 1), "nguong": n["cpu_may"],
                             "giay": round(kq["luc"] - cpu_cao_tu)})
        elif cpu is not None:
            cpu_cao_tu = None
        kq["canh_bao"] = canh
        suc_may.clear()
        suc_may.update(kq)
        time.sleep(1)


# ---------------------------------------------------------------- Du lieu gia (--demo)
def du_lieu_demo():
    import math
    t = time.time()
    song = lambda chu_ky, lech=0: (math.sin(t / chu_ky + lech) + 1) / 2
    gio = t - 3 * 3600

    def ud(ten, thu_muc, script, cong, cpu, ram, vram=0, gpu=0, so=2, can_than=False, loai="cua_ban", mang=(), udp=()):
        pid = abs(hash(thu_muc + str(cong))) % 60000
        ct = ([{"giao_thuc": "TCP", "dia_chi": "0.0.0.0" if c in mang else "127.0.0.1", "cong": c,
                "pham_vi": "mang" if c in mang else "may", "pid": pid} for c in cong] +
              [{"giao_thuc": "UDP", "dia_chi": "0.0.0.0", "cong": c, "pham_vi": "mang", "pid": pid} for c in udp])
        return {"khoa": ten + thu_muc + str(cong), "ten": ten, "can_than": can_than, "loai": loai, "thu_muc": thu_muc,
                "script": script, "pid": pid, "so_tien_trinh": so, "cong": sorted(set(cong) | set(udp)), "cong_ct": ct,
                "ram_mb": ram, "vram_mb": vram, "gpu_tai": gpu, "cpu_pt": cpu, "cpu_nhan": round(cpu * 16, 1),
                "bat_dau": gio, "lenh": "python " + script, "cwd": thu_muc, "canh_bao": [], "vuot_cpu_giay": 0,
                "dinh": {"cpu": cpu * 1.6, "ram": ram * 1.1, "vram": vram, "gpu": gpu * 2}}
    treo = ud("Web scraper", r"D:\bots\scraper", "scrape.py", [], 6.2, 410, 0, 0, 1)
    treo["canh_bao"] = [{"loai": "cpu", "muc": 99.2, "nguong": 90, "giay": 7 * 60 + 12}]
    treo["vuot_cpu_giay"], treo["cpu_nhan"] = 7 * 60 + 12, 99.2
    chay = [
        ud("TTS server", r"D:\ai\tts-server", "-m apps.server", [8000], round(2 + 6 * song(3), 1), 2480, 3150, round(30 * song(2), 1)),
        ud("TTS server", r"D:\ai\tts-server", "-m apps.server", [8001], round(1 + 3 * song(4), 1), 2390, 3080, round(12 * song(3), 1)),
        ud("Chat bot", r"D:\bots\chat-bot", "bot.py", [], round(1.2 + song(5), 1), 1350, 270, 0.2, 6, True),
        treo,
        ud("Video downloader", r"D:\tools\video-dl", "app.py", [5000], 0.0, 39, 0, 0, 1),
        ud("Web dashboard", r"E:\projects\dashboard", "server.js", [3000], 0.4, 180, 0, 0, 3, mang=(3000,), udp=(5353,)),
        ud("Mic lock", r"D:\tools\mic-lock", "mic_lock.py", [], 0.0, 23, 0, 0, 2),
    ]
    tat = [dict(ud("Image upscaler", r"E:\ai\upscaler", "upscale.py", [7860], 0, 3900, 5200, 85), lan_cuoi=t - 5400),
           dict(ud("Backup job", r"D:\tools\backup", "backup.bat", [], 0, 60), lan_cuoi=t - 86400)]
    for a in tat:
        a.pop("pid")
    ram_dung = 55.5 + song(6)
    may = {"cpu": 18 + 14 * song(3), "ram_dung": ram_dung, "ram_tong": 64.0, "gpu_tai": round(40 * song(2)),
           "vram_dung": 6.4 + song(5), "vram_tong": 12.0, "luc": t,
           "canh_bao": [{"loai": "ram_may", "muc": round(100 * ram_dung / 64, 1), "nguong": 85}]}
    return {"dang_chay": chay, "da_tat": tat, "luc": t}, may


# ---------------------------------------------------------------- Web
def _host_hop_le(host):
    """Chong 'DNS rebinding': chi nhan yeu cau goi dung dia chi cua may nay."""
    return (host or "").lower() in (f"127.0.0.1:{CONG}", f"localhost:{CONG}")


class XuLy(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _gui(self, ma, noi_dung, kieu="application/json; charset=utf-8"):
        b = noi_dung.encode("utf-8") if isinstance(noi_dung, str) else noi_dung
        self.send_response(ma)
        self.send_header("Content-Type", kieu)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        global _lan_cuoi
        if not _host_hop_le(self.headers.get("Host")):
            return self._gui(403, "{}")
        _lan_cuoi = time.time()
        duong = self.path.split("?")[0]
        if duong in ("/", "/index.html"):
            with open(os.path.join(THU_MUC, "trang.html"), encoding="utf-8") as f:
                return self._gui(200, f.read(), "text/html; charset=utf-8")
        if duong == "/api/may":
            return self._gui(200, json.dumps(du_lieu_demo()[1] if DEMO else suc_may))
        if duong == "/api/ds":
            return self._gui(200, json.dumps(du_lieu_demo()[0] if DEMO else trang_thai(), ensure_ascii=False))
        if duong == "/api/cau_hinh":
            return self._gui(200, json.dumps({
                "thu_muc_goc": CAU_HINH.get("thu_muc_goc") or [],
                "mac_dinh": ["D:\\ E:\\ … (mọi ổ trừ C:)", _NHA + "\\…  (trừ AppData)"],
                "ten_ung_dung": [x for x in CAU_HINH.get("ten_ung_dung", []) if x.get("thu_muc")],
                "an": CAU_HINH.get("an", []), "cong": CONG, "tu_tat_sau_giay": TU_TAT_SAU,
                "nguong": nguong(), "gioi_han_nguong": GIOI_HAN_NGUONG, "so_nhan": SO_LUONG,
                "phien_ban": __version__}, ensure_ascii=False))
        if duong == "/api/log":
            from urllib.parse import parse_qs, urlsplit
            khoa = (parse_qs(urlsplit(self.path).query).get("khoa") or [""])[0]
            if khoa not in doc_da_thay():
                return self._gui(404, "{}")
            return self._gui(200, json.dumps({"log": doc_log(khoa)}, ensure_ascii=False))
        self._gui(404, "{}")

    def do_POST(self):
        # Chi nhan yeu cau tu chinh trang nay: header rieng X-Trang (trang web la khong gui duoc vi CORS)
        # + Host dung dia chi may nay (chong DNS rebinding).
        if self.headers.get("X-Trang") != "quan-ly" or not _host_hop_le(self.headers.get("Host")):
            return self._gui(403, json.dumps(dict(ok=False, **tb("Không hợp lệ", "Forbidden")), ensure_ascii=False))
        if DEMO:
            return self._gui(200, json.dumps(dict(ok=False, **tb("Chế độ demo: không làm thật.", "Demo mode: nothing is changed.")),
                                             ensure_ascii=False))
        n = int(self.headers.get("Content-Length") or 0)
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            d = {}
        p = self.path
        try:
            if p in ("/api/dong", "/api/khoi_dong_lai"):
                pid, khoa = int(d.get("pid", 0)), d.get("khoa", "")
                hien = {a["pid"]: a["khoa"] for a in quet_khop()}
                if pid not in hien:
                    ok, thong_bao = False, tb("Tiến trình này không còn trong danh sách.", "This process is no longer in the list.")
                elif p == "/api/dong":
                    ok, thong_bao = dong(pid, hien[pid])
                else:
                    ok, thong_bao = khoi_dong_lai(pid, hien[pid])
            elif p == "/api/mo":
                ok, thong_bao = mo(d.get("khoa", ""))
            elif p == "/api/quen":
                ok, thong_bao = quen(d.get("khoa", ""))
            elif p == "/api/them":
                ok, thong_bao = them_ung_dung(d.get("ten"), d.get("lenh"), d.get("cwd"))
            elif p == "/api/dat_ten":
                ok, thong_bao = dat_ten(d.get("thu_muc"), d.get("ten"), d.get("can_than"))
            elif p == "/api/an":
                ok, thong_bao = dat_an(d.get("thu_muc"), bool(d.get("an")))
            elif p == "/api/tu_bat_lai":
                ok, thong_bao = dat_tu_bat_lai(d.get("khoa", ""), bool(d.get("bat")))
            elif p == "/api/nguong":
                ok, thong_bao = dat_nguong(d.get("nguong"))
            elif p == "/api/thu_muc_goc":
                ok, thong_bao = dat_thu_muc_goc(d.get("ds") or [])
            elif p == "/api/mo_thu_muc":
                ok, thong_bao = mo_thu_muc(d.get("thu_muc", ""))
            else:
                return self._gui(404, "{}")
        except Exception as e:
            ok, thong_bao = False, tb("Lỗi: %s" % e, "Error: %s" % e)
        self._gui(200, json.dumps(dict(ok=ok, **thong_bao), ensure_ascii=False))


def main():
    if "--quet" in sys.argv:
        print(json.dumps(trang_thai(), indent=1))
        return
    try:
        # Windows: SO_REUSEADDR cho 2 trang cung chiem 1 cong -> tat di de lan bam thu 2 chi mo trinh duyet
        ThreadingHTTPServer.allow_reuse_address = False
        sv = ThreadingHTTPServer(("127.0.0.1", CONG), XuLy)
    except OSError:
        # da chay san -> chi mo trinh duyet
        webbrowser.open(f"http://127.0.0.1:{CONG}/")
        return
    if "--khong-mo" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(f"http://127.0.0.1:{CONG}/")).start()
    print(f"Trang quan ly: http://127.0.0.1:{CONG}/  (dong cua so nay de tat trang)")
    # Tu tat khi khong ai mo trang 10 phut (dong tab la thoi ton tai nguyen). Bam .bat la bat lai.
    def _canh():
        while TU_TAT_SAU > 0:
            time.sleep(30)
            # dang canh gac ung dung (tu bat lai khi sap) thi khong tu tat
            if time.time() - _lan_cuoi > TU_TAT_SAU and not CAU_HINH.get("tu_bat_lai"):
                sv.shutdown()
                return
    threading.Thread(target=_canh, daemon=True).start()
    threading.Thread(target=_do_suc_may, daemon=True).start()
    threading.Thread(target=_canh_gac, daemon=True).start()
    sv.serve_forever()


if __name__ == "__main__":
    main()
