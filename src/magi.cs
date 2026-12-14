using System;
using System.Text;
using System.Drawing;
using System.Windows.Forms;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using System.Net.NetworkInformation;
using System.Diagnostics;
using System.Web.Script.Serialization;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;
using Timer = System.Windows.Forms.Timer;
class Entry {
    public static string root=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"MAGI Control Centre"
#if QA
    +" QA"
#endif
    );
    public static string adminPreference=Path.Combine(root,"ask-for-admin.flag");
    public static bool IsAdmin(){
        using(var identity=System.Security.Principal.WindowsIdentity.GetCurrent())
            return new System.Security.Principal.WindowsPrincipal(identity).IsInRole(System.Security.Principal.WindowsBuiltInRole.Administrator);
    }
    public static bool RequestAdmin(){
        try{
            using(var child=Process.Start(new ProcessStartInfo(Application.ExecutablePath,"--admin-restart"){UseShellExecute=true,Verb="runas"}))
                return child!=null;
        }catch(System.ComponentModel.Win32Exception){return false;}
    }
    public static string libs=Path.Combine(root,"1.0.4370.26");
    public static byte[] Asset(string name){using(var s=Assembly.GetExecutingAssembly().GetManifestResourceStream(name)) using(var ms=new MemoryStream()){s.CopyTo(ms);return ms.ToArray();}}
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr v);
    [STAThread] static void Main(){
        SetProcessDpiAwarenessContext((IntPtr)(-4)); Application.EnableVisualStyles();
        try{
            using(var only=new System.Threading.Mutex(false,@"Local\"+Path.GetFileName(root)+Environment.UserName)){
                bool restart=Array.IndexOf(Environment.GetCommandLineArgs(),"--admin-restart")>=0;
                bool owned;try{owned=only.WaitOne(restart?15000:0);}catch(System.Threading.AbandonedMutexException){owned=true;}
                if(!owned){foreach(var p in Process.GetProcessesByName(Process.GetCurrentProcess().ProcessName)) if(p.MainWindowHandle!=IntPtr.Zero){if(IsIconic(p.MainWindowHandle)) ShowWindow(p.MainWindowHandle,9);SetForegroundWindow(p.MainWindowHandle);}return;}
#if !QA
                // The child waits for this instance to return and release the mutex.
                // Declining the Windows prompt opens a normal session without retrying.
                if(!restart&&!IsAdmin()&&File.Exists(adminPreference)&&RequestAdmin())return;
#endif
                Directory.CreateDirectory(libs);
                foreach(string dll in new[]{"Microsoft.Web.WebView2.Core.dll","Microsoft.Web.WebView2.WinForms.dll","WebView2Loader.dll","LICENSE.txt","NOTICE.txt","Shippori-OFL.txt","dm-sans-OFL.txt","newsreader-OFL.txt"}){
                    var bytes=Asset(dll);var dest=Path.Combine(libs,dll);
                    if(!File.Exists(dest)||!System.Linq.Enumerable.SequenceEqual(bytes,File.ReadAllBytes(dest))) File.WriteAllBytes(dest,bytes);
                }
                AppDomain.CurrentDomain.AssemblyResolve+=(s,e)=>{var name=new AssemblyName(e.Name).Name;return name=="Microsoft.Web.WebView2.Core"||name=="Microsoft.Web.WebView2.WinForms"?Assembly.LoadFrom(Path.Combine(libs,name+".dll")):null;};
                Run();
            }
        }catch(Exception ex){MessageBox.Show(ex.ToString(),"MAGI startup");}
    }
    [DllImport("user32.dll")]static extern bool ShowWindow(IntPtr hwnd,int cmd);
    [DllImport("user32.dll")]static extern bool IsIconic(IntPtr hwnd);
    [DllImport("user32.dll")]static extern bool SetForegroundWindow(IntPtr hwnd);
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    static void Run(){Application.Run(new PanelWindow());}
}
partial class PanelWindow : Form{
    static readonly bool elevated=Entry.IsAdmin();
    WebView2 web=new WebView2();
    Timer pulse=new Timer{Interval=1500},writeDelay=new Timer{Interval=220};
    string path=Path.Combine(Entry.root,"console.json");
    JavaScriptSerializer json=new JavaScriptSerializer();
    Rectangle restored;
    bool large,full; double dpiScale;
    string[] apps=new string[6];
    string state="{}";
    [DllImport("user32.dll")]static extern bool FlashWindow(IntPtr hwnd,bool invert);
    [DllImport("user32.dll")]static extern bool ReleaseCapture();
    [DllImport("user32.dll")]static extern IntPtr SendMessage(IntPtr h,int msg,IntPtr w,IntPtr l);
    public PanelWindow(){
        Text="MAGI  |  Control Centre";Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor=Color.FromArgb(12,10,10);FormBorderStyle=FormBorderStyle.None;
        StartPosition=FormStartPosition.Manual;
        var r=Screen.PrimaryScreen.WorkingArea;
        double scale;using(var g=Graphics.FromHwnd(IntPtr.Zero))scale=g.DpiX/96.0;
        dpiScale=scale;int w=Math.Min((int)(1350*scale),r.Width-52),h=Math.Min((int)(860*scale),r.Height-50);
        MinimumSize=new Size(Math.Min(r.Width,(int)(860*scale)),Math.Min(r.Height,(int)(580*scale)));
        restored=Bounds=new Rectangle(r.Left+(r.Width-w)/2,r.Top+(r.Height-h)/2,w,h);
        if(w/scale<1180||h/scale<780){large=true;Bounds=r;}
        web.DefaultBackgroundColor=Color.FromArgb(0,0,0,0);web.Dock=DockStyle.Fill;web.AllowExternalDrop=false;Controls.Add(web);
        InitialiseGlass();Shown+=Init;
        writeDelay.Tick+=(s,e)=>{try{Save();}catch(Exception ex){Send(new{error=ex.Message,writeError=true});}};
        FormClosing+=(s,e)=>{if(writeDelay.Enabled)try{Save();}catch(Exception ex){e.Cancel=MessageBox.Show("Unable to save. Close without saving?"+Environment.NewLine+ex.Message,"MAGI",MessageBoxButtons.YesNo)==DialogResult.No;}};
        FormClosed+=(s,e)=>{pulse.Stop();StopRei();StopEngine();};
    }
    protected override CreateParams CreateParams{get{var p=base.CreateParams;p.Style|=0x20000;return p;}}
    void Arrange(bool toggleFull){
        if(docked){DockPanel();return;}if(!full&&!large)restored=Bounds;
        if(toggleFull)full=!full;else if(full)full=false;else large=!large;
        var screen=Screen.FromControl(this);
        Bounds=full?screen.Bounds:large?screen.WorkingArea:restored;
        Send(new{mode=full?"full":large?"max":"window"});
    }
    async void Init(object sender,EventArgs args){
        try{
            CoreWebView2Environment.SetLoaderDllFolderPath(Entry.libs);
            var env=await CoreWebView2Environment.CreateAsync(null,Path.Combine(Entry.root,"WebView"));
            await web.EnsureCoreWebView2Async(env);
            var c=web.CoreWebView2;
            c.Settings.AreDevToolsEnabled=false;c.Settings.AreDefaultContextMenusEnabled=false;c.Settings.IsStatusBarEnabled=false;
            c.Settings.AreBrowserAcceleratorKeysEnabled=false;c.Settings.IsNonClientRegionSupportEnabled=true;
            c.Settings.IsZoomControlEnabled=false;c.Settings.IsPinchZoomEnabled=false;c.Settings.IsGeneralAutofillEnabled=false;
            c.NewWindowRequested+=(s,e)=>e.Handled=true;
            c.NavigationStarting+=(s,e)=>{if(e.Uri!="about:blank"&&!e.Uri.StartsWith("data:text/html"))e.Cancel=true;};
            c.WebMessageReceived+=MessageFromPage;
            foreach(var name in new[]{"dm-sans-normal.woff2","newsreader-normal.woff2","newsreader-italic.woff2"}){
                var uri="https://magi.invalid/"+name;
                c.AddWebResourceRequestedFilter(uri,CoreWebView2WebResourceContext.Font);
                c.WebResourceRequested+=(s,e)=>{
                    if(e.Request.Uri==uri)e.Response=env.CreateWebResourceResponse(new MemoryStream(Entry.Asset(name)),200,"OK","Content-Type: font/woff2\r\nAccess-Control-Allow-Origin: *");
                };
            }
            c.AddWebResourceRequestedFilter("https://magi.invalid/mincho.ttf",CoreWebView2WebResourceContext.Font);
            c.WebResourceRequested+=(s,e)=>{if(e.Request.Uri=="https://magi.invalid/mincho.ttf")e.Response=env.CreateWebResourceResponse(new MemoryStream(Entry.Asset("mincho")),200,"OK","Content-Type: font/ttf\r\nAccess-Control-Allow-Origin: *");};
            c.AddWebResourceRequestedFilter("https://magi.invalid/sunset.png",CoreWebView2WebResourceContext.Image);
            c.WebResourceRequested+=(s,e)=>{if(e.Request.Uri=="https://magi.invalid/sunset.png")e.Response=env.CreateWebResourceResponse(new MemoryStream(Entry.Asset("sunset")),200,"OK","Content-Type: image/png\r\nCache-Control: no-store");};
#if !QA
            var old=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"MAGI Command Centre","console.json");
            var hub=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"MAGI Hub","console.json");
            if(File.Exists(hub))old=hub;
            if(!File.Exists(path)&&File.Exists(old))File.Copy(old,path);
#endif
            if(File.Exists(path)){
                var saved=json.Deserialize<Snapshot>(File.ReadAllText(path));
                if(saved.apps!=null&&saved.apps.Length==6)apps=saved.apps;
                state=saved.state??"{}";
            }
            var m=new Meter();
            pulse.Tick+=(s,e)=>{try{Send(m.Read());}catch{}};
            c.NavigationCompleted+=(s,e)=>{
                Send(new{load=state,admin=elevated,askAdmin=File.Exists(Entry.adminPreference),user=Environment.UserName,links=Names(),mode=large?"max":"window",machine=Environment.MachineName,cores=Environment.ProcessorCount});
                Send(m.Read());pulse.Start();FileFolders();StartEngine();StartRei();
#if QA
                Test();
#endif
            };
            c.NavigateToString(Encoding.UTF8.GetString(Entry.Asset("screen")));
        }catch(Exception ex){MessageBox.Show(ex.ToString(),"MAGI startup");Close();}
    }
    public class Snapshot{public string[] apps{get;set;} public string state{get;set;}}
    void Save(){
        writeDelay.Stop();
        File.WriteAllText(path+".new",json.Serialize(new Snapshot{apps=apps,state=state}));
        if(File.Exists(path))File.Replace(path+".new",path,path+".bak",true);
        else File.Move(path+".new",path);
        Send(new{saved=true});
    }
    string[] Names(){return Array.ConvertAll(apps,x=>String.IsNullOrEmpty(x)?null:Directory.Exists(x)?new DirectoryInfo(x).Name:Path.GetFileNameWithoutExtension(x));}
    void Send(object data){web.CoreWebView2.PostWebMessageAsJson(json.Serialize(data));}
    void Choose(int i,bool folder){
        string file;
        if(folder){using(var d=new FolderBrowserDialog()){d.Description="Choose a folder for this MAGI shortcut";if(d.ShowDialog(this)!=DialogResult.OK)return;file=d.SelectedPath;}}
        else{using(var d=new OpenFileDialog()){d.Filter="Applications and shortcuts|*.exe;*.lnk";d.DereferenceLinks=false;if(d.ShowDialog(this)!=DialogResult.OK)return;file=d.FileName;if(!new List<string>{".exe",".lnk"}.Contains(Path.GetExtension(file).ToLowerInvariant()))return;}}
        apps[i]=file;Save();Send(new{links=Names()});
    }
    void MessageFromPage(object sender,CoreWebView2WebMessageReceivedEventArgs e){
        try{
            var msg=e.TryGetWebMessageAsString();if(GlassCommand(msg)||AssistantCommand(msg)||Service(msg))return;
            if(msg.StartsWith("save ")){state=msg.Substring(5);writeDelay.Stop();writeDelay.Start();return;}
            switch(msg){
                case "close":Close();return;
#if !QA
                case "toggleAdminPrompt":
                    if(File.Exists(Entry.adminPreference))File.Delete(Entry.adminPreference);
                    else File.WriteAllText(Entry.adminPreference,"Ask Windows for administrator access at launch.");
                    Send(new{askAdmin=File.Exists(Entry.adminPreference)});
                    return;
                case "chooseProgram":
                    using(var dialog=new OpenFileDialog{Title="Choose a program to open",Filter="Windows programs|*.exe",CheckFileExists=true,DereferenceLinks=false,RestoreDirectory=true}){
                        if(dialog.ShowDialog(this)!=DialogResult.OK)return;
                        string program=Path.GetFullPath(dialog.FileName);
                        if(!String.Equals(Path.GetExtension(program),".exe",StringComparison.OrdinalIgnoreCase)||!File.Exists(program))return;
                        if(elevated&&MessageBox.Show(this,"Open this program as administrator?\n\n"+program,"Review program",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
                        Process.Start(new ProcessStartInfo(program){UseShellExecute=true,WorkingDirectory=Path.GetDirectoryName(program)});
                    }
                    return;
                case "admin":
                    if(elevated)return;
                    if(MessageBox.Show(this,"Restart MAGI as administrator? Its assistant and desktop controls will have elevated access until you close MAGI. Only approve if you trust this installation.","Administrator access",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
                    if(writeDelay.Enabled)Save();
                    if(Entry.RequestAdmin())Close();
                    else Send(new{error="Administrator access was not enabled."});
                    return;
                case "deviceManager":Process.Start(Path.Combine(Environment.SystemDirectory,"mmc.exe"),"devmgmt.msc");return;
                case "services":Process.Start(Path.Combine(Environment.SystemDirectory,"mmc.exe"),"services.msc");return;
                case "resourceMonitor":Process.Start(Path.Combine(Environment.SystemDirectory,"resmon.exe"));return;
#endif
                case "min":WindowState=FormWindowState.Minimized;return;
                case "max":Arrange(false);return;
                case "full":Arrange(true);return;
                case "resize":if(!large&&!full){ReleaseCapture();SendMessage(Handle,0x112,(IntPtr)0xf008,IntPtr.Zero);}return;
                case "finish":FlashWindow(Handle,true);return;
                case "data":Process.Start("explorer.exe","\""+Entry.root+"\"");return;
                case "taskmgr":Process.Start(Path.Combine(Environment.SystemDirectory,"Taskmgr.exe"));return;
            }
            var parts=msg.Split(' ');int i;
            if(parts.Length!=2||!int.TryParse(parts[1],out i)||i<0||i>=6)return;
            if(parts[0]=="app"||parts[0]=="folder"){Choose(i,parts[0]=="folder");return;}
            if(parts[0]=="default"){apps[i]=null;Save();Send(new{links=Names()});return;}
            if(parts[0]=="launch"){
                var dest=apps[i]??new[]{"explorer.exe","notepad.exe","calc.exe","ms-settings:",Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),"Downloads"),Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments)}[i];
                if(i<3&&apps[i]==null)dest=Path.Combine(i==0?Environment.GetFolderPath(Environment.SpecialFolder.Windows):Environment.SystemDirectory,dest);
                Process.Start(new ProcessStartInfo(dest){UseShellExecute=true});
            }
        }catch(Exception ex){Send(new{error=ex.Message});}
    }
#if QA
    async System.Threading.Tasks.Task CaptureScreen(string label){
        await System.Threading.Tasks.Task.Delay(550);
        using(var f=File.Create(Path.Combine(Application.StartupPath,label+".png")))await web.CoreWebView2.CapturePreviewAsync(CoreWebView2CapturePreviewImageFormat.Png,f);
    }
    async void Test(){
        try{
            await System.Threading.Tasks.Task.Delay(4200);
            File.WriteAllText("qa.log","");
            var c=web.CoreWebView2;
            var file=Path.Combine(Application.StartupPath,"qa.js");
            if(File.Exists(file)){
                int id=0;foreach(var line in File.ReadAllLines(file)){
                    if(line.StartsWith("?")){
                        var timeout=Stopwatch.StartNew();
                        while(await c.ExecuteScriptAsync(line.Substring(1))!="true"){
                            if(timeout.ElapsedMilliseconds>=12000)throw new TimeoutException("QA timed out waiting for "+line);
                            await System.Threading.Tasks.Task.Delay(150);
                        }
                    }
                    else if(line=="%glass")await CheckGlass();else if(line.StartsWith("!"))await System.Threading.Tasks.Task.Delay(int.Parse(line.Substring(1)));else if(line.StartsWith("#"))await CaptureScreen(line.Substring(1));
                    else if(line.StartsWith("@")){var a=line.Substring(1).Split(' ');Size=new Size(int.Parse(a[0]),int.Parse(a[1]));}
                    else{var v=await c.ExecuteScriptAsync(line);File.AppendAllText("qa.log",id+" "+v+"\n");await System.Threading.Tasks.Task.Delay(140);}
                    id++;
                }
            }
            Close();
        }catch(Exception ex){File.WriteAllText("error.log",ex.ToString());Close();}
    }
#endif
}
class Meter{
    [StructLayout(LayoutKind.Sequential)]struct Memory{public uint size,load;public ulong total,free,page,pfree,virt,vfree,ex;}
    [DllImport("kernel32.dll")]static extern bool GlobalMemoryStatusEx(ref Memory mem);
    [DllImport("kernel32.dll")]static extern bool GetSystemTimes(out long idle,out long kernel,out long user);
    [DllImport("kernel32.dll")] static extern ulong GetTickCount64();
    long lastI,lastT;double lastTime;
    Dictionary<string,long[]> last=new Dictionary<string,long[]>();
    DriveInfo drive=new DriveInfo(Path.GetPathRoot(Environment.SystemDirectory));
    public Meter(){Read();}
    public object Read(){
        long i,k,u;GetSystemTimes(out i,out k,out u);
        var cpu=k+u>lastT?Math.Min(100,Math.Max(0,100-(i-lastI)*100.0/(k+u-lastT))):0;lastI=i;lastT=k+u;
        Memory m=new Memory();m.size=(uint)Marshal.SizeOf(m);GlobalMemoryStatusEx(ref m);
        var time=GetTickCount64()/1000.0;double sec=Math.Max(.001,time-lastTime);lastTime=time;
        double rx=0,tx=0;var current=new Dictionary<string,long[]>();var connected=false;
        try{foreach(var n in NetworkInterface.GetAllNetworkInterfaces()){
            if(n.OperationalStatus!=OperationalStatus.Up||n.NetworkInterfaceType==NetworkInterfaceType.Loopback||n.NetworkInterfaceType==NetworkInterfaceType.Tunnel)continue;
            var st=n.GetIPStatistics();connected=true;
            long[] prev,a={st.BytesReceived,st.BytesSent};current[n.Id]=a;
            if(last.TryGetValue(n.Id,out prev)){rx+=Math.Max(0,a[0]-prev[0])/sec;tx+=Math.Max(0,a[1]-prev[1])/sec;}
        }}catch{}
        last=current;
        var power=SystemInformation.PowerStatus; return new{power=power.PowerLineStatus.ToString(),battery=power.BatteryLifePercent,charging=power.BatteryChargeStatus.ToString(),cpu=cpu,total=m.total,free=m.free,drive=drive.Name.Substring(0,2),disk=drive.TotalSize,space=drive.AvailableFreeSpace,rx=rx,tx=tx,up=time,connected=connected};
    }
}

