import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import *
from . import core, remote
STYLE="""
QWidget{background:#0b1220;color:#e5edf7;font-family:'DejaVu Sans';font-size:13px}
QFrame#side{background:#0e1929;border-right:1px solid #203047}
QFrame#panel{background:#111f32;border:1px solid #263b54;border-radius:12px}
QLabel#brand{font-size:21px;font-weight:800;color:#f5f8ff}
QLabel#title{font-size:26px;font-weight:800;color:#f5f8ff}
QLabel#muted{color:#8da2bc}
QLabel#metric{font-size:25px;font-weight:800;color:#f5f8ff}
QPushButton{background:#14243a;border:1px solid #2a405b;border-radius:8px;padding:10px 13px;font-weight:600}
QPushButton:hover{border-color:#20cabb;background:#1a3550}
QPushButton#primary{background:#00a99a;color:#041a1a;border:0;font-weight:800}
QPushButton#nav{background:transparent;border:0;text-align:left;padding:12px;color:#9db0c8}
QPushButton#nav:checked{background:#142c3d;color:#5de5d5;border-left:3px solid #20cabb}
QLineEdit{background:#101e30;border:1px solid #2a405b;border-radius:8px;padding:12px}
QTableWidget,QPlainTextEdit{background:#101b2b;border:1px solid #263b54;border-radius:9px;gridline-color:#203047}
QHeaderView::section{background:#17273c;color:#9db0c8;padding:9px;border:0}
"""
class Login(QWidget):
    def __init__(self,done):
        super().__init__(); self.done=done; self.setWindowTitle("ShadowVault | Secure Access"); self.setFixedSize(440,410)
        l=QVBoxLayout(self); l.setContentsMargins(38,30,38,30); l.addStretch()
        b=QLabel("◈ SHADOWVAULT"); b.setObjectName("brand"); b.setAlignment(Qt.AlignCenter); l.addWidget(b)
        s=QLabel("PRIVATE ENCRYPTED STORAGE"); s.setObjectName("muted"); s.setAlignment(Qt.AlignCenter); l.addWidget(s); l.addSpacing(25)
        first=not core.CONFIG.exists(); t=QLabel("Initialize your vault" if first else "Welcome back"); t.setObjectName("title"); t.setAlignment(Qt.AlignCenter); l.addWidget(t)
        self.p=QLineEdit(); self.p.setEchoMode(QLineEdit.Password); self.p.setPlaceholderText("Vault password"); l.addWidget(self.p)
        self.c=QLineEdit(); self.c.setEchoMode(QLineEdit.Password); self.c.setPlaceholderText("Confirm password"); self.c.setVisible(first); l.addWidget(self.c)
        btn=QPushButton("CREATE SECURE VAULT" if first else "UNLOCK VAULT"); btn.setObjectName("primary"); btn.clicked.connect(self.submit); l.addWidget(btn)
        foot=QLabel("AES-256-GCM  •  SCRYPT KEY DERIVATION"); foot.setObjectName("muted"); foot.setAlignment(Qt.AlignCenter); l.addWidget(foot); l.addStretch()
    def submit(self):
        try:
            if not core.CONFIG.exists():
                if self.p.text()!=self.c.text(): raise core.VaultError("Passwords do not match.")
                key=core.setup(self.p.text())
            else: key=core.unlock(self.p.text())
            self.done(key)
        except Exception as e: QMessageBox.warning(self,"Access denied",str(e))
class Window(QMainWindow):
    def __init__(self,key):
        super().__init__(); self.key=key; self.setWindowTitle("ShadowVault"); self.resize(1180,760); self.setMinimumSize(900,620)
        root=QWidget(); self.setCentralWidget(root); row=QHBoxLayout(root); row.setContentsMargins(0,0,0,0); row.setSpacing(0)
        side=QFrame(); side.setObjectName("side"); side.setFixedWidth(220); sl=QVBoxLayout(side); sl.setContentsMargins(18,24,18,18)
        brand=QLabel("◈ SHADOWVAULT"); brand.setObjectName("brand"); sl.addWidget(brand)
        sub=QLabel("SECURE FILE SYSTEM"); sub.setObjectName("muted"); sl.addWidget(sub); sl.addSpacing(30)
        self.stack=QStackedWidget(); self.nav=[]
        for name,i in [("⌂   Overview",0),("▤   Encrypted files",1),("◈   Security console",2),("≡   Audit log",3)]:
            b=QPushButton(name); b.setObjectName("nav"); b.setCheckable(True); b.clicked.connect(lambda _,n=i:self.go(n)); sl.addWidget(b); self.nav.append(b)
        sl.addStretch(); status=QLabel("●  VAULT UNLOCKED"); status.setStyleSheet("color:#45d7b6;font-weight:bold"); sl.addWidget(status)
        row.addWidget(side)
        body=QWidget(); bl=QVBoxLayout(body); bl.setContentsMargins(25,22,25,22)
        top=QHBoxLayout(); self.crumb=QLabel("OVERVIEW / SECURE STORAGE"); self.crumb.setObjectName("muted"); lock=QPushButton("Lock vault"); lock.clicked.connect(self.lock); top.addWidget(self.crumb); top.addStretch(); top.addWidget(lock); bl.addLayout(top)
        for page in [self.overview(),self.files_page(),self.console_page(),self.audit_page()]: self.stack.addWidget(page)
        bl.addWidget(self.stack,1); row.addWidget(body,1); self.go(0); self.refresh()
    def heading(self,title,desc):
        w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(0,8,0,0); t=QLabel(title); t.setObjectName("title"); l.addWidget(t); d=QLabel(desc); d.setObjectName("muted"); l.addWidget(d); return w,l
    def overview(self):
        w,l=self.heading("Vault overview","Your encrypted workspace at a glance.")
        grid=QGridLayout(); self.metrics=[]
        for i,(name,val,desc) in enumerate([("ENCRYPTED OBJECTS","0","Ciphertext stored locally"),("PROTECTED DATA","0 B","Original file size"),("ENCRYPTION","AES-256-GCM","Authenticated encryption"),("VAULT STATE","UNLOCKED","Local session")]):
            f=QFrame(); f.setObjectName("panel"); x=QVBoxLayout(f); a=QLabel(name); a.setObjectName("muted"); v=QLabel(val); v.setObjectName("metric"); d=QLabel(desc); d.setObjectName("muted"); x.addWidget(a); x.addWidget(v); x.addWidget(d); grid.addWidget(f,i//2,i%2); self.metrics.append(v)
        l.addLayout(grid); actions=QHBoxLayout(); up=QPushButton("＋  Encrypt & upload file"); up.setObjectName("primary"); up.clicked.connect(self.upload); files=QPushButton("Open encrypted files"); files.clicked.connect(lambda:self.go(1)); actions.addWidget(up); actions.addWidget(files); actions.addStretch(); l.addLayout(actions)
        box=QFrame(); box.setObjectName("panel"); bx=QVBoxLayout(box); h=QLabel("SECURITY POSTURE"); h.setObjectName("muted"); bx.addWidget(h)
        for line in ["✓  Encryption happens locally before storage","✓  AES-GCM detects ciphertext modification","✓  Salted scrypt derives the vault key","✓  Remote backup uses authenticated transfer; server stores encrypted objects only"]:
            z=QLabel(line); z.setObjectName("muted"); bx.addWidget(z)
        l.addWidget(box); l.addStretch(); return w
    def files_page(self):
        w,l=self.heading("Encrypted files","Objects stored in your local encrypted vault.")
        bar=QHBoxLayout()
        for label,fn,primary in [("＋ Encrypt & send",self.upload,True),("Fetch from server",self.fetch_remote,False),("Verify selected",self.verify_selected,False),("Decrypt & save",self.download,False),("Refresh",self.refresh,False)]:
            b=QPushButton(label); b.clicked.connect(fn)
            if primary:b.setObjectName("primary")
            bar.addWidget(b)
        bar.addStretch(); l.addLayout(bar)
        self.table=QTableWidget(0,4); self.table.setHorizontalHeaderLabels(["OBJECT ID","ORIGINAL NAME","SIZE","CREATED"]); self.table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeToContents); self.table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch); self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.setEditTriggers(QAbstractItemView.NoEditTriggers); l.addWidget(self.table,1)
        n=QLabel("The server stores encrypted objects. Verification and decryption happen on this device."); n.setObjectName("muted"); l.addWidget(n); return w
    def console_page(self):
        w,l=self.heading("Security console","Authenticated administrative tools for this unlocked session.")
        n=QLabel("Visible and access-controlled administrative console — not a covert backdoor."); n.setObjectName("muted"); l.addWidget(n)
        bar=QHBoxLayout()
        for label,fn in [("Vault status",self.status),("Verify all objects",self.verify_all),("Refresh",self.refresh)]:
            b=QPushButton(label); b.clicked.connect(fn); bar.addWidget(b)
        l.addLayout(bar); self.console=QPlainTextEdit(); self.console.setReadOnly(True); self.console.appendPlainText("[ACCESS] Authenticated console session opened."); l.addWidget(self.console,1); return w
    def audit_page(self):
        w,l=self.heading("Audit log","Recent local vault activity."); self.audit=QPlainTextEdit(); self.audit.setReadOnly(True); l.addWidget(self.audit,1)
        b=QPushButton("Refresh audit log"); b.clicked.connect(self.refresh); l.addWidget(b); return w
    def go(self,i):
        self.stack.setCurrentIndex(i)
        for j,b in enumerate(self.nav): b.setChecked(i==j)
        self.crumb.setText(["OVERVIEW / SECURE STORAGE","VAULT / ENCRYPTED OBJECTS","ADMIN / SECURITY CONSOLE","SYSTEM / AUDIT LOG"][i])
        if i==2 and hasattr(self,"console"): self.console.appendPlainText("[INFO] Security console opened.")
        if i==3 and hasattr(self,"audit"): self.audit.setPlainText("\n".join(core.audit_lines()))
    def selected(self):
        rows=self.table.selectionModel().selectedRows()
        if not rows: raise core.VaultError("Select an object first.")
        return self.table.item(rows[0].row(),0).text()
    def upload(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose a file to encrypt and back up")
        if not path:return
        try:
            oid=core.encrypt_file(path,self.key)
            result=remote.upload(oid)
            self.refresh()
            QMessageBox.information(self,"Backup complete",f"Encrypted locally and sent to backup server.\nObject ID: {oid}\nServer stored {result['bytes']:,} encrypted bytes.")
        except Exception as e: QMessageBox.critical(self,"Backup failed",str(e))
    def fetch_remote(self):
        try:
            objects=remote.list_objects()
            if not objects:
                QMessageBox.information(self,"Backup server","No encrypted objects are stored on the server yet.")
                return
            labels=[f"{x['id']}  ({x['size']:,} encrypted bytes)" for x in objects]
            choice,ok=QInputDialog.getItem(self,"Fetch encrypted backup","Choose an object to download:",labels,0,False)
            if not ok:return
            oid=choice.split()[0]
            size=remote.fetch(oid)
            self.refresh()
            QMessageBox.information(self,"Fetch complete",f"Downloaded {size:,} encrypted bytes.\nSelect the object and choose Verify selected, then Decrypt & save.")
        except Exception as e: QMessageBox.critical(self,"Fetch failed",str(e))
    def verify_selected(self):
        try: oid=self.selected(); core.verify(oid,self.key); QMessageBox.information(self,"Integrity check","PASS — authenticated integrity check succeeded."); self.console.appendPlainText("[VERIFY:PASS] "+oid)
        except Exception as e: QMessageBox.warning(self,"Verification failed",str(e))
    def download(self):
        try:
            oid=self.selected(); item=next(x for x in core.items() if x["id"]==oid); dest,_=QFileDialog.getSaveFileName(self,"Save decrypted file",item["name"])
            if dest: core.decrypt(oid,self.key,dest); QMessageBox.information(self,"Decrypted",f"Verified and saved to:\n{dest}")
        except Exception as e: QMessageBox.critical(self,"Decryption failed",str(e))
    def verify_all(self):
        good=0; bad=[]
        for x in core.items():
            try: core.verify(x["id"],self.key); good+=1
            except Exception as e: bad.append(x["id"]+": "+str(e))
        msg=f"Passed: {good}\nFailed: {len(bad)}"+(("\n"+"\n".join(bad[:6])) if bad else "")
        self.console.appendPlainText("[VERIFY ALL] "+msg.replace("\n"," | ")); QMessageBox.information(self,"Vault verification",msg)
    def status(self):
        xs=core.items(); self.console.appendPlainText(f"[STATUS] UNLOCKED | objects={len(xs)} | crypto=AES-256-GCM")
    def refresh(self):
        xs=core.items()
        if hasattr(self,"table"):
            self.table.setRowCount(len(xs))
            for r,x in enumerate(xs):
                for c,v in enumerate([x["id"],x["name"],f'{x["size"]:,} B',x["created"]]): self.table.setItem(r,c,QTableWidgetItem(str(v)))
        if hasattr(self,"metrics"):
            self.metrics[0].setText(str(len(xs))); total=sum(x["size"] for x in xs); self.metrics[1].setText(f"{total/1024:.1f} KB" if total<1048576 else f"{total/1048576:.2f} MB")
        if hasattr(self,"audit"): self.audit.setPlainText("\n".join(core.audit_lines()))
    def lock(self):
        self.key=b"\0"*len(self.key); self.close(); self.login=Login(lambda k:self.reopen(k)); self.login.show()
    def reopen(self,key):
        self.key=key; self.show(); self.refresh()
def launch():
    app=QApplication(sys.argv); app.setStyleSheet(STYLE)
    holder={}
    login=Login(lambda key: None)
    def opened(key):
        holder["window"]=Window(key); holder["window"].show(); login.close()
    login.done=opened; login.show()
    return app.exec()
