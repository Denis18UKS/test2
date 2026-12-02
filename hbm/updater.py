import hashlib, json, os, re, shutil, tempfile, threading, urllib.request, zipfile
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
REPO="Denis18UKS/test2"
JAR="HBM-NTM-Space-Optimized.jar"
APP=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"HBMSpaceUpdater"
APP.mkdir(parents=True,exist_ok=True)
def get(url):
    if not url.startswith("https://"): raise ValueError("HTTPS required")
    return urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"HBM-Space-Updater/0.1"}),timeout=45)
def latest():
    with get("https://api.github.com/repos/"+REPO+"/releases?per_page=100") as r:
        releases=json.load(r)
    for rel in releases:
        if rel["draft"] or rel["prerelease"] or not rel["tag_name"].startswith("hbm-opt-"): continue
        assets={a["name"]:a["browser_download_url"] for a in rel["assets"]}
        if not {"manifest.json",JAR,"CHANGELOG.txt","PROJECT_STATE.txt"}.issubset(assets): continue
        with get(assets["manifest.json"]) as r: m=json.load(r)
        if m["schema"]!=1 or not re.fullmatch(r"[a-fA-F0-9]{64}",m["files"].get(JAR,"")): raise ValueError("Некорректный manifest")
        return m, assets
    raise RuntimeError("Проверенных релизов пока нет.")
def download(name,target,m,assets):
    expected=m["files"].get(name,"").lower()
    if name not in assets or not re.fullmatch(r"[0-9a-f]{64}",expected): raise ValueError("Нет проверяемого файла: "+name)
    target=Path(target); target.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=target.parent,prefix=".hbm-")
    try:
        h=hashlib.sha256()
        with os.fdopen(fd,"wb") as out, get(assets[name]) as r:
            while True:
                block=r.read(1024*1024)
                if not block: break
                out.write(block); h.update(block)
        if h.hexdigest()!=expected: raise ValueError("SHA-256 не совпадает")
        if name.endswith(".jar") and not zipfile.is_zipfile(tmp): raise ValueError("Поврежденный JAR")
        os.replace(tmp,target)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def ui():
    root=tk.Tk(); root.title("HBM Space Updater | 0.1.0-alpha"); root.geometry("760x580"); root.minsize(630,450)
    style=ttk.Style(); style.theme_use("clam"); style.configure("Accent.TButton",font=("Segoe UI",11,"bold"))
    tabs=ttk.Notebook(root); tabs.pack(fill="both",expand=True,padx=12,pady=12)
    main=ttk.Frame(tabs,padding=15); hist=ttk.Frame(tabs,padding=12); proj=ttk.Frame(tabs,padding=12)
    tabs.add(main,text="Главная"); tabs.add(hist,text="История"); tabs.add(proj,text="Проект")
    ttk.Label(main,text="HBM NTM SPACE",font=("Segoe UI",22,"bold")).pack(anchor="w")
    ttk.Label(main,text="Optimized Edition • Minecraft Forge 1.7.10").pack(anchor="w")
    status=tk.StringVar(value="Нет проверенной версии. Нажмите «Проверить».")
    ttk.Label(main,textvariable=status,wraplength=650).pack(anchor="w",pady=14)
    folder=tk.StringVar(value=str(Path(os.environ.get("APPDATA",str(Path.home())))/".minecraft"/"mods"))
    ttk.Label(main,text="Папка mods (закройте Minecraft перед заменой)").pack(anchor="w")
    row=ttk.Frame(main); row.pack(fill="x",pady=8); ttk.Entry(row,textvariable=folder).pack(side="left",fill="x",expand=True)
    ttk.Button(row,text="Обзор",command=lambda: folder.set(filedialog.askdirectory() or folder.get())).pack(side="left")
    history=tk.Text(hist,wrap="word"); history.pack(fill="both",expand=True)
    bundled=Path(__file__).with_name("CHANGELOG.txt")
    if bundled.exists(): history.insert("1.0",bundled.read_text(encoding="utf-8"))
    history.configure(state="disabled")
    busy=False
    def run(fn):
        nonlocal busy
        if busy:return
        busy=True; status.set("Выполняется…"); progress.start(12)
        def done(msg,err):
            nonlocal busy
            busy=False; progress.stop(); status.set(msg)
            if err: messagebox.showerror("HBM Space",msg)
        def work():
            try: msg=fn(); root.after(0,lambda:done(msg,False))
            except Exception as e:
                msg=str(e); root.after(0,lambda:done(msg,True))
        threading.Thread(target=work,daemon=True).start()
    def check():
        m,a=latest()
        download("CHANGELOG.txt",APP/"CHANGELOG.txt",m,a)
        txt=(APP/"CHANGELOG.txt").read_text(encoding="utf-8")
        def update():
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
        def job():
            m,a=latest(); stage=APP/"download"/JAR; download(JAR,stage,m,a)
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
            def job():
                m,a=latest(); download(name,path,m,a); return "Сохранено: "+name
            run(job)
    ttk.Button(main,text="Проверить обновления",command=lambda:run(check)).pack(fill="x",pady=5)
    ttk.Button(main,text="Скачать и установить",style="Accent.TButton",command=install).pack(fill="x",pady=5)
    ttk.Button(main,text="Откатить обновление",command=rollback).pack(fill="x",pady=5)
    progress=ttk.Progressbar(main,mode="indeterminate"); progress.pack(fill="x",pady=10)
    ttk.Label(proj,text="Документация и исходники проверенного релиза").pack(anchor="w",pady=10)
    for name in ("PROJECT_STATE.txt","CHANGELOG.txt","HBM-Optimized-Source.zip","Updater-Source.zip"):
        ttk.Button(proj,text="Скачать "+name,command=lambda n=name:save(n)).pack(fill="x",pady=4)
    root.mainloop()
if __name__=="__main__":ui()
