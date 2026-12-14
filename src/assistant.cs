using System;
using System.IO;
using System.IO.Compression;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Runtime.InteropServices;

partial class PanelWindow {
    Process rei;
    bool hud,wasPinned,preparing=false;
    Rectangle oldBounds;
    Size oldMinimum;
    int captureId;
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr handle,int command);

    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    bool wasMinimised;
    double userZoom=1;
    void ShowPill(){
        if(hud)return;
        wasMinimised=WindowState==FormWindowState.Minimized;
        web.ZoomFactor=1;
        oldBounds=WindowState==FormWindowState.Minimized?RestoreBounds:Bounds;
        oldMinimum=MinimumSize;wasPinned=TopMost;hud=true;
        var monitor=Screen.FromPoint(Cursor.Position).WorkingArea;
        int w=(int)(450*dpiScale),h=(int)(82*dpiScale);
        MinimumSize=Size.Empty;
        if(WindowState==FormWindowState.Minimized)ShowWindow(Handle,4);
        Bounds=new Rectangle(monitor.Left+(monitor.Width-w)/2,monitor.Bottom-h-(int)(32*dpiScale),w,h);
        using(var shape=new GraphicsPath()){
            int d=(int)(46*dpiScale);
            shape.AddArc(0,0,d,d,180,90);shape.AddArc(w-d,0,d,d,270,90);
            shape.AddArc(w-d,h-d,d,d,0,90);shape.AddArc(0,h-d,d,d,90,90);
            shape.CloseFigure();Region=new Region(shape);
        }
        TopMost=true;Send(new{rei="pill",active=true});
    }
    void HidePill(bool minimise){
        if(!hud)return;
        hud=false;TopMost=wasPinned;Region=null;
        if(minimise&&wasMinimised)WindowState=FormWindowState.Minimized;
        MinimumSize=oldMinimum;Bounds=oldBounds;
        Send(new{rei="pill",active=false});
        web.ZoomFactor=userZoom;
        if(pendingStyle!=null){var next=pendingStyle;pendingStyle=null;Backdrop(next);}
        if(minimise&&!wasMinimised&&!wasPinned)SendToBack();
        if(!minimise)Activate();
    }
    string InstallRei(){
        var dest=Path.Combine(Entry.root,"Rei-v1");
        Directory.CreateDirectory(dest);
        using(var archive=new ZipArchive(new MemoryStream(Entry.Asset("rei")),ZipArchiveMode.Read)){
            foreach(var file in archive.Entries){
                var path=Path.Combine(dest,file.Name);
                using(var source=file.Open())using(var bytes=new MemoryStream()){
                    source.CopyTo(bytes);
                    if(!File.Exists(path)||!File.ReadAllBytes(path).SequenceEqual(bytes.ToArray()))
                        File.WriteAllBytes(path,bytes.ToArray());
                }
            }
        }
        return dest;
    }
    Process NewRei(string python,string script,string dest){
        var info=new ProcessStartInfo(python,"-I -B -X utf8 -u "+script){
            WorkingDirectory=dest,UseShellExecute=false,CreateNoWindow=true,
            RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,
            StandardOutputEncoding=Encoding.UTF8};
#if !QA
        info.EnvironmentVariables["MAGI_ADMIN"]=elevated?"1":"0";
#endif
        info.EnvironmentVariables["MAGI_PID"]=Process.GetCurrentProcess().Id.ToString();
        var proc=new Process{StartInfo=info};
        proc.OutputDataReceived+=(s,e)=>{
            if(e.Data==null||!e.Data.StartsWith("{")||IsDisposed)return;
            try{BeginInvoke((Action)(()=>{if(!IsDisposed&&proc==rei)ReiEvent(e.Data);}));}catch{}
        };
        proc.ErrorDataReceived+=(s,e)=>{
            if(script=="setup_rei.py"&&e.Data!=null)
                try{File.AppendAllText(Path.Combine(dest,"setup.log"),e.Data+Environment.NewLine);}catch{}
        };
        rei=proc;proc.Start();proc.BeginOutputReadLine();proc.BeginErrorReadLine();
        return proc;
    }
    async void StartRei(){
#if QA
        var testDest=await Task.Run(()=>InstallRei());
        var testPy=Path.Combine(local,@"MAGI Control Centre\Rei-v1\venv\Scripts\python.exe");
        NewRei(testPy,"assistant.py --test",testDest);
#else
        if(preparing)return;
        preparing=true;
        try{
            string dest=await Task.Run(()=>InstallRei());
            if(IsDisposed)return;
            string py=Path.Combine(local,@"Programs\Python\Python312\python.exe");
            if(!File.Exists(py))py=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),"Python312","python.exe");
            if(!File.Exists(py)){Send(new{rei="offline",message="Install Python 3.12 to use Rei."});return;}
            var setup=NewRei(py,"setup_rei.py",dest);
            await Task.Run(()=>setup.WaitForExit());
            if(IsDisposed)return;
            if(setup.ExitCode!=0){Send(new{rei="offline",message="Setup failed. Check your connection and retry."});return;}
            var proc=NewRei(Path.Combine(dest,@"venv\Scripts\python.exe"),"assistant.py",dest);
            preparing=false;
            await Task.Run(()=>proc.WaitForExit());
            if(!IsDisposed&&proc==rei){
                FinishRead();
                Send(new{rei="offline",message="Rei stopped. Click to restart."});
            }
        }catch{if(!IsDisposed)Send(new{rei="offline",message="Rei couldn’t start. Click to retry."});}
        finally{preparing=false;}
#endif
    }
    void FinishRead(){
        if(!readingScreen)return;
        readingScreen=false;captureId++;CaptureMode();
    }
    async void ReiEvent(string line){
        try{
            var evt=json.Deserialize<Dictionary<string,object>>(line);
            string kind=(string)evt["rei"];
            if(kind=="beginScreen"){
                int token=++captureId;
                readingScreen=true;CaptureMode();
                await Task.Delay(65);
                if(IsDisposed||captureId!=token)return;
                ReiWrite("{\"op\":\"beginScreen\"}");
                await Task.Delay(2400);
                if(!IsDisposed&&token==captureId)FinishRead();
                return;
            }
            if(kind=="endScreen"||kind=="done")FinishRead();
            if(kind=="endScreen")return;
            if(kind=="wake"&&(WindowState==FormWindowState.Minimized||(!glass&&GetForegroundWindow()!=Handle)))ShowPill();
            if(kind=="confirm"||kind=="choose"||(kind=="ui"&&(string)evt["action"]!="theme"&&(string)evt["action"]!="timer")){
                HidePill(false);
                if(WindowState==FormWindowState.Minimized)WindowState=FormWindowState.Normal;
                Activate();
            }
            web.CoreWebView2.PostWebMessageAsJson(line);
        }catch{if(!IsDisposed)FinishRead();}
    }
    void ReiWrite(string text){
        if(rei!=null&&!rei.HasExited&&!preparing)rei.StandardInput.BaseStream.WriteBytes(text);
    }
    bool AssistantCommand(string msg){
#if QA
        if(msg.StartsWith("rei ")&&msg.Contains("\"listen\""))return true;
        if(msg=="test-wake"){WindowState=FormWindowState.Minimized;ReiEvent("{\"rei\":\"wake\"}");return true;}
#endif
        if(msg.StartsWith("zoom ")){
            int percent;
            if(Int32.TryParse(msg.Substring(5),out percent)){
                userZoom=Math.Max(.7,Math.Min(1.3,percent/100.0));
                if(!hud){web.ZoomFactor=userZoom;PlaceGlass();}
                Send(new{zoom=(int)Math.Round(100*userZoom)});
            }
            return true;
        }
        if(msg=="tuck"){HidePill(true);return true;}
        if(msg=="expandRei"){HidePill(false);return true;}
        if(msg=="retryRei"){if(rei==null||rei.HasExited)StartRei();return true;}
        if(msg.StartsWith("rei ")){ReiWrite(msg.Substring(4));return true;}
        return false;
    }
    void StopRei(){
        try{
            if(rei==null||rei.HasExited)return;
            rei.StandardInput.Close();
            if(!rei.WaitForExit(850))rei.Kill();
        }catch{}
    }
}
