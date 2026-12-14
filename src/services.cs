using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using System.Threading.Tasks;
using System.Text;
using System.Security.Cryptography;

partial class PanelWindow{
    Process worker;
    string home=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
    string local=Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
    string[] folders;
    bool docked,priorLarge;
    System.Drawing.Rectangle prior;
    void DockPanel(){
        var r=Screen.FromControl(this).WorkingArea;
        if(!docked){
            if(full)Arrange(true);
            prior=Bounds; priorLarge=large;large=false;
            MinimumSize=new System.Drawing.Size(320,420);
            Bounds=new System.Drawing.Rectangle(r.Right-(int)(370*dpiScale),r.Top,(int)(370*dpiScale),r.Height);
        }else{
            large=priorLarge;
            MinimumSize=new System.Drawing.Size(Math.Min(r.Width,(int)(860*dpiScale)),Math.Min(r.Height,(int)(580*dpiScale)));
            Bounds=prior;
        }
        docked=!docked;TopMost=docked&&glass;Send(new{pinned=TopMost});
        Send(new{mode=docked?"side":large?"max":"window"});
    }
    void FileFolders(){
        folders=new[]{Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),Path.Combine(home,"Downloads"),Environment.GetFolderPath(Environment.SpecialFolder.MyPictures),Environment.GetFolderPath(Environment.SpecialFolder.MyMusic),Environment.GetFolderPath(Environment.SpecialFolder.MyVideos)}.Where(Directory.Exists).Distinct().ToArray();
        #if QA
        var testRoot=Path.Combine(Entry.root,"Fixture");
        Directory.CreateDirectory(testRoot);
        File.WriteAllText(Path.Combine(testRoot,"yellow.txt"),"air travel vacation hotel costs train tickets holiday receipts");
        File.WriteAllText(Path.Combine(testRoot,"green.txt"),"garden peas vegetables");
        var oldTemp=Path.Combine(testRoot,"old.tmp");
        File.WriteAllText(oldTemp,"sample");
        File.SetCreationTimeUtc(oldTemp,DateTime.UtcNow.AddDays(-10));
        File.SetLastWriteTimeUtc(oldTemp,DateTime.UtcNow.AddDays(-10));
        File.WriteAllText(Path.Combine(testRoot,"new.tmp"),"test");
        folders=new[]{testRoot};
#endif
        Send(new{defaults=folders});
    }
    void Pick(){
        using(var d=new FolderBrowserDialog()){
            d.Description="Choose a local folder to include in MAGI search";d.ShowNewFolderButton=false;
            if(d.ShowDialog(this)==DialogResult.OK)Send(new{folder=d.SelectedPath});
        }
    }
    static string ExtractEngine(){
        var hash=SHA256.Create();
        byte[] zip=Entry.Asset("model"),code=Entry.Asset("engine");
        var dest=Path.Combine(Entry.root,"Offline-"+BitConverter.ToString(hash.ComputeHash(zip),0,6).Replace("-",""));
        var marker=Path.Combine(dest,"installed");
        if(!File.Exists(marker)){
            Directory.CreateDirectory(dest);
            using(var archive=new ZipArchive(new MemoryStream(zip),ZipArchiveMode.Read)){
                foreach(var member in archive.Entries){
                    var f=Path.GetFullPath(Path.Combine(dest,member.FullName));
                    if(!f.StartsWith(dest+"\\",StringComparison.OrdinalIgnoreCase))throw new InvalidDataException();
                    Directory.CreateDirectory(Path.GetDirectoryName(f));member.ExtractToFile(f,true);
                }
            }
            File.WriteAllText(marker,"MiniLM-L6-v2");
        }
        var script=Path.Combine(dest,"engine.py");
        if(!File.Exists(script)||!File.ReadAllBytes(script).SequenceEqual(code))File.WriteAllBytes(script,code);
        return dest;
    }
    void ToPage(string line){
        if(IsDisposed||Disposing||!IsHandleCreated)return;
        try{BeginInvoke((Action)(()=>{if(!IsDisposed&&web.CoreWebView2!=null)web.CoreWebView2.PostWebMessageAsJson(line);}));}catch{}
    }
    async void StartEngine(){
        try{
            var dest=await Task.Run(()=>ExtractEngine());
            if(IsDisposed||Disposing)return;
            string py=Path.Combine(local,@"Programs\Python\Python312\python.exe");
            if(!File.Exists(py))py=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),"Python312","python.exe");
            worker=new Process{StartInfo=new ProcessStartInfo(py,"-B -I -S -X utf8 engine.py"){
                WorkingDirectory=dest,UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,StandardOutputEncoding=Encoding.UTF8}};
            worker.OutputDataReceived+=(s,e)=>{if(e.Data!=null)ToPage(e.Data);};
            worker.ErrorDataReceived+=(s,e)=>{
#if QA
                if(e.Data!=null)File.AppendAllText("python.log",e.Data+Environment.NewLine);
#endif
            };
            worker.EnableRaisingEvents=true;
            worker.Exited+=(s,e)=>ToPage("{\"offline\":true}");
            worker.Start();worker.BeginOutputReadLine();worker.BeginErrorReadLine();
            worker.PriorityClass=ProcessPriorityClass.BelowNormal;
            Send(new{engine=true});
        }catch{if(!IsDisposed)Send(new{offline=true});}
    }
    void StopEngine(){
        try{if(worker!=null&&!worker.HasExited){worker.StandardInput.Close();if(!worker.WaitForExit(260))worker.Kill();}}catch{}
    }
    class Bucket {
        public string name,root;
        public bool browser=false;
        public List<FileInfo> files=new List<FileInfo>();
    }
    List<Bucket> scan;
    bool busy,includeRecent;
    string roaming=Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
    bool SafeDir(string path){
        try{
            var fullPath=Path.GetFullPath(path);
            bool allowed=fullPath.StartsWith(local+"\\",StringComparison.OrdinalIgnoreCase)||
                (!String.IsNullOrEmpty(roaming)&&fullPath.StartsWith(roaming+"\\",StringComparison.OrdinalIgnoreCase));
            if(!allowed||new DriveInfo(Path.GetPathRoot(path)).DriveType!=DriveType.Fixed)return false;
            for(var info=new DirectoryInfo(path);info!=null;info=info.Parent){
                if(!info.Exists||(info.Attributes&FileAttributes.ReparsePoint)!=0)return false;
            }
            return true;
        }catch{return false;}
    }
    bool Eligible(Bucket b,FileInfo f){
        try{
            return f.Exists&&f.DirectoryName==b.root&&f.Length>0&&f.Length<500L*1024*1024&&
            (f.Attributes&(FileAttributes.ReparsePoint|FileAttributes.ReadOnly|FileAttributes.System|FileAttributes.Hidden|FileAttributes.Offline|FileAttributes.Directory))==0&&
            ((includeRecent&&b.browser)||(f.LastWriteTimeUtc<DateTime.UtcNow.AddDays(-7)&&f.CreationTimeUtc<DateTime.UtcNow.AddDays(-7)))&&
            (b.browser?System.Text.RegularExpressions.Regex.IsMatch(f.Name,@"^[0-9a-fA-F]{16}_[0-2]$"):f.Extension.ToLowerInvariant()==".tmp");
        }catch{return false;}
    }
    void CacheRoots(List<Bucket> result,string profile,string app){
        if(!SafeDir(profile))return;
        foreach(var sub in new[]{@"Cache\Cache_Data",@"Code Cache\js",@"Code Cache\wasm"}){
            var dir=Path.Combine(profile,sub);
            if(SafeDir(dir)&&!result.Any(b=>String.Equals(b.root,dir,StringComparison.OrdinalIgnoreCase)))
                result.Add(new Bucket{name=app,root=dir,browser=true});
        }
    }
    IEnumerable<string> Subfolders(string parent){
        try{return SafeDir(parent)?Directory.GetDirectories(parent):new string[0];}catch{return new string[0];}
    }
    void Profiles(List<Bucket> result,string parent,string name){
        foreach(string profile in Subfolders(parent)){
            var label=Path.GetFileName(profile);
            if(label=="Default"||System.Text.RegularExpressions.Regex.IsMatch(label,@"^Profile \d+$"))
                CacheRoots(result,profile,name);
        }
    }
    List<Bucket> InspectCache(){
        var result=new List<Bucket>();
#if QA
        result.Add(new Bucket{name="Temporary files",root=Path.Combine(Entry.root,"Fixture")});
        var testApp=Path.Combine(Entry.root,"Fixture","Example");
        foreach(var sub in new[]{@"Cache\Cache_Data",@"Code Cache\js","Cookies"}){
            var dir=Path.Combine(testApp,sub);
            Directory.CreateDirectory(dir);
            File.WriteAllText(Path.Combine(dir,"abc0123456789def_0"),"test");
            File.WriteAllText(Path.Combine(dir,"index"),"test");
        }
        CacheRoots(result,testApp,"Example");
#else
        result.Add(new Bucket{name="Temporary files",root=Path.Combine(local,"Temp")});
        foreach(var pair in new[]{new[]{"Chrome",@"Google\Chrome\User Data"},new[]{"Edge",@"Microsoft\Edge\User Data"},
            new[]{"Brave",@"BraveSoftware\Brave-Browser\User Data"},new[]{"Vivaldi",@"Vivaldi\User Data"},
            new[]{"Arc",@"Packages\TheBrowserCompany.Arc_ttt1ap7aakyb4\LocalCache\Local\Arc\User Data"}})
            Profiles(result,Path.Combine(local,pair[1]),pair[0]);
        var names=new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase){
            {"Code","Visual Studio Code"},{"discord","Discord"},{"discordptb","Discord PTB"},
            {"discordcanary","Discord Canary"},{"slack","Slack"},{"github desktop","GitHub Desktop"},
            {"notion","Notion"},{"spotify","Spotify"},{"obsidian","Obsidian"},{"teams","Teams"}};
        // Only inspect immediate application folders and known Chromium cache layouts.
        foreach(var parent in new[]{roaming,local}){
            if(String.IsNullOrEmpty(parent)||!Directory.Exists(parent))continue;
            string[] children;
            try{children=Directory.GetDirectories(parent);}catch{continue;}
            foreach(string app in children){
                var stem=Path.GetFileName(app);
                string title;if(!names.TryGetValue(stem,out title))title=stem;
                if(!Directory.Exists(Path.Combine(app,@"Cache\Cache_Data"))&&!Directory.Exists(Path.Combine(app,"Code Cache"))&&
                    !Directory.Exists(Path.Combine(app,"User Data")))continue;
                CacheRoots(result,app,title);
                Profiles(result,Path.Combine(app,"User Data"),title);
            }
        }
        foreach(var name in new[]{"Opera Stable","Opera GX Stable"})
            CacheRoots(result,Path.Combine(local,"Opera Software",name),name);
#endif
        foreach(var b in result){
            if(!SafeDir(b.root))continue;
            try{foreach(var f in new DirectoryInfo(b.root).EnumerateFiles())if(Eligible(b,f))b.files.Add(f);}catch{}
        }
        return result.Where(b=>b.files.Count>0).OrderByDescending(b=>b.files.Sum(f=>f.Length)).ToList();
    }
    async void ScanCache(){
        if(busy)return;busy=true;scan=null;Send(new{scanning=true});
        try{
            scan=await Task.Run(()=>InspectCache());
            if(!IsDisposed)Send(new{cache=scan.Select(b=>new{name=b.name,app=b.browser,path=b.root,count=b.files.Count,bytes=b.files.Sum(f=>f.Length)}).ToArray()});
        }catch{if(!IsDisposed)Send(new{cache=new int[0],error="Scan failed. Please try again."});}finally{busy=false;}
    }
    [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)]
    struct Op{public IntPtr owner;public uint func;public string from,to;public ushort flags;public bool aborted;public IntPtr mappings;public string title;}
    [DllImport("shell32.dll",CharSet=CharSet.Unicode)] static extern int SHFileOperation(ref Op op);
    List<string> CheckFiles(string ids){
        if(scan==null)return new List<string>();
        var selected=new List<string>();
        foreach(var id in ids.Split(',').Distinct()){
            int i;if(!Int32.TryParse(id,out i)||i<0||i>=scan.Count)continue;
            var b=scan[i];if(!SafeDir(b.root))continue;
            foreach(var old in b.files){
                try{
                    var f=new FileInfo(old.FullName);
                    if(Eligible(b,f)&&f.LastWriteTimeUtc==old.LastWriteTimeUtc&&f.Length==old.Length){
                        using(var check=File.Open(f.FullName,FileMode.Open,FileAccess.Read,FileShare.None)){}
                        selected.Add(f.FullName);
                    }
                }catch{}
            }
        }
#if QA
        // Tests only count the matches.
#endif
        return selected;
    }
    async void Recycle(string ids){
        if(busy||scan==null)return;
        busy=true;Send(new{checking=true});
        List<string> selected;
        try{selected=await Task.Run(()=>CheckFiles(ids));}
        catch{selected=new List<string>();}
        busy=false;if(IsDisposed)return;
        Send(new{checking=false});
#if QA
        Send(new{eligible=selected.Count});return;
#else
        if(selected.Count==0){Send(new{cleaned="These files have changed or are in use. Try scanning again."});ScanCache();return;}
        if(MessageBox.Show(this,"Move "+selected.Count+" files to the Recycle Bin? Close the selected apps first. Empty the bin to free the space.","Confirm cleanup",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes){Send(new{cleaned="Cleanup cancelled."});return;}
        busy=true;
        try{
            var op=new Op{owner=Handle,func=3,from=string.Join("\0",selected)+"\0\0",flags=0x40};
            int code=SHFileOperation(ref op);
            var moved=selected.Count(p=>!File.Exists(p));
            Send(new{cleaned=moved+" of "+selected.Count+" files removed."+(code!=0||op.aborted?" Some files were skipped.":"")});
        }finally{busy=false;ScanCache();}
#endif
    }
    async void Apps(){
        try{
            var list=await Task.Run(()=>{
                var use=new Dictionary<string,long>(StringComparer.OrdinalIgnoreCase);
                foreach(var p in Process.GetProcesses())using(p){
                    try{
                        if(p.Id<=4||p.SessionId==0)continue;
                        string name=p.ProcessName;long amt;
                        use.TryGetValue(name,out amt);use[name]=amt+p.WorkingSet64;
                    }catch{}
                }
                return use.OrderByDescending(a=>a.Value).Take(12).Select(a=>new{name=a.Key,bytes=a.Value}).ToArray();
            });
            if(!IsDisposed)Send(new{processes=list});
        }catch{}
    }
    bool Service(string msg){
        if(msg.StartsWith("worker ")){
            if(worker!=null&&!worker.HasExited)worker.StandardInput.BaseStream.WriteBytes(msg.Substring(7));
            return true;
        }
        if(msg.StartsWith("recycle ")){Recycle(msg.Substring(8));return true;}
        switch(msg){
            case "side":DockPanel();break;
            case "pin":if(docked||glass){TopMost=!TopMost;Send(new{pinned=TopMost});}break;
            case "folder":Pick();break;
            case "scan":case "scanAll":if(!busy){includeRecent=msg=="scanAll";ScanCache();}break;
            case "apps":Apps();break;
            case "bin":Process.Start("explorer.exe","shell:RecycleBinFolder");break;
            case "storage":case "startupapps":case "powersleep":case "appsfeatures":case "windowsupdate":case "storagesense":
                Process.Start("ms-settings:"+(msg=="storage"?"storagesense":msg));break;
            default:return false;
        }
        return true;
    }
}
static class PipeWrite {
    public static void WriteBytes(this Stream stream,string text){var b=Encoding.UTF8.GetBytes(text+"\n");stream.Write(b,0,b.Length);stream.Flush();}
}


