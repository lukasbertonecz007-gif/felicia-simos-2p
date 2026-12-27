using System;
using System.IO;
using System.IO.Compression;
using System.Text;
using System.Windows.Forms;
using System.Reflection;
using System.Drawing;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Security.Cryptography;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

[assembly: AssemblyTitle("Simos 2P Map Editor")]
[assembly: AssemblyProduct("Simos 2P Map Editor")]
[assembly: AssemblyVersion("1.1.0.0")]

static class Boot {
    public static string Home=AppDomain.CurrentDomain.BaseDirectory;
    public static readonly string Cache=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Simos2PMapEditor");
    public static byte[] Blob(string id){
        using(var s=typeof(Boot).Assembly.GetManifestResourceStream(id)){
            if(s==null)throw new IOException("Chybí "+id);
            using(var t=new MemoryStream()){s.CopyTo(t);return t.ToArray();}
        }
    }
    public static string Text(string id)=>Encoding.UTF8.GetString(Blob(id));
    public static string Hash(byte[] bytes){
        using(var alg=SHA256.Create())return BitConverter.ToString(alg.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
    }
    public static string Loader(){
        var bytes=Blob("loader");
        var dir=Path.Combine(Cache,"native",Hash(bytes).Substring(0,20));
        Directory.CreateDirectory(dir);
        string file=Path.Combine(dir,"WebView2Loader.dll");
        if(!File.Exists(file)){
            var tmp=Path.Combine(dir,Guid.NewGuid().ToString("N")+".tmp");
            File.WriteAllBytes(tmp,bytes);
            try{File.Move(tmp,file);}catch(IOException){if(!File.Exists(file))throw;}
            finally{if(File.Exists(tmp))File.Delete(tmp);}
        }
        if(!File.ReadAllBytes(file).SequenceEqual(bytes))throw new IOException("Neshoda knihovny WebView2Loader.");
        return dir;
    }
    [STAThread] static void Main(string[] args){
        AppDomain.CurrentDomain.AssemblyResolve+=(s,e)=>{
            var id=new AssemblyName(e.Name).Name;
            if(id=="Microsoft.Web.WebView2.Core"||id=="Microsoft.Web.WebView2.WinForms")return Assembly.Load(Blob(id));
            return null;
        };
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        try{Launch(args);}catch(Exception ex){MessageBox.Show(ex.Message,"Simos 2P");Environment.ExitCode=1;}
    }
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static void Launch(string[] args){Application.Run(new EditorForm(args));}
}

sealed class EditorForm: Form {
    readonly JavaScriptSerializer json=new JavaScriptSerializer{ MaxJsonLength=48*1024*1024, RecursionLimit=30 };
    readonly WebView2 web=new WebView2();
    readonly Dictionary<string,byte[]> library;
    readonly bool[] free=new bool[131072];
    readonly string smoke, first, lastZip;
    string pendingPath, pendingHash, localHash;
    string LocalLink => Path.Combine(smoke??Boot.Cache,"local-reference.json");
    CoreWebView2 core;
    bool dirty,closing;
    const int CrcPos=0x125EA;
    const string title="Simos 2P Map Editor 1.1";
    public EditorForm(string[] args){
        var res=json.Deserialize<Dictionary<string,string>>(Boot.Text("refs"));
        library=res.ToDictionary(p=>p.Key,p=>Convert.FromBase64String(p.Value));
        foreach(string line in Boot.Text("ranges").Trim().Split('\n')){
            var q=line.Trim().Split(',').Select(int.Parse).ToArray();
            if(q[0]<0x10c28||q[1]>CrcPos||q[1]<=q[0])throw new Exception("Neplatný katalog.");
            for(int i=q[0];i<q[1];i++)free[i]=true;
        }
        free[CrcPos]=free[CrcPos+1]=true;
        foreach(var b in library.Values)if(Crc(b)!=BitConverter.ToUInt16(b,CrcPos))throw new IOException("CRC reference nesouhlasí.");
        if(args.Length==2&&args[0]=="--smoke"){
            if(!System.Text.RegularExpressions.Regex.IsMatch(args[1],@"^[a-zA-Z0-9_-]{1,60}$"))throw new ArgumentException();
            smoke=Path.Combine(Path.GetTempPath(),"Simos2P-QA-"+args[1]);
            if(Directory.Exists(smoke))throw new IOException("Vyber jiné označení testu.");
            Directory.CreateDirectory(smoke);
        }else if(args.Length==1&&File.Exists(args[0]))first=Path.GetFullPath(args[0]);
        string dir=Path.Combine(Boot.Home,@"..\09_Diagnostika_C3\Zaznamy\Rozbor_20261221_075048");
        if(Directory.Exists(dir))lastZip=Directory.GetFiles(dir,"Felicia_20261221_075048_399655.zip").FirstOrDefault();
        Text=title;
        Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor=Color.FromArgb(13,20,30);
        AutoScaleMode=AutoScaleMode.None;
        var wa=Screen.PrimaryScreen.WorkingArea;
        Size=new Size(Math.Min(1580,wa.Width-48),Math.Min(984,wa.Height-52));
        if(smoke!=null)ClientSize=new Size(1440,860);
        else if(wa.Width<=1450||wa.Height<=850)WindowState=FormWindowState.Maximized;
        MinimumSize=new Size(360,480);
        StartPosition=FormStartPosition.CenterScreen;
        web.Dock=DockStyle.Fill;
        web.DefaultBackgroundColor=BackColor;
        Controls.Add(web);
        Shown+=async (sender,e)=>await Init();
        FormClosing+=(sender,e)=>{
            if(dirty&&smoke==null&&!closing&&MessageBox.Show(this,"Zavřít bez uložení rozpracovaných změn?",title,MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)e.Cancel=true;
        };
    }
    void Fatal(Exception err){
        if(smoke!=null)File.WriteAllText(Path.Combine(smoke,"error.txt"),err.ToString());
        else MessageBox.Show(this,err.Message+"\r\nPro zobrazení je potřeba Microsoft Edge WebView2 Runtime.",title);
        Environment.ExitCode=2;closing=true;Close();
    }
    async Task Init(){
        try{
            CoreWebView2Environment.SetLoaderDllFolderPath(Boot.Loader());
            string profile=smoke==null?Path.Combine(Boot.Cache,"WebView"):Path.Combine(smoke,"WebView");
            var env=await CoreWebView2Environment.CreateAsync(null,profile);
            await web.EnsureCoreWebView2Async(env);
            core=web.CoreWebView2;
            core.Settings.AreDefaultContextMenusEnabled=false;
            core.Settings.AreDevToolsEnabled=false;
            core.Settings.AreHostObjectsAllowed=false;
            core.Settings.AreBrowserAcceleratorKeysEnabled=false;
            core.Settings.IsStatusBarEnabled=false;
            core.Settings.IsZoomControlEnabled=false;
            core.PermissionRequested+=(s,e)=>e.State=CoreWebView2PermissionState.Deny;
            bool initial=true;
            core.NavigationStarting+=(s,e)=>{
                if(!initial||(e.Uri!="about:blank"&&!e.Uri.StartsWith("data:text/html",StringComparison.OrdinalIgnoreCase)))e.Cancel=true;
                initial=false;
            };
            core.NewWindowRequested+=(s,e)=>e.Handled=true;
            core.DownloadStarting+=(s,e)=>e.Cancel=true;
            web.AllowExternalDrop=false;
            core.WebMessageReceived+=Message;
            core.NavigateToString(Boot.Text("app"));
        }catch(Exception e){Fatal(e);}
    }
    void Send(object o){if(!IsDisposed)core.PostWebMessageAsJson(json.Serialize(o));}
    static ushort Crc(byte[] b){
        int sum=b[0x10044]+256*b[0x10045];
        for(int p=0x10000;p<CrcPos;p++){
            int x=b[p];
            for(int i=0;i<8;i++){bool bit=((sum^x)&1)!=0;sum>>=1;if(bit)sum^=0xA001;x>>=1;}
        }
        return (ushort)sum;
    }
    void Verify(byte[] b){
        if(b.Length!=131072||Crc(b)!=BitConverter.ToUInt16(b,CrcPos))throw new IOException("Délka nebo CRC nesouhlasí.");
        foreach(string k in new[]{"7014","7016","50.TUN"}){
            var r=library[k];int i=0;
            while(i<b.Length&&(free[i]||r[i]==b[i]))i++;
            if(i==b.Length)return;
        }
        throw new IOException("Neznámé změny mimo kalibrační tabulky.");
    }
    static byte[] Small(string path,int max){
        using(var f=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read)){
            if(f.Length>max)throw new IOException("Soubor je příliš velký.");
            using(var r=new BinaryReader(f))return r.ReadBytes((int)f.Length);
        }
    }
    static byte[] Unpack(ZipArchiveEntry e,int max){
        if(e.Length>max)throw new IOException("Záznam je příliš dlouhý.");
        using(var stream=e.Open())using(var rdr=new BinaryReader(stream)){
            byte[] b=rdr.ReadBytes((int)e.Length);
            if(b.Length!=e.Length||stream.ReadByte()!=-1)throw new IOException("Neúplný archiv.");
            return b;
        }
    }
    string Trip(string file){
        const int max=16000000;
        if(!file.EndsWith(".zip",StringComparison.OrdinalIgnoreCase))return Encoding.UTF8.GetString(Small(file,max));
        if(new FileInfo(file).Length>128000000)throw new IOException("Archiv překročil 128 MB.");
        using(var z=ZipFile.OpenRead(file)){
            if(z.Entries.Count>2000)throw new IOException("V archivu je příliš mnoho souborů.");
            var names=new[]{"prubeh.csv","casovani_018.csv","mereni.csv","porovnani_jizdy.csv"};
            foreach(string n in names){
                var entries=z.Entries.Where(x=>x.Name.ToLowerInvariant()==n).ToList();
                if(entries.Count==0)continue;
                if(entries.Count>1)throw new IOException("V archivu je více záznamů. Vyber jeden samostatný soubor CSV.");
                var entry=entries[0];var data=Unpack(entry,max);
                var hash=z.GetEntry("sha256.json");
                if(hash!=null){
                    var expected=json.Deserialize<Dictionary<string,string>>(Encoding.UTF8.GetString(Unpack(hash,200000)).TrimStart('\uFEFF'));
                    if(!expected.ContainsKey(entry.FullName)||!string.Equals(expected[entry.FullName],Boot.Hash(data),StringComparison.OrdinalIgnoreCase))throw new IOException("Kontrolní otisk jízdy nesouhlasí.");
                }
                return Encoding.UTF8.GetString(data);
            }
            throw new IOException("V ZIPu chybí prubeh.csv nebo měření FeliciaDiag.");
        }
    }
    // This file is a user setting, never an embedded application resource.
    byte[] ReadReference(string path,string digest=null){
        if(!Path.IsPathRooted(path)||path.StartsWith(@"\\")||new DriveInfo(Path.GetPathRoot(path)).DriveType==DriveType.Network)
            throw new IOException("Pro místní referenci zvol soubor na místním disku.");
        var b=Small(path,131072);
        if(b.Length!=131072||Crc(b)!=BitConverter.ToUInt16(b,CrcPos))
            throw new IOException("Neshoda délky nebo CRC místní reference.");
        if(digest!=null&&Boot.Hash(b)!=digest)throw new IOException("Obsah místního souboru se změnil. Zvol jej znovu.");
        return b;
    }
    void RestoreReference(){
        localHash=null;
        if(!File.Exists(LocalLink))return;
        try{
            var link=json.Deserialize<Dictionary<string,string>>(Encoding.UTF8.GetString(Small(LocalLink,16384)).TrimStart('\uFEFF'));
            if(string.IsNullOrEmpty(link["sha256"]))throw new IOException();
            var bytes=ReadReference(link["path"],link["sha256"]);
            localHash=Boot.Hash(bytes);
            Send(new{op="pinned",name=link["name"],bytes=Convert.ToBase64String(bytes)});
        }catch{Send(new{op="pinUnavailable"});}
    }
    void OfferReference(string path){
        pendingPath=pendingHash=null;
        var bytes=ReadReference(path);
        pendingPath=path;pendingHash=Boot.Hash(bytes);
        Send(new{op="inspectPin",name=Path.GetFileNameWithoutExtension(path),bytes=Convert.ToBase64String(bytes)});
    }
    void Pin(string name){
        if(pendingPath==null||pendingHash==null)throw new InvalidOperationException("Nejdřív vyber soubor.");
        name=name.Trim();
        if(name.Length==0||name.Length>32||name.Any(char.IsControl))throw new IOException("Název musí mít 1 až 32 znaků.");
        ReadReference(pendingPath,pendingHash);
        var record=json.Serialize(new{path=pendingPath,name,sha256=pendingHash});
        string tmp=LocalLink+"."+Guid.NewGuid().ToString("N")+".tmp";
        try{
            NewFile(tmp,Encoding.UTF8.GetBytes(record));
            if(File.Exists(LocalLink))File.Replace(tmp,LocalLink,null);else File.Move(tmp,LocalLink);
        }finally{if(File.Exists(tmp))File.Delete(tmp);}
        pendingPath=pendingHash=null;
        RestoreReference();
    }
    void LoadFile(string path,string kind){
        var name=Path.GetFileName(path);
        if(kind=="trip"){Send(new {op="trip",name,text=Trip(path)});return;}
        var data=Small(path,4*1024*1024);
        if(localHash!=null&&Boot.Hash(data)==localHash){
            Send(new{op="usePinned",asMain=kind=="open"});return;
        }
        string history=null;
        if(kind=="open"&&File.Exists(path+".history.json")){
            try{
                history=Encoding.UTF8.GetString(Small(path+".history.json",8000000));
                if(json.Deserialize<Dictionary<string,object>>(history)["sha256"].ToString()!=Boot.Hash(data))history="invalid";
            }catch{history="invalid";}
        }
        Send(new {op=kind,name,bytes=Convert.ToBase64String(data),history});
    }
    string Choose(bool trip){
        using(var d=new OpenFileDialog()){
            d.Title=trip?"Otevřít záznam z FeliciaDiag":"Otevřít obraz Simos 2P";
            d.Filter=trip?"Jízda FeliciaDiag|*.zip;*.csv|Všechny soubory|*.*":"Simos 2P|*.bin;*.tun;*.4326;*.ori;*.rom|Všechny soubory|*.*";
            d.RestoreDirectory=true;
            return d.ShowDialog(this)==DialogResult.OK?d.FileName:null;
        }
    }
    static void NewFile(string path,byte[] bytes){
        using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None)){f.Write(bytes,0,bytes.Length);f.Flush(true);}
        if(!File.ReadAllBytes(path).SequenceEqual(bytes))throw new IOException("Chyba při zpětné kontrole souboru.");
    }
    void Save(Dictionary<string,object> msg,bool xdf){
        string ext=xdf?"xdf":"bin";
        byte[] bytes=xdf?Encoding.ASCII.GetBytes((string)msg["text"]):Convert.FromBase64String((string)msg["bytes"]);
        if(!xdf)Verify(bytes);
        string path;
        if(smoke!=null)path=Path.Combine(smoke,"kontrola."+ext);
        else using(var d=new SaveFileDialog()){
            d.Title=xdf?"Export definice TunerPro":"Uložit novou kopii s CRC a historií";
            d.DefaultExt=ext;d.FileName=Path.GetFileName((string)msg["name"])+"."+ext;
            d.Filter=xdf?"TunerPro XDF|*.xdf":"Obraz EPROM|*.bin";d.OverwritePrompt=false;d.RestoreDirectory=true;
            if(d.ShowDialog(this)!=DialogResult.OK){Send(new{op="cancel"});return;}
            path=d.FileName;
        }
        if(!path.EndsWith("."+ext,StringComparison.OrdinalIgnoreCase))throw new IOException("Použij příponu ."+ext);
        string side=path+".history.json";
        if(File.Exists(path)||(!xdf&&File.Exists(side)))throw new IOException("Soubor už existuje. Zvol nový název, původní data se nepřepisují.");
        string sha=Boot.Hash(bytes);
        byte[] meta=null;
        if(!xdf){
            var log=json.Deserialize<Dictionary<string,object>>((string)msg["history"]);
            log["sha256"]=sha;meta=Encoding.UTF8.GetBytes(json.Serialize(log));
            if(meta.Length>8000000)throw new IOException("Příliš velká historie. Vrať poslední změnu.");
        }
        NewFile(path,bytes);
        if(!xdf){
            try{NewFile(side,meta);}catch(Exception ex){throw new IOException("BIN byl uložen. Zápis historie se nezdařil. "+ex.Message);}
        }
        Send(new {op=xdf?"exported":"saved",name=Path.GetFileName(path),sha});
    }
    async void Message(object sender,CoreWebView2WebMessageReceivedEventArgs ev){
        try{
            var m=json.Deserialize<Dictionary<string,object>>(ev.WebMessageAsJson);
            var op=(string)m["op"];
            switch(op){
                case "ready":
                    core.PostWebMessageAsJson("{\"op\":\"start\",\"demo\":"+(lastZip!=null?"true":"false")+",\"qa\":"+(smoke!=null?"true":"false")+",\"refs\":"+Boot.Text("refs")+"}");
                    if(smoke==null)RestoreReference();
                    if(first!=null)LoadFile(first,"open");
                    break;
                case "pickPin":
                    if(smoke!=null)break;
                    string selected=Choose(false);
                    if(selected!=null)OfferReference(selected);
                    break;
                case "pin":Pin((string)m["name"]);break;
                case "unpin":
                    if(File.Exists(LocalLink))File.Delete(LocalLink);
                    localHash=pendingHash=pendingPath=null;
                    Send(new{op="unpinned"});break;
                case "dirty":dirty=(bool)m["value"];Text=title+(dirty?"  •":"");break;
                case "open":case "compare":case "trip":
                    if(smoke!=null)break;
                    string path=Choose(op=="trip");if(path!=null)LoadFile(path,op);break;
                case "personal":if(lastZip!=null)LoadFile(lastZip,"trip");break;
                case "save":case "xdf":Save(m,op=="xdf");break;
                case "copy":Clipboard.SetText((string)m["text"]);break;
                case "paste":Send(new {op="paste",text=Clipboard.GetText()});break;
                case "qa":
                    if(smoke==null)break;
                    var stage=(string)m["stage"];
                    if(stage=="testPin"){
                        string fixture=Path.Combine(smoke,"reference.bin");
                        NewFile(fixture,library["V3"]);
                        OfferReference(fixture);break;
                    }
                    if(stage=="testRestore"){RestoreReference();break;}
                    if(stage=="testMissing"){
                        File.Move(Path.Combine(smoke,"reference.bin"),Path.Combine(smoke,"moved.bin"));
                        RestoreReference();break;
                    }
                    if(stage=="reload"){LoadFile(Path.Combine(smoke,"kontrola.bin"),"open");break;}
                    if(stage=="end"||stage=="fail"){
                        File.WriteAllText(Path.Combine(smoke,stage+".txt"),(string)m["info"]);
                        Environment.ExitCode=stage=="fail"?2:0;closing=true;Close();break;
                    }
                    if(!System.Text.RegularExpressions.Regex.IsMatch(stage,"^[a-zA-Z0-9_-]+$"))throw new Exception();
                    ClientSize=new Size((int)m["w"],(int)m["h"]);
                    await Task.Delay(320);
                    using(var f=File.Create(Path.Combine(smoke,stage+".png")))await core.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
                    Send(new{op="shot",stage});break;
            }
        }catch(Exception e){if(smoke!=null){Fatal(e);return;}Send(new{op="error",text=e.Message});}
    }
}
