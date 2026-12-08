import hashlib, json, os, re, shutil, tempfile, threading, urllib.request, zipfile
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
REPO="Denis18UKS/test2"
VERSION="0.2.0-alpha"
BG="#10151c"; PANEL="#1b2430"; FG="#e8eef5"; MUTED="#aab8ca"; GOLD="#f3c84c"
JAR="HBM-NTM-Space-Optimized.jar"
APP=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"HBMSpaceUpdater"
APP.mkdir(parents=True,exist_ok=True)
def get(url):
    if not url.startswith("https://"): raise ValueError("HTTPS required")
    return urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"HBM-Space-Updater/0.1"}),timeout=45)
def releases_list():
    found=[]
    for page in range(1,11):
        with get("https://api.github.com/repos/"+REPO+"/releases?per_page=100&page="+str(page)) as r:
            releases=json.load(r)
        for rel in releases:
            if rel["draft"] or not rel["tag_name"].startswith("hbm-opt-"): continue
            assets={a["name"]:a["browser_download_url"] for a in rel["assets"]}
            if not {"manifest.json",JAR,"CHANGELOG.txt","PROJECT_STATE.txt","HBM-Optimized-Source.zip"}.issubset(assets): continue
            found.append((rel,assets))
        if len(releases)<100: break
    return sorted(found,key=lambda x:x[0].get("published_at") or "",reverse=True)
def latest(tag=None, allow_preview=True):
    for rel,assets in releases_list():
        if tag and rel["tag_name"]!=tag: continue
        if rel["prerelease"] and not allow_preview: continue
        with get(assets["manifest.json"]) as r: m=json.load(r)
        if m["schema"]!=1 or not re.fullmatch(r"[a-fA-F0-9]{64}",m["files"].get(JAR,"")): raise ValueError("Некорректный manifest")
        m["preview"]=bool(rel["prerelease"])
        m["tag"]=rel["tag_name"]
        return m, assets
    raise RuntimeError("Нет опубликованной оптимизированной сборки выбранного канала. Проверьте раздел «Версии».")
def download(name,target,m,assets,report=None):
    expected=m["files"].get(name,"").lower()
    if name not in assets or not re.fullmatch(r"[0-9a-f]{64}",expected): raise ValueError("Нет проверяемого файла: "+name)
    target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=target.parent,prefix=".hbm-")
    try:
        h=hashlib.sha256()
        with os.fdopen(fd,"wb") as out, get(assets[name]) as r:
            total=int(r.headers.get("Content-Length") or 0); received=0
            while True:
                block=r.read(1024*1024)
                if not block: break
                out.write(block); h.update(block); received+=len(block)
                if report: report(received,total)
        if h.hexdigest()!=expected: raise ValueError("SHA-256 не совпадает")
        if name.endswith(".jar") and not zipfile.is_zipfile(tmp): raise ValueError("Поврежденный JAR")
        os.replace(tmp,target)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def ui():
    root=tk.Tk(); root.title("HBM Space Updater | "+VERSION); root.geometry("960x700"); root.minsize(760,590); root.configure(bg=BG)
    style=ttk.Style(); style.theme_use("clam")
    style.configure(".",background=BG,foreground=FG,font=("Segoe UI",10),borderwidth=0)
    style.configure("TFrame",background=BG)
    style.configure("Panel.TFrame",background=PANEL)
    style.configure("TLabel",background=BG,foreground=FG)
    style.configure("Panel.TLabel",background=PANEL,foreground=FG)
    style.configure("Muted.TLabel",foreground=MUTED)
    style.configure("Title.TLabel",font=("Segoe UI",27,"bold"),foreground=GOLD)
    style.configure("TButton",background=PANEL,foreground=FG,padding=(14,11),borderwidth=0)
    style.map("TButton",background=[("active","#34455b"),("disabled","#222a35")])
    style.configure("Accent.TButton",font=("Segoe UI",12,"bold"),background=GOLD,foreground=BG,padding=(15,15))
    style.map("Accent.TButton",background=[("active","#ffdf78"),("disabled","#626052")],foreground=[("disabled",MUTED)])
    style.configure("TNotebook",background=BG,borderwidth=0)
    style.configure("TNotebook.Tab",background=PANEL,foreground=MUTED,padding=(19,12))
    style.map("TNotebook.Tab",background=[("selected","#34455b")],foreground=[("selected",GOLD)])
    style.configure("TEntry",fieldbackground=PANEL,foreground=FG,insertcolor=FG,padding=10)
    style.configure("TCombobox",fieldbackground=PANEL,foreground=FG,arrowcolor=GOLD,padding=8)
    style.map("TCombobox",fieldbackground=[("readonly",PANEL)],foreground=[("readonly",FG)])
    style.configure("TCheckbutton",background=BG,foreground=FG)
    style.map("TCheckbutton",background=[("active",BG)])
    style.configure("Horizontal.TProgressbar",background=GOLD,troughcolor=PANEL,borderwidth=0)
    banner=ttk.Frame(root,padding=(24,18)); banner.pack(fill="x")
    ttk.Label(banner,text="HBM / SPACE",style="Title.TLabel").pack(side="left")
    ttk.Label(banner,text="OPTIMIZED EDITION  •  "+VERSION,style="Muted.TLabel").pack(side="right")
    tabs=ttk.Notebook(root); tabs.pack(fill="both",expand=True,padx=12,pady=12)
    main=ttk.Frame(tabs,padding=24); hist=ttk.Frame(tabs,padding=20); proj=ttk.Frame(tabs,padding=20); vers=ttk.Frame(tabs,padding=20)
    tabs.add(main,text="Главная"); tabs.add(hist,text="История"); tabs.add(vers,text="Версии"); tabs.add(proj,text="Проект")
    ttk.Label(main,text="Центр обновлений",font=("Segoe UI",21,"bold")).pack(anchor="w")
    ttk.Label(main,text="Optimized Edition • Minecraft Forge 1.7.10").pack(anchor="w")
    status=tk.StringVar(value="Проверка доступных сборок…")
    preview=tk.BooleanVar(value=True); selected=tk.StringVar(value="Последняя доступная"); choices={}
    version_text=tk.StringVar(value="—")
    panel=ttk.Frame(main,style="Panel.TFrame",padding=18); panel.pack(fill="x",pady=(18,0))
    ttk.Label(panel,text="ДОСТУПНАЯ СБОРКА",style="Panel.TLabel").pack(anchor="w")
    ttk.Label(panel,textvariable=version_text,style="Panel.TLabel",font=("Segoe UI",20,"bold")).pack(anchor="w",pady=6)
    ttk.Checkbutton(main,text="Разрешить предварительные Alpha/Beta (не проверены в игре)",variable=preview).pack(anchor="w",pady=(10,0))
    ttk.Label(main,textvariable=status,wraplength=650).pack(anchor="w",pady=14)
    settings=APP/"settings.json"
    default_folder=str(Path(os.environ.get("APPDATA",str(Path.home())))/".minecraft"/"mods")
    try: default_folder=json.loads(settings.read_text(encoding="utf-8")).get("folder",default_folder)
    except (OSError,ValueError): pass
    folder=tk.StringVar(value=default_folder)
    def save_settings(*_):
        try: settings.write_text(json.dumps({"folder":folder.get()}),encoding="utf-8")
        except OSError: pass
    folder.trace_add("write",save_settings)
    ttk.Label(main,text="Папка mods (закройте Minecraft перед заменой)").pack(anchor="w")
    row=ttk.Frame(main); row.pack(fill="x",pady=8); ttk.Entry(row,textvariable=folder).pack(side="left",fill="x",expand=True)
    ttk.Button(row,text="Обзор",command=lambda: folder.set(filedialog.askdirectory() or folder.get())).pack(side="left")
    history=tk.Text(hist,wrap="word",background=PANEL,foreground=FG,insertbackground=FG,relief="flat",padx=16,pady=16,font=("Segoe UI",11)); history.pack(fill="both",expand=True)
    bundled=Path(__file__).with_name("CHANGELOG.txt")
    if bundled.exists(): history.insert("1.0",bundled.read_text(encoding="utf-8"))
    history.configure(state="disabled")
    ttk.Label(vers,text="Доступные версии",font=("Segoe UI",19,"bold")).pack(anchor="w",pady=(0,12))
    combo=ttk.Combobox(vers,textvariable=selected,state="readonly",values=["Последняя доступная"]); combo.pack(fill="x",pady=8)
    ttk.Label(vers,text="Выбранная версия применяется при проверке и установке.",style="Muted.TLabel").pack(anchor="w")
    busy=False
    def run(fn):
        nonlocal busy
        if busy:return
        busy=True; status.set("Выполняется…"); progress.configure(mode="indeterminate"); progress.start(12)
        def done(msg,err):
            nonlocal busy
            busy=False; progress.stop(); progress.configure(mode="determinate",value=0); status.set(msg)
            if err: messagebox.showerror("HBM Space",msg)
        def work():
            try: msg=fn(); root.after(0,lambda:done(msg,False))
            except Exception as e:
                msg=str(e); root.after(0,lambda:done(msg,True))
        threading.Thread(target=work,daemon=True).start()
    def check(tag=None,allow=True):
        listing=releases_list()
        def fill():
            choices.clear(); choices.update({rel["tag_name"]+(" • Alpha/Beta" if rel["prerelease"] else " • Stable"):rel["tag_name"] for rel,_ in listing})
            combo.configure(values=["Последняя доступная",*choices])
        root.after(0,fill)
        m,a=latest(tag,allow)
        download("CHANGELOG.txt",APP/"CHANGELOG.txt",m,a)
        txt=(APP/"CHANGELOG.txt").read_text(encoding="utf-8")
        def update():
            version_text.set(m["version"]+"  /  "+m["upstream"]+("  •  Alpha/Beta" if m["preview"] else "  •  Stable"))
            history.configure(state="normal"); history.delete("1.0","end"); history.insert("1.0",txt); history.configure(state="disabled")
        root.after(0,update)
        return "Доступно: "+m["version"]+" / оригинал "+m["upstream"]
    def install():
        target=Path(folder.get())
        if not target.is_dir(): messagebox.showerror("HBM","Выберите существующую папку mods"); return
        candidates=[p for p in target.glob("*.jar") if re.match(r"(?i)^HBM[-_ ]NTM",p.name)]
        if len(candidates)>1: messagebox.showerror("HBM","Несколько HBM JAR. Оставьте только одну исходную версию."); return
        if not messagebox.askyesno("Установка","Minecraft закрыт? Заменить "+(candidates[0].name if candidates else "текущую версию")+"?"): return
        old=candidates[0] if candidates else None
        tag=choices.get(selected.get()); allow=preview.get()
        if allow and not messagebox.askyesno("Предварительные сборки","Разрешена установка Alpha/Beta. Игровая стабильность не подтверждена. Продолжить?"): return
        def report(n,total):
            def draw():
                if total:
                    progress.stop(); progress.configure(mode="determinate",maximum=total,value=n)
                status.set(f"Скачивание: {n/1048576:.1f} МБ"+(f" / {total/1048576:.1f} МБ" if total else ""))
            root.after(0,draw)
        def job():
            m,a=latest(tag,allow); stage=APP/"download"/JAR; download(JAR,stage,m,a,report)
            dest=target/JAR
            if dest.exists() and old!=dest: raise RuntimeError("Файл назначения уже существует")
            backup=APP/"backups"/hashlib.sha256(str(target.resolve()).encode()).hexdigest()
            backup.mkdir(parents=True,exist_ok=True)
            record=backup/"rollback.json"
            if old:
                saved=backup/(old.name+"."+os.urandom(6).hex()+".bak")
                shutil.copy2(old,saved)
            else: saved=None
            fd,tmp=tempfile.mkstemp(dir=target,prefix=".hbm-"); os.close(fd)
            try:
                shutil.copy2(stage,tmp)
                if old and old!=dest: old.unlink()
                try: os.replace(tmp,dest)
                except Exception:
                    if old and saved: shutil.copy2(saved,old)
                    raise
                record.write_text(json.dumps({"old":old.name if old else None,"backup":str(saved) if saved else None,"installed_sha":m["files"][JAR]}),encoding="utf-8")
            finally:
                if os.path.exists(tmp):os.unlink(tmp)
            return "Установлена "+m["version"]
        run(job)
    def rollback():
        target=Path(folder.get()); backup=APP/"backups"/hashlib.sha256(str(target.resolve()).encode()).hexdigest()
        record=backup/"rollback.json"; dest=target/JAR
        if not record.exists(): messagebox.showerror("HBM","Нет резервной копии"); return
        if not messagebox.askyesno("Откат","Minecraft закрыт? Восстановить предыдущую версию?"):return
        def job():
            data=json.loads(record.read_text(encoding="utf-8"))
            if not dest.exists() or hashlib.sha256(dest.read_bytes()).hexdigest().lower()!=data["installed_sha"].lower():raise RuntimeError("Установленный JAR изменился; откат отменен")
            old=target/data["old"] if data["old"] else None
            if old and old!=dest and old.exists():raise RuntimeError("Старое имя занято")
            if old:
                shutil.copy2(data["backup"],old)
                if old!=dest:dest.unlink()
            else:dest.unlink()
            record.unlink(); return "Предыдущая версия восстановлена."
        run(job)
    def save(name):
        path=filedialog.asksaveasfilename(initialfile=name)
        if path:
            tag=choices.get(selected.get()); allow=preview.get()
            def job():
                m,a=latest(tag,allow); download(name,path,m,a); return "Сохранено: "+name
            run(job)
    def refresh():
        tag=choices.get(selected.get()); allow=preview.get()
        run(lambda:check(tag,allow))
    ttk.Button(vers,text="Обновить список",command=refresh).pack(fill="x",pady=8)
    ttk.Button(main,text="Проверить обновления",command=refresh).pack(fill="x",pady=5)
    ttk.Button(main,text="Скачать и установить",style="Accent.TButton",command=install).pack(fill="x",pady=5)
    ttk.Button(main,text="Откатить обновление",command=rollback).pack(fill="x",pady=5)
    progress=ttk.Progressbar(main,mode="determinate"); progress.pack(fill="x",pady=10)
    ttk.Label(proj,text="Документация и исходники проверенного релиза").pack(anchor="w",pady=10)
    for name in ("PROJECT_STATE.txt","CHANGELOG.txt","HBM-Optimized-Source.zip","Updater-Source.zip"):
        ttk.Button(proj,text="Скачать "+name,command=lambda n=name:save(n)).pack(fill="x",pady=4)
    root.after(300,refresh)
    root.mainloop()
if __name__=="__main__":ui()
