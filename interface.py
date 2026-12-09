"""Desktop interface for the consolidated stitching engine."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import cv2
from stitching import stitch_files
from evaluate import DATASET, dataset_paths
from app import GALLERY, save_result

class PanoramaApp:
    BG = '#eef3f8'
    WHITE = '#ffffff'
    NAVY = '#142743'
    INK = '#203550'
    MUTED = '#62748a'
    BLUE = '#215fcc'
    LINE = '#dce5ef'
    PREVIEW = '#f4f7fb'

    def __init__(self, root):
        self.root = root
        root.title('Panorama Studio | Image Stitching')
        root.geometry('1080x750')
        root.minsize(830, 700)
        root.configure(bg=self.BG)
        self.paths=[]; self.result=None; self.future=None; self.executor=ThreadPoolExecutor(max_workers=1)
        self.source=tk.StringVar(value='dataset'); self.resolution=tk.StringVar(value='640'); self.dataset=tk.StringVar()
        self.status=tk.StringVar(value='Choose overlapping photographs.'); self.filename=tk.StringVar(value='panorama.png')
        self.metrics=tk.StringVar(value='No result yet.'); self.metric_heading=tk.StringVar(value='STITCHING METRICS'); self.gallery_source=tk.StringVar(value='dataset')
        self.gallery_paths=[]; self.preview_photo=None; self.gallery_photo=None; self.gallery_image=None
        self.metric_values = {key:tk.StringVar(value='—') for key in ('matches','inliers','ratio','runtime','size','retained')}
        self._setup_style()

        header=tk.Frame(root,bg=self.NAVY,padx=25,pady=6)
        header.pack(fill='x')
        self._label(header,'COMPUTER VISION  /  IMAGE STITCHING',10,True,bg=self.NAVY,fg='#a9c8ff').pack(anchor='w')
        self._label(header,'Panorama Studio',23,True,bg=self.NAVY,fg='white').pack(anchor='w',pady=(2,0))
        self._label(header,'SIFT  ·  RANSAC  ·  Graph-cut seams  ·  Multi-band blending',10,bg=self.NAVY,fg='#c5d4e8').pack(anchor='w',pady=(3,0))
        tabs=ttk.Notebook(root,style='Studio.TNotebook')
        tabs.pack(fill='both',expand=True,padx=16,pady=(7,5))
        work=tk.Frame(tabs,bg=self.BG); gallery=tk.Frame(tabs,bg=self.BG)
        tabs.add(work,text='  Generate panorama  '); tabs.add(gallery,text='  Saved gallery  ')
        body=tk.Frame(work,bg=self.BG); body.pack(fill='both',expand=True,pady=6)
        body.columnconfigure(1,weight=1); body.rowconfigure(0,weight=1)
        sidebar=self._panel(body); sidebar.grid(row=0,column=0,sticky='nsew',padx=(0,12))
        main=self._panel(body); main.grid(row=0,column=1,sticky='nsew')

        self._label(sidebar,'01  /  INPUTS',11,True,fg=self.BLUE).pack(anchor='w')
        self._label(sidebar,'Image source',10,True).pack(anchor='w',pady=(6,2))
        self.source_box=ttk.Combobox(sidebar,textvariable=self.source,values=['dataset','uploaded'],state='readonly',width=25)
        self.source_box.pack(fill='x'); self.source_box.bind('<<ComboboxSelected>>',self.change_source)
        self._label(sidebar,'Dataset set',10,True).pack(anchor='w',pady=(6,2))
        folders=sorted(p.name for p in DATASET.iterdir() if p.is_dir()) if DATASET.is_dir() else []
        source_controls=tk.Frame(sidebar,bg=self.WHITE); source_controls.pack(fill='x')
        self.set_box=ttk.Combobox(source_controls,textvariable=self.dataset,values=folders,state='readonly',width=10)
        self.set_box.pack(side='left',fill='x',expand=True,padx=(0,5)); self.set_box.bind('<<ComboboxSelected>>',self.load_set)
        self.choose=ttk.Button(source_controls,text='Choose photos…',command=self.choose_files)
        self.choose.pack(side='right',fill='x')
        self._label(sidebar,'Maximum image side (px)',10,True).pack(anchor='w',pady=(6,2))
        self.res_box=ttk.Combobox(sidebar,textvariable=self.resolution,values=['640','1280'],state='readonly',width=25)
        self.res_box.pack(fill='x'); self.res_box.bind('<<ComboboxSelected>>',self.invalidate)
        self._label(sidebar,'640: standard  ·  1280: higher detail',9,fg=self.MUTED).pack(anchor='w',pady=(3,0))
        self._line(sidebar)
        self._label(sidebar,'02  /  INPUT ORDER',11,True,fg=self.BLUE).pack(anchor='w')
        self._label(sidebar,'Adjacent photographs must overlap.',9,fg=self.MUTED).pack(anchor='w',pady=(4,6))
        list_area=tk.Frame(sidebar,bg=self.WHITE); list_area.pack(fill='x')
        self.listbox=self._list(list_area,4); self.listbox.pack(side='left',fill='x',expand=True)
        scroll=ttk.Scrollbar(list_area,orient='vertical',command=self.listbox.yview); scroll.pack(side='right',fill='y'); self.listbox.configure(yscrollcommand=scroll.set)
        ordering=tk.Frame(sidebar,bg=self.WHITE); ordering.pack(fill='x',pady=(5,0))
        self.up=ttk.Button(ordering,text='↑ Up',command=lambda:self.move(-1)); self.up.pack(side='left',fill='x',expand=True,padx=(0,4))
        self.down=ttk.Button(ordering,text='↓ Down',command=lambda:self.move(1)); self.down.pack(side='left',fill='x',expand=True,padx=(4,0))
        self.generate=ttk.Button(sidebar,text='Generate panorama',style='Accent.TButton',command=self.run)
        self.generate.pack(fill='x',pady=(8,4))
        self.progress=ttk.Progressbar(sidebar,mode='indeterminate',style='Studio.Horizontal.TProgressbar')
        self.progress.pack(fill='x',pady=(2,0))

        self._label(main,'03  /  PANORAMA PREVIEW',11,True,fg=self.BLUE).pack(anchor='w')
        self.status_label=tk.Label(main,textvariable=self.status,bg=self.WHITE,fg=self.MUTED,font=('Segoe UI',10),anchor='w',justify='left',wraplength=480)
        self.status_label.pack(fill='x',pady=(5,9))
        self.preview_area=tk.Frame(main,bg=self.PREVIEW,highlightbackground=self.LINE,highlightthickness=1,height=80)
        self.preview_area.pack(fill='both',expand=True)
        self.preview=tk.Label(self.preview_area,bg=self.PREVIEW,fg=self.MUTED,font=('Segoe UI',12),justify='center',text='Your panorama will appear here.\nSelect inputs and click Generate panorama.')
        self.preview.place(relx=.5,rely=.5,anchor='center')
        self.preview_area.bind('<Configure>',self._resize_preview)
        tk.Label(main,textvariable=self.metric_heading,font=('Segoe UI',10,'bold'),bg=self.WHITE,fg=self.MUTED,anchor='w').pack(anchor='w',pady=(10,5))
        metrics=tk.Frame(main,bg=self.WHITE); metrics.pack(fill='x')
        for column in range(3): metrics.columnconfigure(column,weight=1,uniform='metrics')
        for index,(key,label) in enumerate([('matches','Good matches'),('inliers','RANSAC inliers'),('ratio','Inlier ratio'),('runtime','Runtime'),('size','Output size (px)'),('retained','Content retained')]):
            tile=tk.Frame(metrics,bg=self.PREVIEW,padx=8,pady=5,highlightbackground=self.LINE,highlightthickness=1)
            tile.grid(row=index//3,column=index%3,sticky='nsew',padx=3,pady=3)
            self._label(tile,label,9,bg=self.PREVIEW,fg=self.MUTED).pack(anchor='w')
            tk.Label(tile,textvariable=self.metric_values[key],bg=self.PREVIEW,fg=self.INK,font=('Segoe UI',15,'bold'),anchor='w').pack(fill='x')
        self._line(main)
        savebar=tk.Frame(main,bg=self.WHITE); savebar.pack(fill='x')
        self._label(savebar,'04  /  SAVE',10,True,fg=self.BLUE).pack(side='left',padx=(0,8))
        ttk.Entry(savebar,textvariable=self.filename,width=16).pack(side='left',fill='x',expand=True,padx=(0,8))
        self.save=ttk.Button(savebar,text='Save PNG + metrics',command=self.save_current,state='disabled'); self.save.pack(side='right')

        gallery_body=tk.Frame(gallery,bg=self.BG); gallery_body.pack(fill='both',expand=True,pady=6)
        gallery_body.columnconfigure(1,weight=1); gallery_body.rowconfigure(0,weight=1)
        side=self._panel(gallery_body); side.grid(row=0,column=0,sticky='nsew',padx=(0,12))
        gp=self._panel(gallery_body); gp.grid(row=0,column=1,sticky='nsew')
        self._label(side,'SAVED PANORAMAS',11,True,fg=self.BLUE).pack(anchor='w')
        self._label(side,'Image source',10,True).pack(anchor='w',pady=(6,2))
        box=ttk.Combobox(side,textvariable=self.gallery_source,values=['dataset','uploaded'],state='readonly',width=25)
        box.pack(fill='x'); box.bind('<<ComboboxSelected>>',self.refresh_gallery)
        ttk.Button(side,text='Refresh gallery',command=self.refresh_gallery).pack(fill='x',pady=8)
        self.gallery_list=self._list(side,12); self.gallery_list.pack(fill='both',expand=True); self.gallery_list.bind('<<ListboxSelect>>',self.show_gallery)
        self._label(gp,'GALLERY PREVIEW',11,True,fg=self.BLUE).pack(anchor='w')
        self.gallery_area=tk.Frame(gp,bg=self.PREVIEW,highlightbackground=self.LINE,highlightthickness=1)
        self.gallery_area.pack(fill='both',expand=True,pady=(10,0))
        self.gallery_preview=tk.Label(self.gallery_area,bg=self.PREVIEW,fg=self.MUTED,font=('Segoe UI',12),text='Select a saved panorama to preview.')
        self.gallery_preview.place(relx=.5,rely=.5,anchor='center')
        self.gallery_area.bind('<Configure>',self._resize_gallery)
        if folders: self.dataset.set(folders[0])
        self.change_source(); self.refresh_gallery(); root.protocol('WM_DELETE_WINDOW',self.close)

    def _setup_style(self):
        style=ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('.',font=('Segoe UI',10))
        style.configure('TButton',background='#e9eff7',foreground=self.INK,padding=(8,5),borderwidth=0)
        style.map('TButton',background=[('disabled','#edf0f4'),('pressed','#c9d9f2'),('active','#dbe7fa')],foreground=[('disabled','#94a1af')])
        style.configure('Accent.TButton',background=self.BLUE,foreground='white',font=('Segoe UI',11,'bold'),padding=(10,8),borderwidth=0)
        style.map('Accent.TButton',background=[('disabled','#a6b8d2'),('pressed','#164799'),('active','#184eaf')],foreground=[('disabled','#f1f4fa')])
        style.configure('TCombobox',padding=3,fieldbackground=self.WHITE,background='#e9eff7',foreground=self.INK,bordercolor=self.LINE,arrowsize=14)
        style.map('TCombobox',fieldbackground=[('readonly',self.WHITE),('disabled','#edf0f4')],foreground=[('disabled','#94a1af'),('readonly',self.INK)])
        style.configure('TEntry',padding=6,fieldbackground=self.WHITE,bordercolor=self.LINE,foreground=self.INK)
        style.configure('Studio.TNotebook',background=self.BG,borderwidth=0,tabmargins=0)
        style.configure('Studio.TNotebook.Tab',background='#dfe8f3',foreground=self.MUTED,padding=(12,9),font=('Segoe UI',10,'bold'))
        style.map('Studio.TNotebook.Tab',background=[('selected',self.WHITE),('active','#e9f0fa')],foreground=[('selected',self.BLUE)])
        style.configure('Studio.Horizontal.TProgressbar',background=self.BLUE,troughcolor=self.PREVIEW,bordercolor=self.LINE,thickness=5)

    def _label(self,parent,text,size,bold=False,bg=None,fg=None):
        return tk.Label(parent,text=text,font=('Segoe UI',size,'bold' if bold else 'normal'),bg=bg or self.WHITE,fg=fg or self.INK,anchor='w')

    def _panel(self,parent):
        return tk.Frame(parent,bg=self.WHITE,padx=14,pady=12,highlightbackground=self.LINE,highlightthickness=1)

    def _line(self,parent):
        tk.Frame(parent,bg=self.LINE,height=1).pack(fill='x',pady=6)

    def _list(self,parent,height):
        return tk.Listbox(parent,height=height,width=26,exportselection=False,font=('Segoe UI',10),bg=self.PREVIEW,fg=self.INK,selectbackground=self.BLUE,selectforeground='white',relief='flat',highlightbackground=self.LINE,highlightthickness=1,activestyle='none')

    def _resize_preview(self,event=None):
        if self.result is not None:
            self.preview_photo=self.photo(self.result[0]); self.preview.configure(image=self.preview_photo,text='')
        self.status_label.configure(wraplength=max(200,self.preview_area.winfo_width()-12))

    def _resize_gallery(self,event=None):
        if self.gallery_image is not None:
            p=self.gallery_image.copy(); p.thumbnail((max(1,self.gallery_area.winfo_width()-20),max(1,self.gallery_area.winfo_height()-20)),Image.Resampling.LANCZOS)
            self.gallery_photo=ImageTk.PhotoImage(p); self.gallery_preview.configure(image=self.gallery_photo,text='')

    def invalidate(self,event=None):
        self.result=None; self.save.configure(state='disabled'); self.preview.configure(image='',text='Your panorama will appear here.\nSelect inputs and click Generate panorama.'); self.preview_photo=None; self.metrics.set('No result yet.'); self.status.set('Ready to generate.')
        for variable in self.metric_values.values(): variable.set('—')
        self.metric_heading.set('STITCHING METRICS')

    def update_paths(self):
        self.listbox.delete(0,'end')
        for i,p in enumerate(self.paths,1): self.listbox.insert('end',f'{i}. {p.name}')
        self.invalidate()

    def change_source(self,event=None):
        dataset=self.source.get()=='dataset'; self.set_box.configure(state='readonly' if dataset else 'disabled'); self.choose.configure(state='disabled' if dataset else 'normal')
        if dataset: self.load_set()
        else: self.paths=[]; self.update_paths()

    def load_set(self,event=None):
        folder=DATASET/self.dataset.get(); self.paths=dataset_paths(folder) if self.dataset.get() and folder.is_dir() else []; self.update_paths()

    def choose_files(self):
        files=filedialog.askopenfilenames(title='Choose 2–5 overlapping photos',filetypes=[('Image files','*.jpg *.jpeg *.png *.bmp *.tif *.tiff'),('All files','*.*')])
        if files: self.paths=sorted(map(Path,files)); self.update_paths()

    def move(self,direction):
        selected=self.listbox.curselection()
        if not selected: return
        i=selected[0]; j=i+direction
        if 0<=j<len(self.paths): self.paths[i],self.paths[j]=self.paths[j],self.paths[i]; self.update_paths(); self.listbox.selection_set(j)

    def run(self):
        self.invalidate()
        if not 2<=len(self.paths)<=5: self.status.set('Select 2 to 5 overlapping images.'); return
        self.status.set('Processing — higher-resolution inputs may take longer.'); self.busy(True); self.run_source=self.source.get()
        self.future=self.executor.submit(stitch_files,list(self.paths),int(self.resolution.get())); self.root.after(100,self.poll)

    def busy(self,on):
        if on: self.progress.start(12)
        else: self.progress.stop(); self.progress.configure(value=0)
        for widget in (self.generate,self.up,self.down): widget.configure(state='disabled' if on else 'normal')
        self.source_box.configure(state='disabled' if on else 'readonly'); self.res_box.configure(state='disabled' if on else 'readonly')
        self.set_box.configure(state='readonly' if not on and self.source.get()=='dataset' else 'disabled'); self.choose.configure(state='normal' if not on and self.source.get()=='uploaded' else 'disabled')

    def poll(self):
        if not self.future.done(): self.root.after(100,self.poll); return
        self.busy(False)
        try: image,metrics=self.future.result()
        except (ValueError,OSError,cv2.error) as exc: self.status.set(f'Stitching stopped: {exc}'); return
        except Exception as exc: self.status.set(f'Unexpected error: {exc}'); return
        self.result=(image,metrics,self.run_source); self.preview_photo=self.photo(image); self.preview.configure(image=self.preview_photo,text='')
        values={'matches':metrics['total_good_matches'],'inliers':metrics['total_inliers'],'ratio':f"{metrics['combined_inlier_ratio']:.2f}%",'runtime':f"{metrics['runtime_seconds']:.2f} s",'size':f"{metrics['output_width']} × {metrics['output_height']}",'retained':f"{metrics['content_retention']:.2f}%"}
        for key,value in values.items(): self.metric_values[key].set(str(value))
        self.metric_heading.set(f"STITCHING METRICS  ·  {metrics['total_keypoints']} keypoints")
        self.metrics.set(f"Keypoints: {metrics['total_keypoints']} | Good matches: {metrics['total_good_matches']} | Inliers: {metrics['total_inliers']} ({metrics['combined_inlier_ratio']:.2f}%) | Runtime: {metrics['runtime_seconds']:.2f} s\nOutput: {metrics['output_width']} × {metrics['output_height']} px | Valid content retained: {metrics['content_retention']:.2f}%")
        self.status.set('Panorama generated. Inspect visual quality before saving.'); self.save.configure(state='normal')

    def photo(self,image):
        p=Image.fromarray(cv2.cvtColor(image,cv2.COLOR_BGR2RGB)); p.thumbnail((max(1,self.preview_area.winfo_width()-20),max(1,self.preview_area.winfo_height()-20)),Image.Resampling.LANCZOS); return ImageTk.PhotoImage(p)

    def save_current(self):
        if self.result is None: return
        try: dest=save_result(*self.result,self.filename.get())
        except (ValueError,OSError,cv2.error) as exc: self.status.set(str(exc)); return
        self.status.set(f'Saved: {dest}'); self.refresh_gallery()

    def refresh_gallery(self,event=None):
        folder=GALLERY/self.gallery_source.get(); self.gallery_paths=sorted(folder.glob('*.png')); self.gallery_list.delete(0,'end'); self.gallery_preview.configure(image='',text='Select a saved panorama to preview.'); self.gallery_photo=None; self.gallery_image=None
        for path in self.gallery_paths: self.gallery_list.insert('end',path.name)

    def show_gallery(self,event=None):
        selected=self.gallery_list.curselection()
        if not selected: return
        try:
            with Image.open(self.gallery_paths[selected[0]]) as f: p=f.convert('RGB')
            self.gallery_image=p; self._resize_gallery()
        except OSError as exc: messagebox.showerror('Gallery',str(exc))

    def close(self):
        if self.future is not None and not self.future.done(): messagebox.showinfo('Processing','Close after the active processing run finishes.'); return
        self.executor.shutdown(wait=False); self.root.destroy()

def launch():
    root=tk.Tk(); PanoramaApp(root); root.mainloop()
