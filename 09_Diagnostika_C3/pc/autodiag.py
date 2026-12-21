"""FeliciaDiag, dedicated data acquisition for the Felicia Log C3 1.0 USB protocol."""
import argparse
import ctypes
import os
from pathlib import Path
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import capture
import crank
import road
import vag4091
from metrics import frame, header, example, PROFILES, NAMES
from trip import Trip, SCHEDULE

BG='#0b1120'
NAV='#131d31'
PANEL='#1d2b42'
BLUE='#2563eb'
SKY='#55c8fa'
MUTED='#b3c5db'
INK='#f3f8ff'
MINT='#4fe3b5'
AMBER='#ffcb73'
ORDER=tuple(dict.fromkeys(g for p,_,_ in SCHEDULE for g in PROFILES[p][1]))
LABELS={1:'Lambda',3:'Pohon',4:'Vstřik',5:'Teploty',7:'Klapka',11:'Adaptace',
        12:'Regulace',15:'Korekce A',16:'Korekce B',17:'Snímač',18:'Časování'}


def demo(trip,quick=False):
    """Uses the same decoder, files, stop code and packaging as the hardware path."""
    if trip.kind!='DEMO':raise ValueError('Nesprávný zdroj ukázky')
    ms=100
    blocks=0
    def simulate(s):
        nonlocal ms,blocks
        s.line(f'FL1|BEGIN|{s.profile}|{s.seconds}')
        s.line(frame(ms,0,1,0xF6,b"047 906 030 N SIMOS 2P DEMO"))
        s.line(frame(ms+10,0,3,9,b''))
        s.line("FL1|ID|MATCH")
        if s.profile==2:
            s.line(frame(ms+50,0,5,0xfc,bytes.fromhex("FFFF88")))
            s.line("FL1|DTC|DONE")
        seq=9
        groups=PROFILES[s.profile][1]
        for g in groups:
            ms+=70
            s.line(frame(ms,g,seq,2,header(g)));seq+=2
        values=[(g,i) for i in range(10) for g in groups]
        if s.profile==2:values=[(g,i) for g in groups for i in range(10)]
        for g,i in values:
            ms+=150
            data=example(g,i)
            if g==1:data=bytes([data[0],172,42 if i%2 else 8,0])
            if g==3:data=data[:3]+bytes([160+i])
            if g==12:data=data[:3]+bytes([42 if i%2 else 8])
            if s.waiting and i<2:data=bytes([0])+data[1:]
            s.line(frame(ms,g,seq,244,data));seq+=2
            if s.stop.wait(0 if quick else .105):
                s.line('FL1|END|STOP')
                return 'STOP'
        if trip.driving and not s.waiting:
            blocks+=1
            if blocks>=max(2,len(road.PLANS[trip.mode])):
                trip.cancel()
                s.line('FL1|END|STOP')
                return 'STOP'
        s.line('FL1|END|OK')
        return 'OK'
    return trip.acquire(simulate,0 if quick else .25)


def output_root():
    base=capture.log_root()
    try:
        base.mkdir(exist_ok=True,parents=True)
        from tempfile import TemporaryFile
        with TemporaryFile(dir=base):pass
        return base
    except OSError:
        return Path(os.environ.get("LOCALAPPDATA",Path.home()))/'FeliciaDiag'/'Zaznamy'


def number(val):
    if val is None:return '—'
    if isinstance(val,str):return val
    return ('%.3f'%val).rstrip('0').rstrip('.').replace('.',',')


class Window:
    def __init__(self,root,folder,demo_only=False):
        self.root=root
        self.folder=folder
        self.job=None
        self.closing=False
        self.stop_requested=False
        self.demo_only=demo_only
        self.rendered=False
        root.title('FeliciaDiag 1.4 · Sběr dat · 1.3 MPI')
        root.configure(bg=BG)
        root.geometry('%dx%d'%(min(1040,root.winfo_screenwidth()-30),min(695,root.winfo_screenheight()-90)))
        root.minsize(760,525)
        root.protocol('WM_DELETE_WINDOW',self.on_close)
        root.option_add('*Font',('Segoe UI',-14))
        left=tk.Frame(root,bg=NAV,width=214)
        left.pack(side='left',fill='y')
        left.pack_propagate(False)
        self.label(left,'FeliciaDiag',-27,SKY,True).pack(anchor='w',padx=18,pady=(20,0))
        self.label(left,'1.3 MPI   /   ESP32-C3',-14,MUTED).pack(anchor='w',padx=19,pady=(0,12))
        self.label(left,'DIAGNOSTIKA',-12,MUTED,True).pack(anchor='w',padx=18,pady=(0,8))
        right=tk.Frame(root,bg=BG)
        right.pack(side='left',fill='both',expand=True)
        top=tk.Frame(right,bg=NAV)
        top.pack(fill='x')
        self.top=self.label(top,'Sběr dat',-21,INK,True)
        self.top.pack(side='left',padx=19,pady=14)
        self.port=self.label(top,'Pouze čtení   •   01 Motor',-13,MINT,True)
        self.port.pack(side='right',padx=16)
        self.pages={}
        self.nav={}
        self.active=''
        for idx,key in enumerate(['Sběr dat','Živá data (08)','G28 a horní úvrať','Paměť závad (02)','Informace o ECU','Záznamy']):
            self.pages[key]=tk.Frame(right,bg=BG)
            b=self.button(left,key,lambda name=key:self.show(name),PANEL,INK)
            b.configure(anchor='w')
            b.pack(fill='x',padx=12,pady=3)
            self.nav[key]=b
        self.firmware=self.label(left,'Felicia Log C3 1.0\nSIMOS 2P  •  KW1281',-13,MUTED)
        self.firmware.pack(side='bottom',anchor='w',padx=17,pady=19)
        self.side=self.label(left,'Připraveno',-14,MINT,True)
        self.side.configure(wraplength=181)
        self.side.pack(side='bottom',anchor='w',padx=17,pady=6)
        self.stopbutton=self.button(left,'Zastavit a uložit',self.stop,'#974020',INK)
        self.stopbutton.pack(side='bottom',fill='x',padx=12,pady=6)
        self.stopbutton.configure(state='disabled')
        left.bind('<Configure>',self.size_menu)
        main=self.pages['Sběr dat']
        modes=tk.Frame(main,bg=BG)
        modes.pack(fill='x',pady=(0,10))
        self.label(modes,'Režim',-14,MUTED,True).pack(side='left',padx=(1,12))
        self.selector=ttk.Combobox(modes,state='readonly',values=list(road.MODES.values()),font=('Segoe UI',-15))
        self.selector.pack(side='left',fill='x',expand=True,ipady=4)
        self.selector.current(list(road.MODES).index('spark'))
        self.selector.bind('<<ComboboxSelected>>',lambda e:self.choose())
        self.banner=tk.Frame(main,bg=PANEL)
        self.banner.pack(fill='x',pady=(0,12))
        self.kicker=self.label(self.banner,'AUTOMATICKÉ MĚŘENÍ',-12,SKY,True)
        self.kicker.pack(anchor='w',padx=17,pady=(14,4))
        self.head=self.label(self.banner,'Připraveno ke sběru',-24,INK,True)
        self.head.pack(anchor='w',padx=17)
        self.clock=self.label(self.banner,'',-22,MINT,True)
        self.explain=self.label(self.banner,'Připoj ESP32, klikni na Spustit sběr a nastartuj. Port vyberu automaticky.',-15,MUTED)
        self.explain.configure(wraplength=465)
        self.explain.pack(anchor='w',padx=17,pady=(4,9))
        self.track=tk.Canvas(self.banner,bg=PANEL,highlightthickness=0,height=9)
        self.track.pack(fill='x',padx=17)
        self.percent=0
        self.track.bind('<Configure>',lambda e:self.bar(self.percent))
        self.info=self.label(self.banner,'VAG 409.1   •   11 skupin   •   přibližně 4 minuty po rozpoznání otáček',-13,MUTED)
        self.info.pack(anchor='w',padx=17,pady=(8,14))
        self.banner.bind('<Configure>',lambda e:self.explain.configure(wraplength=max(200,e.width-40)))
        tools=tk.Frame(main,bg=BG)
        tools.pack(fill='x')
        self.startbutton=self.button(tools,'Spustit sběr',lambda:self.go(False),BLUE,INK)
        self.startbutton.pack(side='left',padx=(0,8))
        self.testbutton=self.button(tools,'Ukázka bez auta',lambda:self.go(True),PANEL,INK)
        self.testbutton.pack(side='left')
        if demo_only:self.startbutton.configure(state='disabled')
        self.version=ttk.Combobox(tools,state='readonly',values=capture.VERSIONS,width=11,font=('Segoe UI',-14))
        self.version.set(capture.VERSIONS[0])
        self.version.pack(side='right',ipady=5)
        self.label(tools,'Verze',-13,MUTED).pack(side='right',padx=6)
        self.label(main,'POSLEDNÍ HODNOTY',-12,MUTED,True).pack(anchor='w',pady=(15,5))
        stats=tk.Frame(main,bg=BG)
        stats.pack(fill='x')
        self.cards=[]
        for i,(tag,title) in enumerate([('rpm','Otáčky · ot/min'),('water','Voda · °C'),('volts','Napětí · V'),('pulse','Vstřik · ms')]):
            stats.columnconfigure(i,weight=1,uniform='cells')
            box=tk.Frame(stats,bg=PANEL)
            box.grid(row=0,column=i,sticky='nsew',padx=(0,5 if i!=3 else 0))
            caption=self.label(box,title,-12,MUTED)
            caption.pack(pady=(8,0))
            lab=self.label(box,'—',-23,INK,True)
            lab.pack(pady=(0,7))
            self.cards.append((caption,lab))
        self.file=self.label(main,'Na konci přenes jeden ZIP na hlavní PC. Data zůstávají na notebooku.',-13,MUTED)
        self.file.configure(wraplength=465)
        self.file.pack(anchor='w',pady=(13,4))
        self.reveal=self.button(main,'Ukázat výsledný ZIP',self.open_result,'#0b6759',INK)
        self.reveal.pack(anchor='w',pady=2)
        self.reveal.configure(state='disabled')
        self.plan=tk.Frame(main,bg=BG)
        self.tiles={}
        for col in range(3):self.plan.grid_columnconfigure(col,weight=1,uniform='groups')
        main.bind('<Configure>',self.size_plan)
        v=self.pages['Živá data (08)']
        self.label(v,'01 Motor   /   08 Měřené hodnoty   ·   VAG-COM 409.1 CZ',-14,SKY,True).pack(anchor='w',pady=(0,9))
        self.address=self.label(v,'',-13,INK)
        self.address.configure(wraplength=470)
        self.address.pack(side='bottom',anchor='w',pady=(5,0))
        self.note=self.label(v,'',-13,MUTED)
        self.note.configure(wraplength=470)
        self.note.pack(side='bottom',anchor='w',pady=(8,0))
        v.bind('<Configure>',self.size_live)
        pane=tk.Frame(v,bg=BG)
        pane.pack(fill='both',expand=True)
        columns=('g','name','value','unit','raw','stamp')
        self.table=ttk.Treeview(pane,show='headings',columns=columns,height=8,selectmode='browse')
        bar=ttk.Scrollbar(pane,command=self.table.yview)
        bar.pack(side='right',fill='y')
        self.table.configure(yscrollcommand=bar.set)
        self.table.pack(fill='both',expand=True)
        for k,title,width in zip(columns,['Pole','Veličina','Simos','Jedn.','B hex','ESP · ms'],[55,159,78,66,54,80]):
            self.table.heading(k,text=title)
            self.table.column(k,width=width,minwidth=39,anchor='w' if k=='name' else 'center')
        st=ttk.Style(root)
        st.theme_use('clam')
        st.configure('Treeview',background=PANEL,fieldbackground=PANEL,foreground=INK,rowheight=29,font=('Segoe UI',-14),borderwidth=0)
        st.configure('Treeview.Heading',background=NAV,foreground=SKY,font=('Segoe UI',-13,'bold'),padding=6)
        st.map('Treeview',background=[('selected',BLUE)])
        self.table.bind('<<TreeviewSelect>>',lambda e:self.describe_field())
        self.reset_table()
        self.setup_crank()
        self.faults=self.detail('Paměť závad (02)','Výpis závad z ECU',
            'Závady čte jen Krátký test, po skupině 017. Jízdní režimy čtou pouze měřené hodnoty. Paměť se nemaže.')
        self.ecu=self.detail('Informace o ECU','Identifikace motoru',
            'Program čeká na převodník Felicia Log C3 1.0. Po potvrzení 047 906 030 N může číst měřené hodnoty. ID samo neurčuje verzi čipu.')
        self.records=self.detail('Záznamy','Záznamy pro hlavní PC',
            'Každý pokus má vlastní složku a ZIP. Přenes soubor Felicia_…zip. Archivy UKAZKA_…zip jsou simulované. Pokud se měření přeruší, uschovej i částečný výsledek.')
        self.records.configure(text=str(folder))
        self.button(self.pages['Záznamy'],'Otevřít složku',self.open_folder,BLUE,INK).pack(anchor='w')
        self.choose()
        self.show('Sběr dat')
        self.root.after(140,self.tick)

    def setup_crank(self):
        page=self.pages['G28 a horní úvrať']
        self.label(page,'Výpočet z externího měření',-21,INK,True).pack(anchor='w')
        body=self.label(page,'K-line poskytuje povel ECU. Pro určení polohy G28 potřebuješ společný záznam s ověřenou značkou HÚ 1/4 nebo s jiskrou a nezávislým odečtem stroboskopu.',-14,MUTED)
        body.pack(anchor='w',pady=(6,10))
        files=tk.Frame(page,bg=BG)
        files.pack(anchor='w')
        self.load_button=self.button(files,'Načíst CSV',self.import_crank,BLUE,INK)
        self.load_button.pack(side='left')
        self.scope_open=self.button(files,'Otevřít výsledek',self.open_crank,PANEL,INK)
        self.scope_open.pack(side='left',padx=8)
        self.scope_open.configure(state='disabled')
        self.scope_path=None
        self.scope_title=self.label(page,'Bez reference HÚ',-17,AMBER,True)
        self.scope_title.pack(anchor='w',pady=(12,3))
        self.scope_values=self.label(page,'Samotný G28 umožní odhadnout šířku výřezu. Časy odpovědí ESP32 sem nepatří.',-14,INK)
        self.scope_values.pack(anchor='w')
        fmt=self.label(page,'CSV · time_us,g28,tdc14,spark14  (úrovně 0/1)\nHrany · time_us,event  nebo  time_us,event,strobe_btdc_deg\nUstálené otáčky, nejméně tři celé cykly G28.',-13,MUTED)
        fmt.pack(anchor='w',pady=(12,0))
        page.bind('<Configure>',lambda e:[w.configure(wraplength=max(200,e.width-10))
                 for w in (body,self.scope_values,fmt)])

    def import_crank(self):
        if self.job and not self.job.done.is_set():return
        path=filedialog.askopenfilename(parent=self.root,title='Současný záznam G28 a značky HÚ',
                                        filetypes=[('Záznam CSV','*.csv')])
        if path:self.read_crank(path)

    def read_crank(self,path):
        self.scope_open.configure(state='disabled')
        self.scope_path=None
        try:
            result,cycles=crank.read_capture(path)
            self.scope_path=crank.save_result(self.folder,result,cycles)
        except (ValueError,OSError) as exc:
            self.scope_title.configure(text='Záznam nelze vyhodnotit',fg=AMBER)
            self.scope_values.configure(text=str(exc)[:155])
            return
        def pretty(k):
            return f"{result[k]['median']:.2f}°".replace('.',',')
        def relative(k):
            if k not in result:return 'chybí měření'
            v=result[k]['median']
            if abs(v)<.005:return 'na úrovni značky'
            return pretty(k).lstrip('-')+(' před HÚ' if v>0 else ' po HÚ')
        edge='vzestup' if result['end_edge']=='rise' else 'sestup'
        title={'strobe':'Odhad ze zadaného předstihu','tdc14':'Odhad podle dodané značky 1/4',
               None:'Pouze G28 · chybí značka HÚ'}[result['reference']]
        self.scope_title.configure(text=title,
                                   fg=SKY if result['reference'] else AMBER)
        self.scope_values.configure(text='\n'.join([
            f"{len(cycles)} otáček  ·  {result['rpm']['median']:.0f} ot/min  ·  mediány",
            'Šířka souvislého výřezu   '+pretty('width_deg'),
            'Začátek výřezu   '+relative('start_before_deg'),
            f'Konec výřezu ({edge})   '+relative('end_before_deg'),
            ('Vstup ze stroboskopu   '+relative('input_strobe_deg') if result['reference']=='strobe'
             else 'Jiskra 1/4   '+relative('spark_before_deg')),
            'Přesnost mechanické značky nelze ověřit ze souboru.']))
        self.scope_open.configure(state='normal')

    def open_crank(self):
        if self.scope_path:
            try:os.startfile(str(self.scope_path))
            except OSError as exc:messagebox.showerror('Složka výsledku',str(exc))

    def choose(self):
        if self.job and not self.job.done.is_set():return
        self.mode=list(road.MODES)[self.selector.current()]
        driving=self.mode!='test'
        self.selected=tuple(dict.fromkeys(g for p,_ in road.PLANS[self.mode] for g in PROFILES[p][1])) if driving else ORDER
        self.kicker.configure(text='ZÁZNAM DO ZASTAVENÍ' if driving else 'AUTOMATICKÉ MĚŘENÍ')
        self.head.configure(text='Připraveno k jízdě' if driving else 'Připraveno ke sběru',fg=INK)
        self.explain.configure(text=road.INFO[self.mode])
        self.startbutton.configure(text='Spustit jízdu' if driving else 'Spustit sběr')
        self.info.configure(text='Spusť před odjezdem. Po zaparkování zvol Zastavit a uložit.' if driving else 'VAG 409.1   •   11 skupin   •   přibližně 4 minuty')
        self.clock.configure(text='00:00:00')
        if driving:self.clock.place(relx=1,x=-17,y=30,anchor='ne')
        else:self.clock.place_forget()
        self.track.configure(height=1 if driving else 9)
        self.bar(0)
        for box in self.plan.winfo_children():box.destroy()
        self.tiles.clear()
        for j,g in enumerate((*self.selected,0)):
            box=tk.Frame(self.plan,bg=PANEL)
            box.grid(row=j//3,column=j%3,sticky='ew',padx=(0,4),pady=(0,3))
            title=f'{g:03d}  {LABELS[g]}' if g else 'Celkem skupin'
            value=self.label(box,'—' if g else f'0 / {len(self.selected)}',-13,SKY,True)
            value.pack(side='right',padx=(0,9))
            self.label(box,title,-13,INK,not g).pack(side='left',padx=(9,1),pady=5)
            self.tiles[g]=value
        self.keys={'drive':('rpm','map','pulse','throttle'),'mix':('rpm','map','pulse','throttle'),
                   'spark':('rpm','map','q','trim'),'coolant':('rpm','volts','water','air')
                   }.get(self.mode,('rpm','water','volts','pulse'))
        names={'rpm':'Otáčky · ot/min','map':'Tlak · kPa','pulse':'Vstřik · ms','throttle':'Klapka · °',
               'volts':'Napětí · V','water':'Voda · °C','air':'Sání · °C','q':'Časování · q','trim':'Korekce · 1/4'}
        for key,(caption,value) in zip(self.keys,self.cards):
            caption.configure(text=names[key])
            value.configure(text='—')
        self.size_plan()

    def size_plan(self,event=None):
        if not hasattr(self,'mode'):return
        widget=self.pages['Sběr dat']
        if widget.winfo_height()>=570 and widget.winfo_width()>=500:
            if not self.plan.winfo_manager():self.plan.pack(fill='x',pady=(14,0))
        else:
            self.plan.pack_forget()

    def size_menu(self,event):
        compact=event.height<650
        self.firmware.pack_configure(pady=4 if compact else 19)
        for button in [*self.nav.values(),self.stopbutton]:
            button.configure(pady=3 if compact else 10)

    def size_live(self,event):
        for label in (self.note,self.address):
            label.configure(wraplength=max(200,event.width-10))

    def label(self,parent,text,size,color,bold=False):
        return tk.Label(parent,text=text,font=('Segoe UI',size,'bold' if bold else 'normal'),fg=color,
                        bg=parent['bg'],anchor='w',justify='left',bd=0,padx=0,pady=0)

    def detail(self,key,title,body):
        f=self.pages[key]
        self.label(f,title,-21,INK,True).pack(anchor='w')
        t=self.label(f,body,-15,MUTED)
        t.configure(wraplength=470)
        t.pack(anchor='w',pady=15)
        result=self.label(f,'—',-16,SKY,True)
        result.configure(wraplength=470)
        result.pack(anchor='w',pady=14)
        return result

    def button(self,parent,text,command,background,fg):
        return tk.Button(parent,text=text,command=command,bg=background,fg=fg,activebackground='#32588e',
                         activeforeground=INK,relief='flat',bd=0,padx=13,pady=10,cursor='hand2',
                         font=('Segoe UI',-15,'bold'),disabledforeground='#9aa9bc')

    def show(self,name):
        if self.active:self.pages[self.active].pack_forget()
        for key,b in self.nav.items():b.configure(bg=BLUE if key==name else PANEL)
        self.top.configure(text=name)
        self.pages[name].pack(fill='both',expand=True,padx=17,pady=15)
        self.active=name

    def bar(self,p):
        w=self.track.winfo_width()
        self.track.delete('all')
        self.percent=p
        if getattr(self,'mode','test')!='test':return
        parts=len(SCHEDULE)
        for i in range(parts):
            x=i*w/parts
            width=max(0,w/parts-4)
            self.track.create_rectangle(x,0,x+width,9,fill='#40516a',outline='')
            factor=min(1,max(0,p*parts-i))
            if factor:self.track.create_rectangle(x,0,x+width*factor,9,fill=MINT,outline='')

    def reset_table(self):
        self.latest={}
        self.table.delete(*self.table.get_children())
        for g in ORDER:
            for i,name in enumerate(NAMES[g],1):
                key=f'{g:03d}.{i}'
                self.table.insert('','end',iid=key,values=(key,name,'—','—','—','—'))
        self.table.selection_set('018.4')
        self.table.yview_moveto(0)
        self.describe_field()

    def describe_field(self):
        selection=self.table.selection()
        if not selection:return
        g,n=map(int,selection[0].split('.'))
        i=n-1
        key,source,reader,desc,typ,a=vag4091.describe(g,i)
        row=self.latest.get(g)
        self.note.configure(text=f'{key}  ·  reference F4   {source}   /   rutina {reader}   /   popis {desc}   /   typ {typ}, A {a}')
        if not row:
            info='Bez vzorku. Vyber pole pro zobrazení jeho zdroje v referenčním programu.'
        elif row['type']!='F4':
            info='Přijata odpověď E7 s vlastním popisem. Převod F4 se nepoužívá.'
        else:
            val,unit,note=vag4091.display(g,i,row['fields'][i]['b'])
            basis='profil ROM' if row['basis']=='ROM' else 'hlavička 02'
            if (g,n)==(18,4):note=row['note']+'.'
            info=f'Model 409.1 CZ   {val} {unit}   ·   {basis}   ·   poslední vzorek.  {note}'
        self.address.configure(text=info,fg=AMBER if g==18 and n==4 else INK)

    def go(self,sim):
        if (self.job and not self.job.done.is_set()) or (self.demo_only and not sim):return
        self.job=Trip(self.folder,sim,self.version.get(),self.mode)
        self.stop_requested=False
        self.rendered=False
        self.reset_table()
        self.show('Sběr dat')
        self.render()
        threading.Thread(target=self.job.run,args=(demo if sim else None,),daemon=False).start()

    def stop(self):
        if self.job and not self.job.done.is_set():
            self.stop_requested=True
            self.job.cancel()
            self.stopbutton.configure(state='disabled')

    def on_close(self):
        if self.job and not self.job.done.is_set():
            self.closing=True
            self.stop()
            self.show('Sběr dat')
        else:self.root.destroy()

    def open_result(self):
        if not self.job or not self.job.done.is_set():return
        p=Path(self.job.snapshot()['file'])
        if p.is_file():
            import subprocess
            subprocess.Popen(['explorer.exe','/select,',str(p.resolve())])
        else:self.open_folder()

    def open_folder(self):
        try:
            self.folder.mkdir(parents=True,exist_ok=True)
            os.startfile(str(self.folder.resolve()))
        except OSError as exc:messagebox.showerror('Složka záznamů',str(exc))

    def render(self):
        job=self.job
        x=job.snapshot()
        finished=job.done.is_set()
        ok=x['status']=='OK'
        lab='UKÁZKA • BEZ AUTA' if job.kind=='DEMO' else 'POUZE ČTENÍ'
        color=MINT if ok else AMBER if finished else SKY
        self.port.configure(text=lab+('   /   '+x['port'] if x['port'] else ''),fg=AMBER if job.kind=='DEMO' else MINT)
        self.side.configure(text=('UKÁZKA · ' if job.kind=='DEMO' else '')+(x['title'] if finished else f"Vzorky  {x['samples']}"),fg=color)
        self.head.configure(text='Ukládám…' if self.stop_requested and not finished else x['title'],fg=color)
        self.explain.configure(text=x['detail'][:144])
        n=x['number']
        phase=f'BLOK {n}' if job.driving else f'ČÁST {n} / {len(SCHEDULE)}'
        self.kicker.configure(text=('VÝSLEDEK' if finished else phase if n else 'PŘIPOJENÍ')+'    •    '+lab)
        self.clock.configure(text=road.duration(x['run_seconds']))
        for g in self.selected:
            count=x['main_counts'][g]
            active=not finished and n and x['group']==f'{g:03d}'
            self.tiles[g].configure(text=str(count) if count else ('chybí' if finished and not job.driving else '—'),
                                    fg=SKY if active else MINT if count else AMBER if finished else MUTED)
        self.tiles[0].configure(text=f"{len(x['main_counts'])} / {len(self.selected)}")
        p=min(.94,x['elapsed']/max(1,x['duration'])) if x['duration'] else 0
        self.bar(1 if ok else max(0,n-1+p)/len(SCHEDULE))
        self.info.configure(text=f"Vzorky  {x['samples']}    •    "+('Skupina '+x['group'] if x['group'] else 'SIMOS 2P')+'    •    '+x['ecu'])
        for key,(_,b) in zip(self.keys,self.cards):b.configure(text=number(x['reading'].get(key)))
        self.latest=x['last']
        for g,row in self.latest.items():
            for i,f in enumerate(row['fields'],1):
                key=f'{g:03d}.{i}'
                name='Velikost adaptace' if key=='011.2' and row['type']=='F4' else f['name']
                values=(key,name,number(f['v']),f['u'],f"{f['b']:02X}",row['ms'])
                self.table.item(key,values=values)
        self.describe_field()
        self.faults.configure(text=x['dtc'][:320])
        self.ecu.configure(text='\n'.join(x['identity'])[:360] or x['ecu'])
        self.records.configure(text=x['file'] or str(self.folder))
        self.file.configure(text=('Přenes soubor  ' if job.kind=='AUTO' else 'Ukázka  ')+Path(x['file']).name if x['file'] else
                            ('Soubor nebylo možné uložit.' if finished else
                             f"Ukládám průběžně na disk. Relace s výpadkem  {x['interruptions']}." if job.driving else 'Každý dokončený blok se průběžně zálohuje.'))
        self.reveal.configure(state='normal' if finished and x['file'] else 'disabled',
                              text='Otevřít složku' if x['status']=='FILE_ERROR' else 'Ukázat výsledný ZIP')
        self.startbutton.configure(state='normal' if finished and not self.demo_only else 'disabled')
        self.testbutton.configure(state='normal' if finished else 'disabled')
        self.stopbutton.configure(state='normal' if not finished and not self.stop_requested else 'disabled')
        self.version.configure(state='readonly' if finished else 'disabled')
        self.selector.configure(state='readonly' if finished else 'disabled')
        self.load_button.configure(state='normal' if finished else 'disabled')

    def tick(self):
        if self.job:
            if not self.rendered:
                finished=self.job.done.is_set()
                self.render()
                self.rendered=finished
            if self.closing and self.job.done.is_set():
                self.root.destroy()
                return
        self.root.after(220,self.tick)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--demo',action='store_true',help='Ukázka, fyzické porty jsou vypnuté.')
    parser.add_argument('--test-output',type=Path)
    parser.add_argument('--mode',choices=road.MODES)
    opt=parser.parse_args()
    if opt.test_output is not None:
        if not opt.demo:parser.error('Vyžaduje --demo')
        task=Trip(opt.test_output,True,mode=opt.mode or 'test')
        task.run(lambda job:demo(job,True))
        return 0 if task.snapshot()['status']=='OK' else 1
    if os.name=='nt':ctypes.windll.user32.SetProcessDPIAware()
    root=tk.Tk()
    w=Window(root,output_root(),opt.demo)
    if opt.mode:
        w.selector.current(list(road.MODES).index(opt.mode))
        w.choose()
    if opt.demo:root.after(350,lambda:w.go(True))
    root.mainloop()
    return 0

if __name__=='__main__':sys.exit(main())
