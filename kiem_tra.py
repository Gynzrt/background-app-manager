# -*- coding: utf-8 -*-
"""Tu kiem tra may_chu.py tren may that (Windows), khong dung toi ung dung that cua ban.

    python kiem_tra.py

Tao thu muc tam chua 2 ung dung gia (1 chay binh thuong, 1 sap ngay), bat trang o cong rieng voi du lieu
trong thu muc tam (bien QLCN_DU_LIEU), roi thu: bao mat, them, mo, log, khoi dong lai, dong, tu bat lai,
an, doi ten, che do demo, cong mang, canh bao qua tai. In "TAT CA DAT" neu moi buoc dung.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

GOC = os.path.dirname(os.path.abspath(__file__))
CONG = 3197
loi = []


def goi(duong, du_lieu=None, host=None, header=True):
    rq = urllib.request.Request("http://127.0.0.1:%d%s" % (CONG, duong),
                                data=None if du_lieu is None else json.dumps(du_lieu).encode())
    if du_lieu is not None:
        rq.add_header("Content-Type", "application/json")
        if header:
            rq.add_header("X-Trang", "quan-ly")
    if host:
        rq.add_header("Host", host)
    try:
        with urllib.request.urlopen(rq, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}") if "json" in r.headers.get("Content-Type", "") else {}
    except urllib.error.HTTPError as e:
        return e.code, {}
    except (urllib.error.URLError, OSError):
        return 0, {}


def kiem(dk, ten):
    print(("  ok  " if dk else "  LOI ") + ten)
    if not dk:
        loi.append(ten)


def cho(ham, giay=20):
    het = time.time() + giay
    while time.time() < het:
        kq = ham()
        if kq:
            return kq
        time.sleep(0.5)
    return None


def bat_trang(thu_muc_du_lieu, *them):
    if cho(lambda: goi("/api/may")[0] == 200, 1):
        raise SystemExit("Cong %d dang co chuong trinh khac - tat no truoc" % CONG)
    env = dict(os.environ, QLCN_DU_LIEU=thu_muc_du_lieu)
    p = subprocess.Popen([sys.executable, os.path.join(GOC, "may_chu.py"), "--khong-mo", "--cong", str(CONG)] + list(them),
                         env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not cho(lambda: goi("/api/may")[0] == 200, 15):
        p.kill()
        raise SystemExit("Trang khong len o cong %d" % CONG)
    return p


def tim(ds, ten):
    return next((a for a in ds if a["ten"] == ten), None)


def main():
    tam = tempfile.mkdtemp(prefix="qlcn_thu_")
    ud = os.path.join(tam, "ung_dung")
    os.makedirs(os.path.join(ud, "song"))
    os.makedirs(os.path.join(ud, "sap"))
    with open(os.path.join(ud, "song", "song.py"), "w") as f:
        f.write("import time\nprint('ung dung gia dang chay', flush=True)\nwhile True:\n    time.sleep(1)\n")
    with open(os.path.join(ud, "sap", "sap.py"), "w") as f:
        f.write("print('loi gia: thieu thu vien abc')\nraise SystemExit(3)\n")
    du_lieu = os.path.join(tam, "du_lieu")
    os.makedirs(du_lieu)
    with open(os.path.join(du_lieu, "cau_hinh.json"), "w", encoding="utf-8") as f:
        json.dump({"thu_muc_goc": [ud], "tu_tat_sau_giay": 0}, f)
    os.makedirs(os.path.join(ud, "cong"))
    with open(os.path.join(ud, "cong", "cong.py"), "w") as f:
        f.write("import socket, time\n"
                "t = socket.socket(); t.bind(('127.0.0.1', 0)); t.listen()\n"
                "u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)\n"
                "for c in range(31337, 31437):\n"          # cong UDP thuong (cong tam >= 49152 bi trang bo qua)
                "    try:\n        u.bind(('127.0.0.1', c)); break\n    except OSError:\n        pass\n"
                "print('TCP', t.getsockname()[1], 'UDP', u.getsockname()[1], flush=True)\n"
                "while True:\n    time.sleep(1)\n")
    os.makedirs(os.path.join(ud, "treo"))
    with open(os.path.join(ud, "treo", "treo.py"), "w") as f:
        f.write("import time\nhet = time.time() + 60\nwhile time.time() < het:\n    pass\n")
    py = '"%s"' % sys.executable
    song = os.path.join(ud, "song")
    p = None
    try:
        print("0. Doc netstat (khong can trang)")
        os.environ["QLCN_DU_LIEU"] = du_lieu
        sys.path.insert(0, GOC)
        import may_chu
        mau = """
  Proto  Local Address          Foreign Address        State           PID
  TCP    0.0.0.0:3000           0.0.0.0:0              LISTENING       11
  TCP    127.0.0.1:8000         0.0.0.0:0              ABHOREN         12
  TCP    127.0.0.1:8000         127.0.0.1:50123        ESTABLISHED     12
  TCP    [::]:3000              [::]:0                 LISTENING       11
  TCP    [::1]:9000             [::]:0                 LISTENING       13
  UDP    0.0.0.0:5353           *:*                                    11
  UDP    0.0.0.0:61000          *:*                                    11
  UDP    127.0.0.1:1900         *:*                                    14
"""
        kq = may_chu.phan_tich_netstat(mau)
        kiem([(m["giao_thuc"], m["cong"], m["pham_vi"]) for m in kq[11]] ==
             [("TCP", 3000, "mang"), ("TCP", 3000, "mang"), ("UDP", 5353, "mang")], "cong mo ra mang (0.0.0.0, [::]) + UDP, bo cong tam")
        kiem([(m["cong"], m["pham_vi"]) for m in kq[12]] == [(8000, "may")], "khong doc chu LISTENING, bo ket noi dang mo")
        kiem(kq[13][0]["pham_vi"] == "may" and kq[14][0]["giao_thuc"] == "UDP", "::1 va UDP 127.0.0.1 = chi may nay")

        print("1. Che do demo")
        p = bat_trang(du_lieu, "--demo")
        ma, ds = goi("/api/ds")
        kiem(ma == 200 and len(ds.get("dang_chay", [])) >= 3, "demo tra danh sach gia")
        ma, k = goi("/api/mo", {"khoa": "x"})
        kiem(k.get("ok") is False, "demo khong lam that")
        p.kill(); p.wait()

        print("2. Bao mat")
        p = bat_trang(du_lieu)
        kiem(goi("/")[0] == 200, "trang chinh 200")
        kiem(goi("/api/ds", host="la.example:%d" % CONG)[0] == 403, "Host la bi chan (DNS rebinding)")
        kiem(goi("/api/them", {"lenh": "x"}, header=False)[0] == 403, "POST thieu header bi chan")

        print("3. Them + Mo + Log")
        ma, k = goi("/api/them", {"ten": "Song", "lenh": py + ' -u "%s"' % os.path.join(song, "song.py"), "cwd": song})
        kiem(k.get("ok"), "them ung dung bang tay")
        a = tim(goi("/api/ds")[1]["da_tat"], "Song")
        kiem(a is not None, "ung dung them hien o muc Da tat")
        ma, k = goi("/api/mo", {"khoa": a["khoa"]})
        kiem(k.get("ok"), "mo ung dung")
        chay = cho(lambda: tim(goi("/api/ds")[1]["dang_chay"], "Song"))
        kiem(chay is not None, "ung dung hien o muc Dang chay")
        log = cho(lambda: "dang chay" in (goi("/api/log?khoa=" + urllib.parse.quote(chay["khoa"]))[1].get("log") or ""))
        kiem(bool(log), "log ghi dau ra cua ung dung")

        print("4. Khoi dong lai + Dong")
        pid_cu = chay["pid"]
        ma, k = goi("/api/khoi_dong_lai", {"pid": pid_cu})
        kiem(k.get("ok"), "khoi dong lai")
        moi = cho(lambda: (lambda x: x if x and x["pid"] != pid_cu else None)(tim(goi("/api/ds")[1]["dang_chay"], "Song")))
        kiem(moi is not None, "pid moi sau khi khoi dong lai")
        ma, k = goi("/api/dong", {"pid": moi["pid"]})
        kiem(k.get("ok"), "dong")
        kiem(cho(lambda: tim(goi("/api/ds")[1]["dang_chay"], "Song") is None) is not None, "het chay sau khi dong")

        print("5. Ung dung sap ngay khi mo")
        ma, k = goi("/api/them", {"ten": "Sap", "lenh": py + ' "%s"' % os.path.join(ud, "sap", "sap.py")})
        sap = tim(goi("/api/ds")[1]["da_tat"], "Sap")
        ma, k = goi("/api/mo", {"khoa": sap["khoa"]})
        kiem(k.get("ok") is False and "thieu thu vien" in k.get("tb", ""), "bao loi kem dong log cuoi")

        print("6. Tu bat lai khi sap (cho toi 30 giay)")
        goi("/api/mo", {"khoa": a["khoa"]})
        chay = cho(lambda: tim(goi("/api/ds")[1]["dang_chay"], "Song"))
        goi("/api/tu_bat_lai", {"khoa": chay["khoa"], "bat": True})
        time.sleep(12)   # canh gac can thay no dang chay mot lan
        subprocess.run(["taskkill", "/PID", str(chay["pid"]), "/T", "/F"], capture_output=True)   # gia lam sap
        lai = cho(lambda: (lambda x: x if x and x["pid"] != chay["pid"] else None)(tim(goi("/api/ds")[1]["dang_chay"], "Song")), 30)
        kiem(lai is not None and lai.get("so_lan_bat_lai") == 1, "tu bat lai sau khi bi giet")
        goi("/api/dong", {"pid": lai["pid"]} if lai else {"pid": 0})
        time.sleep(15)
        kiem(tim(goi("/api/ds")[1]["dang_chay"], "Song") is None, "bam Dong thi khong tu bat lai")
        goi("/api/tu_bat_lai", {"khoa": chay["khoa"], "bat": False})

        print("7. Doi ten + An")
        goi("/api/dat_ten", {"thu_muc": song, "ten": "Ten moi", "can_than": True})
        kiem(tim(goi("/api/ds")[1]["da_tat"], "Ten moi") is not None, "doi ten theo thu muc")
        goi("/api/an", {"thu_muc": song, "an": True})
        ds = goi("/api/ds")[1]
        kiem(tim(ds["da_tat"], "Ten moi") is None and ds["so_an"] >= 1, "an khoi danh sach")
        goi("/api/an", {"thu_muc": song, "an": False})
        kiem(tim(goi("/api/ds")[1]["da_tat"], "Ten moi") is not None, "hien lai")
        ma, k = goi("/api/thu_muc_goc", {"ds": [os.path.join(tam, "khong_co")]})
        kiem(k.get("ok") is False, "tu choi thu muc khong co that")

        print("8. Cong mang cua tung ung dung")
        goi("/api/them", {"ten": "Cong", "lenh": py + ' -u "%s"' % os.path.join(ud, "cong", "cong.py"), "cwd": os.path.join(ud, "cong")})
        goi("/api/mo", {"khoa": tim(goi("/api/ds")[1]["da_tat"], "Cong")["khoa"]})
        c = cho(lambda: (lambda x: x if x and len(x.get("cong_ct", [])) >= 2 else None)(tim(goi("/api/ds")[1]["dang_chay"], "Cong")))
        kiem(c is not None and {m["giao_thuc"] for m in c["cong_ct"]} == {"TCP", "UDP"}
             and all(m["dia_chi"] == "127.0.0.1" and m["pham_vi"] == "may" for m in c["cong_ct"]), "thay ca cong TCP va UDP + dia chi")
        if c:
            goi("/api/dong", {"pid": c["pid"]})

        print("9. Canh bao qua tai (chi bao, khong dong ung dung)")
        ma, k = goi("/api/nguong", {"nguong": {"cpu_ung_dung": 500}})
        kiem(k.get("ok") is False, "tu choi nguong ngoai gioi han")
        ma, k = goi("/api/nguong", {"nguong": {"cpu_ung_dung": 50, "cpu_ung_dung_phut": 0.1, "ram_may": 10}})
        kiem(k.get("ok") and goi("/api/cau_hinh")[1]["nguong"]["cpu_ung_dung_phut"] == 0.1, "luu nguong")
        kiem(cho(lambda: any(x["loai"] == "ram_may" for x in goi("/api/may")[1].get("canh_bao", [])), 5), "RAM ca may vuot nguong -> canh bao")
        goi("/api/them", {"ten": "Treo", "lenh": py + ' "%s"' % os.path.join(ud, "treo", "treo.py"), "cwd": os.path.join(ud, "treo")})
        goi("/api/mo", {"khoa": tim(goi("/api/ds")[1]["da_tat"], "Treo")["khoa"]})
        tr = cho(lambda: (lambda x: x if x and x.get("canh_bao") else None)(tim(goi("/api/ds")[1]["dang_chay"], "Treo")), 30)
        kiem(tr is not None and tr["canh_bao"][0]["loai"] == "cpu" and tr["cpu_nhan"] >= 50, "script treo CPU -> canh bao do")
        kiem(tr is not None and tim(goi("/api/ds")[1]["dang_chay"], "Treo") is not None, "canh bao khong dong ung dung")
        if tr:
            goi("/api/dong", {"pid": tr["pid"]})
    finally:
        if p:
            p.kill()
        subprocess.run(["taskkill", "/F", "/FI", "WINDOWTITLE eq qlcn_thu*"], capture_output=True)
        # giet ung dung gia con sot
        for ten in ("song.py", "cong.py", "treo.py"):
            subprocess.run(["powershell", "-NoProfile", "-c",
                            "Get-CimInstance Win32_Process | ? CommandLine -like '*%s*%s*' | %% { Stop-Process -Id $_.ProcessId -Force }"
                            % (os.path.basename(tam), ten)], capture_output=True)
        time.sleep(1)
        shutil.rmtree(tam, ignore_errors=True)
    print()
    print("TAT CA DAT" if not loi else "CO %d LOI: %s" % (len(loi), "; ".join(loi)))
    sys.exit(1 if loi else 0)


if __name__ == "__main__":
    import urllib.parse  # noqa: E402
    main()
