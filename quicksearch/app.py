# -*- coding: utf-8 -*-
import os, sys, re, time, threading, queue, sqlite3, subprocess, ctypes, tkinter as tk
from tkinter import ttk, messagebox
from ctypes import wintypes
from pathlib import Path
import winreg

NAME="QuickSearch"
BASE=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/NAME
BASE.mkdir(parents=True,exist_ok=True)
DB=BASE/"index.sqlite3"
SETTINGS="""Приложения по умолчанию|defaultapps|браузер ассоциации файлов default apps
Приложения и возможности|appsfeatures|удаление программ установленные приложения
Дополнительные компоненты|optionalfeatures|функции windows
Автозагрузка приложений|startupapps|startup
Приложения для веб-сайтов|appsforwebsites|сайты
Воспроизведение видео|videoplayback|видео
Параметры Windows||настройки settings
Система|display|экран дисплей монитор разрешение масштаб яркость
Ночной свет|nightlight|цвет температура
Звук|sound|динамики громкость микрофон
Громкость приложений|apps-volume|микшер volume mixer
Уведомления и действия|notifications|уведомления
Фокусировка внимания|quiethours|не беспокоить
Питание и спящий режим|powersleep|сон электропитание
Память устройства|storagesense|хранилище диск очистка
Контроль памяти|storagepolicies|очистка диска
Режим планшета|tabletmode|планшет
Многозадачность|multitasking|окна привязка
Проецирование на этот компьютер|project|беспроводной дисплей
Удалённый рабочий стол|remotedesktop|rdp
О системе|about|характеристики компьютера процессор озу версия windows
Bluetooth и другие устройства|bluetooth|блютуз устройства
Принтеры и сканеры|printers|печать принтер
Мышь|mousetouchpad|курсор мышка
Сенсорная панель|devices-touchpad|тачпад
Ввод и клавиатура|typing|клавиатура
Перо и Windows Ink|pen|стилус
Автозапуск носителей|autoplay|флешка autoplay
USB|usb|юсб
Сеть и Интернет|network-status|интернет сеть статус
Wi-Fi|network-wifi|вайфай wifi беспроводная сеть
Ethernet|network-ethernet|проводная сеть
VPN|network-vpn|впн
Мобильный хот-спот|network-mobilehotspot|точка доступа раздача
Прокси-сервер|network-proxy|proxy
Режим в самолёте|network-airplanemode|самолет
Использование данных|datausage|трафик
Персонализация|personalization|оформление
Фон рабочего стола|personalization-background|обои
Цвета|colors|тема темный светлый
Экран блокировки|lockscreen|заставка
Темы|themes|оформление
Шрифты|fonts|fonts
Меню Пуск|personalization-start|start
Панель задач|taskbar|taskbar
Ваши данные|yourinfo|аккаунт профиль
Электронная почта и учётные записи|emailandaccounts|почта аккаунт
Варианты входа|signinoptions|пароль пин pin windows hello
Доступ к работе или учёбе|workplace|организация
Семья и другие пользователи|otherusers|пользователи учетные записи
Синхронизация параметров|sync|синхронизация
Дата и время|dateandtime|часы часовой пояс
Регион|regionformatting|страна формат
Язык|regionlanguage|раскладка язык клавиатуры
Речь|speech|голос
Игровая панель Xbox|gaming-gamebar|game bar
Записи игр|gaming-gamedvr|захват видео
Игровой режим|gaming-gamemode|игры
Специальные возможности|easeofaccess-display|доступность
Экранная лупа|easeofaccess-magnifier|увеличение
Экранный диктор|easeofaccess-narrator|narrator
Высокая контрастность|easeofaccess-highcontrast|контраст
Цветовые фильтры|easeofaccess-colorfilter|цвет
Специальные возможности клавиатуры|easeofaccess-keyboard|залипание клавиш экранная клавиатура
Конфиденциальность|privacy|разрешения privacy
Камера|privacy-webcam|вебкамера разрешения
Микрофон|privacy-microphone|разрешения
Расположение|privacy-location|геолокация
Контакты|privacy-contacts|разрешения
Календарь|privacy-calendar|разрешения
Фоновые приложения|privacy-backgroundapps|фон
Диагностика и отзывы|privacy-feedback|телеметрия
Центр обновления Windows|windowsupdate|обновления update
Проверка обновлений|windowsupdate-action|update
Журнал обновлений|windowsupdate-history|история
Дополнительные параметры обновления|windowsupdate-options|update
Безопасность Windows|windowsdefender|защитник антивирус
Резервное копирование|backup|backup
Устранение неполадок|troubleshoot|диагностика
Восстановление|recovery|сброс windows recovery
Активация|activation|лицензия ключ windows
Поиск устройства|findmydevice|найти устройство
Для разработчиков|developers|developer
Поиск Windows|search|индексация поиск
Поиск в Windows|cortana-windowssearch|индексирование файлы
Буфер обмена|clipboard|clipboard история
Графические параметры|display-advancedgraphics|видеокарта gpu
Общие возможности|crossdevice|общий доступ"""
TOOLS="""Панель управления|control.exe|control panel
Диспетчер задач|taskmgr.exe|task manager процессы
Диспетчер устройств|devmgmt.msc|драйверы device manager
Управление дисками|diskmgmt.msc|разделы дисков
Службы|services.msc|служба services
Редактор реестра|regedit.exe|registry
Командная строка|cmd.exe|cmd терминал
Windows PowerShell|powershell.exe|терминал консоль
Проводник|explorer.exe|файлы explorer
Блокнот|notepad.exe|notepad
Калькулятор|calc.exe|calculator
Ножницы|SnippingTool.exe|скриншот
Просмотр событий|eventvwr.msc|журналы events
Планировщик заданий|taskschd.msc|scheduler
Управление компьютером|compmgmt.msc|администрирование
Конфигурация системы|msconfig.exe|загрузка
Сведения о системе|msinfo32.exe|информация
Системные свойства|sysdm.cpl|переменные среды имя компьютера
Сетевые подключения|ncpa.cpl|сетевые адаптеры
Программы и компоненты|appwiz.cpl|удаление программ
Свойства звука|mmsys.cpl|динамики микрофон
Электропитание|powercfg.cpl|питание
Брандмауэр Windows|firewall.cpl|firewall
Дата и время (панель управления)|timedate.cpl|часы
Очистка диска|cleanmgr.exe|диск
Монитор ресурсов|resmon.exe|ресурсы
Монитор производительности|perfmon.exe|производительность
Средство диагностики DirectX|dxdiag.exe|видеокарта
Параметры индексирования|control.exe /name Microsoft.IndexingOptions|индекс поиск"""
def norm(s): return s.casefold().replace("ё","е")
def entries():
    out=[]
    for line in SETTINGS.splitlines():
        n,u,a=line.split("|")
        out.append((n,"Параметры","ms-settings:"+u,a))
    for line in TOOLS.splitlines():
        n,u,a=line.split("|")
        out.append((n,"Система",u,a))
    return out
def score(e,q):
    name,kind,target,aliases=e
    n=norm(name); a=norm(aliases); t=norm(target)
    words=q.split()
    if not all(w in n or w in a or w in t for w in words): return -1
    return (1000 if n==q else 700 if n.startswith(q) else 450 if q in n else 200 if q in a else 100)+sum(20 for w in words if w in n)
def local_apps():
    out=[]
    roots=[Path(os.environ.get("APPDATA",""))/"Microsoft/Windows/Start Menu/Programs",
           Path(os.environ.get("ProgramData","C:/ProgramData"))/"Microsoft/Windows/Start Menu/Programs"]
    for root in roots:
        for folder,dirs,files in os.walk(root):
            for f in files:
                if Path(f).suffix.lower() in (".lnk",".appref-ms",".url"):
                    p=Path(folder)/f
                    out.append((p.stem,"Приложение",str(p),str(p.parent)))
    try:
        import json
        p=subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",
          "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; Get-StartApps | ConvertTo-Json -Compress"],
          capture_output=True,encoding="utf-8",errors="replace",timeout=20,creationflags=0x08000000)
        data=json.loads(p.stdout)
        for a in data if isinstance(data,list) else [data]:
            if a.get("Name") and a.get("AppID"):
                out.append((a["Name"],"Приложение","shell:AppsFolder\\"+a["AppID"],a["AppID"]))
    except Exception: pass
    return out
def connect():
    c=sqlite3.connect(DB,timeout=10)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("CREATE TABLE IF NOT EXISTS items(path TEXT PRIMARY KEY, name TEXT, folded TEXT, kind TEXT, stamp INTEGER)")
    c.execute("CREATE INDEX IF NOT EXISTS ix_stamp ON items(stamp)")
    return c
def roots():
    return [f"{chr(65+i)}:\\" for i in range(26) if ctypes.windll.kernel32.GetDriveTypeW(f"{chr(65+i)}:\\")==3]
def scan(events,stop):
    c=None
    try:
        c=connect(); stamp=time.time_ns(); batch=[]; count=0
        skip={"$recycle.bin","system volume information","winsxs","windowsapps","node_modules",".git"}
        def flush():
            nonlocal count
            if batch:
                c.executemany("INSERT OR REPLACE INTO items VALUES(?,?,?,?,?)",batch); c.commit()
                count+=len(batch); batch.clear()
                events.put(("status",f"Индексация: {count:,} объектов"))
        for root in roots():
            stack=[root]
            while stack and not stop.is_set():
                folder=stack.pop()
                try:
                    with os.scandir(folder) as it:
                        for e in it:
                            if stop.is_set(): break
                            try:
                                st=e.stat(follow_symlinks=False)
                                if getattr(st,"st_file_attributes",0)&0x400: continue
                                d=e.is_dir(follow_symlinks=False)
                                batch.append((e.path,e.name,norm(e.name),"Папка" if d else "Файл",stamp))
                                if d and norm(e.name) not in skip: stack.append(e.path)
                                if len(batch)>=1500: flush()
                            except OSError: continue
                except OSError: continue
        flush()
        if not stop.is_set():
            c.execute("DELETE FROM items WHERE stamp<>?",(stamp,)); c.commit()
            events.put(("status",f"Индекс готов: {count:,} объектов"))
    except Exception as e: events.put(("status","Ошибка индекса: "+str(e)))
    finally:
        if c: c.close()
        events.put(("scan_done",None))
def file_query(q,seq,events,category):
    try:
        c=connect()
        try:
            terms=q.split(); conditions=["folded LIKE ? ESCAPE '!'"]*len(terms)
            vals=["%"+w.replace("!","!!").replace("%","!%").replace("_","!_")+"%" for w in terms]
            if category=="Файлы": conditions.append("kind='Файл'")
            if category=="Папки": conditions.append("kind='Папка'")
            rows=c.execute("SELECT name,kind,path FROM items WHERE "+" AND ".join(conditions)+" LIMIT 150",vals).fetchall()
        finally: c.close()
        events.put(("files",(seq,[(n,k,p,"") for n,k,p in rows])))
    except Exception: events.put(("files",(seq,[])))
def hotkey(events,stop):
    u=ctypes.windll.user32
    if not u.RegisterHotKey(None,123,0x0001|0x0002|0x4000,0x20):
        events.put(("hotfail",None)); return
    try:
        msg=wintypes.MSG()
        while not stop.is_set():
            while u.PeekMessageW(ctypes.byref(msg),None,0,0,1):
                if msg.message==0x0312: events.put(("show",None))
            stop.wait(.05)
    finally: u.UnregisterHotKey(None,123)
def launch(e):
    _,kind,target,_=e
    if target.startswith("shell:"):
        subprocess.Popen(["explorer.exe",target])
    elif target.startswith("control.exe /name "):
        subprocess.Popen(["control.exe","/name",target.split(" ",2)[2]])
    else: os.startfile(target)
def startup(enabled):
    path=r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,path) as k:
        if enabled:
            winreg.SetValueEx(k,NAME,0,winreg.REG_SZ,'"'+sys.executable+'" --minimized')
        else:
            try: winreg.DeleteValue(k,NAME)
            except FileNotFoundError: pass
def has_startup():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r"Software\Microsoft\Windows\CurrentVersion\Run") as k:
            return winreg.QueryValueEx(k,NAME)[0].startswith('"'+sys.executable+'"')
    except OSError: return False
class UI:
    def __init__(self):
        self.root=tk.Tk(); self.root.title("QuickSearch — поиск Windows"); self.root.geometry("790x540"); self.root.minsize(580,420)
        self.root.configure(bg="#121923"); self.events=queue.Queue(); self.stop=threading.Event()
        self.catalog=entries(); self.apps=[]; self.files=[]; self.seq=0; self.scanning=False; self.pending=None
        self.q=tk.StringVar(); self.category=tk.StringVar(value="Все")
        self.status=tk.StringVar(value="Подготовка индекса…")
        self.tip=tk.StringVar(value="Ctrl + Alt + Space — открыть поиск   •   Enter — открыть результат")
        sty=ttk.Style(); sty.theme_use("clam")
        sty.configure("Treeview",background="#1d2735",fieldbackground="#1d2735",foreground="#e8eef7",rowheight=32,borderwidth=0,font=("Segoe UI",10))
        sty.configure("Treeview.Heading",background="#263548",foreground="#d5e0ee",font=("Segoe UI",10,"bold"))
        sty.map("Treeview",background=[("selected","#2359a6")],foreground=[("selected","white")])
        top=tk.Frame(self.root,bg="#121923"); top.pack(fill="x",padx=20,pady=(20,8))
        tk.Label(top,text="QuickSearch",font=("Segoe UI",22,"bold"),fg="#edf4ff",bg="#121923").pack(anchor="w")
        tk.Label(top,textvariable=self.tip,font=("Segoe UI",9),fg="#a6b6cc",bg="#121923").pack(anchor="w",pady=(0,12))
        self.entry=tk.Entry(top,textvariable=self.q,font=("Segoe UI",17),bg="#263548",fg="white",insertbackground="white",relief="flat")
        self.entry.pack(fill="x",ipady=9); self.entry.focus_set()
        tabs=tk.Frame(top,bg="#121923"); tabs.pack(fill="x",pady=10)
        for name in ("Все","Приложения","Параметры","Файлы","Папки"):
            tk.Radiobutton(tabs,text=name,variable=self.category,value=name,indicatoron=False,command=self.change,
              bg="#263548",fg="white",selectcolor="#2359a6",activebackground="#2359a6",activeforeground="white",relief="flat",padx=10,pady=5).pack(side="left",padx=(0,5))
        body=tk.Frame(self.root,bg="#121923"); body.pack(fill="both",expand=True,padx=20)
        self.tree=ttk.Treeview(body,columns=("name","type","path"),show="headings",selectmode="browse")
        for col,title,w in (("name","Название",280),("type","Тип",105),("path","Расположение / команда",330)):
            self.tree.heading(col,text=title); self.tree.column(col,width=w,minwidth=75,stretch=col!="type")
        bar=ttk.Scrollbar(body,orient="vertical",command=self.tree.yview); self.tree.configure(yscrollcommand=bar.set)
        bar.pack(side="right",fill="y"); self.tree.pack(fill="both",expand=True)
        self.detail=tk.StringVar(value="")
        tk.Label(self.root,textvariable=self.detail,anchor="w",fg="#a6b6cc",bg="#121923",font=("Segoe UI",9)).pack(fill="x",padx=20,pady=(5,0))
        bottom=tk.Frame(self.root,bg="#121923"); bottom.pack(fill="x",padx=20,pady=12)
        tk.Label(bottom,textvariable=self.status,bg="#121923",fg="#a6b6cc",font=("Segoe UI",9)).pack(side="left")
        tk.Button(bottom,text="Обновить индекс",command=self.rescan).pack(side="right",padx=3)
        self.auto=tk.BooleanVar(value=has_startup())
        tk.Checkbutton(bottom,text="Автозапуск",variable=self.auto,command=self.auto_change,bg="#121923",fg="white",selectcolor="#263548",activebackground="#121923",activeforeground="white").pack(side="right")
        self.q.trace_add("write",lambda *a:self.change())
        self.root.bind("<Return>",lambda e:self.open())
        self.root.bind("<Escape>",lambda e:self.root.iconify())
        self.entry.bind("<Down>",lambda e:self.move(1))
        self.entry.bind("<Up>",lambda e:self.move(-1))
        self.tree.bind("<Double-1>",lambda e:self.open())
        self.tree.bind("<<TreeviewSelect>>",self.selection)
        self.tree.bind("<Button-3>",self.menu)
        self.root.protocol("WM_DELETE_WINDOW",self.close)
        self.root.after(70,self.poll)
        threading.Thread(target=hotkey,args=(self.events,self.stop),daemon=True).start()
        self.load_apps(); self.rescan(); self.render()
        if "--minimized" in sys.argv: self.root.after(150,self.root.iconify)
    def load_apps(self):
        def work(): self.events.put(("apps",local_apps()))
        threading.Thread(target=work,daemon=True).start()
    def auto_change(self):
        try: startup(self.auto.get())
        except OSError as e: self.auto.set(False); messagebox.showerror(NAME,str(e))
    def rescan(self):
        if self.scanning: return
        self.scanning=True; self.status.set("Индексация дисков…")
        threading.Thread(target=scan,args=(self.events,self.stop),daemon=True).start()
    def change(self):
        self.seq+=1; self.files=[]
        if self.pending: self.root.after_cancel(self.pending)
        self.render()
        self.pending=self.root.after(230,self.search_files)
    def search_files(self):
        self.pending=None; q=norm(self.q.get().strip()); cat=self.category.get()
        if q and cat in ("Все","Файлы","Папки"):
            threading.Thread(target=file_query,args=(q,self.seq,self.events,cat),daemon=True).start()
    def render(self):
        q=norm(self.q.get().strip()); cat=self.category.get()
        if not q:
            rows=[e for e in self.catalog if e[0] in ("Приложения по умолчанию","Параметры Windows","Диспетчер задач","Панель управления","Центр обновления Windows","Звук")]
            if cat=="Приложения": rows=self.apps[:60]
            elif cat=="Параметры": rows=[e for e in self.catalog if e[1]=="Параметры"]
            elif cat in ("Файлы","Папки"): rows=[]
        else:
            candidates=self.catalog+self.apps
            if cat=="Приложения": candidates=[e for e in candidates if e[1] in ("Приложение","Система")]
            elif cat=="Параметры": candidates=[e for e in candidates if e[1] in ("Параметры","Система")]
            elif cat in ("Файлы","Папки"): candidates=[]
            ranked=[(score(e,q),e) for e in candidates]
            rows=[e for s,e in sorted(ranked,key=lambda x:(-x[0],x[1][0].casefold())) if s>=0]
            rows+=sorted(self.files,key=lambda e:(-score(e,q),e[0].casefold()))
        old=self.selected()
        self.rows=[]; seen=set()
        self.tree.delete(*self.tree.get_children())
        for e in rows:
            key=(norm(e[0]),norm(e[2]))
            if key in seen: continue
            seen.add(key); i=str(len(self.rows)); self.rows.append(e)
            self.tree.insert("","end",iid=i,values=e[:3])
        if self.rows:
            i=str(self.rows.index(old)) if old in self.rows else "0"
            self.tree.selection_set(i); self.tree.focus(i); self.tree.see(i)
        else: self.detail.set("Нет результатов" if q else "Введите название для поиска")
    def selected(self):
        sel=self.tree.selection()
        return self.rows[int(sel[0])] if sel and hasattr(self,"rows") and int(sel[0])<len(self.rows) else None
    def selection(self,event=None):
        e=self.selected()
        if e:self.detail.set(e[2])
    def move(self,delta):
        if self.rows:
            sel=self.tree.selection(); i=max(0,min(len(self.rows)-1,(int(sel[0]) if sel else -1)+delta))
            self.tree.selection_set(str(i)); self.tree.focus(str(i)); self.tree.see(str(i))
        return "break"
    def open(self):
        e=self.selected()
        if not e:return
        try:launch(e)
        except Exception as ex:messagebox.showerror(NAME,"Не удалось открыть: "+str(ex))
    def menu(self,event):
        i=self.tree.identify_row(event.y)
        if not i:return
        self.tree.selection_set(i); e=self.selected(); m=tk.Menu(self.root,tearoff=0)
        m.add_command(label="Открыть",command=self.open)
        m.add_command(label="Копировать путь",command=lambda:(self.root.clipboard_clear(),self.root.clipboard_append(e[2])))
        if e[1] in ("Файл","Папка") or os.path.isfile(e[2]):
            m.add_command(label="Открыть расположение",command=lambda:subprocess.Popen(["explorer.exe","/select,"+e[2]]))
        m.tk_popup(event.x_root,event.y_root)
    def show(self):
        self.root.deiconify(); self.root.lift(); self.root.attributes("-topmost",True); self.root.focus_force()
        self.entry.focus_force(); self.entry.select_range(0,"end"); self.root.after(150,lambda:self.root.attributes("-topmost",False))
    def poll(self):
        try:
            while True:
                k,v=self.events.get_nowait()
                if k=="apps":self.apps=v; self.render()
                elif k=="status":self.status.set(v)
                elif k=="scan_done":self.scanning=False; self.search_files()
                elif k=="files":
                    if v[0]==self.seq:self.files=v[1]; self.render()
                elif k=="show":self.show()
                elif k=="hotfail":self.tip.set("Горячая клавиша занята • откройте окно с панели задач")
        except queue.Empty: pass
        self.root.after(80,self.poll)
    def close(self):
        self.stop.set(); self.root.destroy()
    def run(self):self.root.mainloop()
def selftest():
    e=entries()
    assert any(x[2]=="ms-settings:defaultapps" and score(x,"приложения по умолчанию")>=1000 for x in e)
    assert any(x[2]=="ms-settings:defaultapps" and score(x,"браузер")>0 for x in e)
    assert any(x[2]=="ms-settings:windowsupdate" for x in e)
    c=connect(); c.close()
    r=tk.Tk(); r.withdraw(); r.update(); r.destroy()
if __name__=="__main__":
    if "--self-test" in sys.argv: selftest()
    else: UI().run()
