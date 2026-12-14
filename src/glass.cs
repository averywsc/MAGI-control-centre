using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Windows.Forms;

partial class PanelWindow {
    [DllImport("user32.dll")]static extern bool SetWindowDisplayAffinity(IntPtr hwnd,uint affinity);
    [DllImport("user32.dll")]static extern IntPtr GetDC(IntPtr hwnd);
    [DllImport("user32.dll")]static extern int ReleaseDC(IntPtr hwnd,IntPtr dc);
    [DllImport("gdi32.dll")]static extern int SetStretchBltMode(IntPtr dc,int mode);
    [DllImport("gdi32.dll")]static extern bool StretchBlt(IntPtr dst,int x,int y,int w,int h,IntPtr source,int left,int top,int width,int height,int op);
    [DllImport("dwmapi.dll")]static extern int DwmSetWindowAttribute(IntPtr hwnd,int attr,ref int value,int length);
    readonly Timer frostTimer=new Timer{Interval=100};
    bool glass,blur,readingScreen,excluded,detail,expanded;
    bool priorPinned;
    Size baselineMinimum;
    Rectangle baselineBounds;
    double clarity=.77;
    string glassStyle="off",pendingStyle,corner="br",lastSample;
    Screen glassMonitor;
    bool CaptureMode(){
        // Keep our panel on the monitor while reading the pixels behind it.
        bool needed=readingScreen||blur;
        if(needed!=excluded&&SetWindowDisplayAffinity(Handle,needed?0x11u:0u))excluded=needed;
        return excluded;
    }
    void InitialiseGlass(){
        frostTimer.Tick+=(s,e)=>SampleBackdrop();
        ResizeEnd+=(s,e)=>{
            if(!glass||hud||WindowState!=FormWindowState.Normal)return;
            glassMonitor=Screen.FromControl(this);
            var r=glassMonitor.WorkingArea;
            corner=(Top+Height/2<r.Top+r.Height/2?"t":"b")+(Left+Width/2<r.Left+r.Width/2?"l":"r");
            PlaceGlass();
            Send(new{corner=corner});
        };
        FormClosed+=(s,e)=>frostTimer.Dispose();
    }
    void PlaceGlass(){
        if(!glass||hud||WindowState==FormWindowState.Minimized)return;
        var r=(glassMonitor??Screen.FromControl(this)).WorkingArea;
        int inset=(int)Math.Round(16*dpiScale);
        double scale=dpiScale*userZoom;
        int w=Math.Min(r.Width-inset*2,(int)Math.Round((expanded?460:388)*scale));
        int h=Math.Min(r.Height-inset*2,(int)Math.Round((detail?(expanded?624:530):(expanded?296:258))*scale));
        int x=corner.EndsWith("r")?r.Right-inset-w:r.Left+inset;
        int y=corner.StartsWith("b")?r.Bottom-inset-h:r.Top+inset;
        Bounds=new Rectangle(x,y,w,h);
        Send(new{mode="corner",expanded=expanded,corner=corner,pinned=TopMost});
    }
    void ToggleCorner(){
        expanded=!expanded;PlaceGlass();
    }
    void Backdrop(string style){
        if(hud){pendingStyle=style;return;}
        if(glassStyle==style)return;
        bool entering=!glass&&style!="off";
        glassStyle=style;
        if(entering){
            baselineBounds=Bounds;baselineMinimum=MinimumSize;priorPinned=TopMost;
            glassMonitor=Screen.FromControl(this);expanded=false;
            MinimumSize=Size.Empty;TopMost=true;
        }
        glass=style!="off";
        if(Opacity<1){Opacity=1;AllowTransparency=false;}
        int rounded=glass?2:1;
        DwmSetWindowAttribute(Handle,33,ref rounded,4);
        blur=style=="blur";
        if(!CaptureMode()&&blur)blur=false;
        lastSample=null;
        frostTimer.Enabled=blur;
        if(glass){
            if(!blur)Opacity=clarity;
            PlaceGlass();
        }else{
            TopMost=priorPinned;MinimumSize=baselineMinimum;Bounds=baselineBounds;
            Send(new{mode=docked?"side":full?"full":large?"max":"window",pinned=TopMost});
        }
        Send(new{frosted=blur,glassFallback=style=="blur"&&!blur});
    }

    void SampleBackdrop(){
        if(!blur||!excluded||!Visible||WindowState==FormWindowState.Minimized||IsDisposed)return;
#if QA
        if(!sampleFixture)return;
#endif
        Rectangle area=RectangleToScreen(ClientRectangle);
        if(area.Width<20||area.Height<20)return;
        int w=Math.Max(12,area.Width/9),h=Math.Max(10,area.Height/9);
        try{
            // Downsample directly into a small in-memory texture. Never keep a full-size frame.
            using(var tile=new Bitmap(w,h,PixelFormat.Format24bppRgb)){
                using(var graphics=Graphics.FromImage(tile)){
                    var dc=graphics.GetHdc();
                    var source=GetDC(IntPtr.Zero);
                    try{
                        SetStretchBltMode(dc,4);
                        if(!StretchBlt(dc,0,0,w,h,source,area.Left,area.Top,area.Width,area.Height,0x00CC0020))return;
                    }finally{ReleaseDC(IntPtr.Zero,source);graphics.ReleaseHdc(dc);}
                }
                int level=0;
                for(int i=1;i<=5;i++)for(int j=1;j<=5;j++){
                    Color c=tile.GetPixel(w*i/6,h*j/6);
                    level+=(c.R*3+c.G*6+c.B)/10;
                }
                using(var bytes=new MemoryStream()){
                    tile.Save(bytes,ImageFormat.Png);
                    var encoded=Convert.ToBase64String(bytes.ToArray());
                    if(encoded==lastSample)return;
                    lastSample=encoded;
                    Send(new{frost=encoded,light=level/25});
                }
            }
        }catch(ExternalException){}catch(ArgumentException){}
    }
    bool GlassCommand(string msg){
        if(msg=="glass off"||msg=="glass blur"||msg=="glass clear"){
            Backdrop(msg.Substring(6));return true;
        }
        if(msg=="glass detail"||msg=="glass home"){
            bool next=msg=="glass detail";
            if(detail!=next){detail=next;PlaceGlass();}
            return true;
        }
        if(msg=="corner br"||msg=="corner bl"||msg=="corner tr"||msg=="corner tl"){
            corner=msg.Substring(7);PlaceGlass();return true;
        }
        if(glass&&(msg=="side"||msg=="max"||msg=="full")){ToggleCorner();return true;}
        if(msg.StartsWith("clarity ")){
            int value;
            if(Int32.TryParse(msg.Substring(8),out value)){
                clarity=Math.Max(.5,Math.Min(.96,value/100.0));
                if(glass&&!blur)Opacity=clarity;
            }
            return true;
        }
        return false;
    }

#if QA
    bool sampleFixture;
    [DllImport("user32.dll")]static extern bool SetWindowPos(IntPtr hwnd,IntPtr after,int x,int y,int w,int h,uint flags);
    [DllImport("user32.dll")]static extern IntPtr WindowFromPoint(Point p);
    [DllImport("user32.dll")]static extern IntPtr GetAncestor(IntPtr handle,uint flag);
    [DllImport("gdi32.dll")]static extern uint GetPixel(IntPtr dc,int x,int y);
    async System.Threading.Tasks.Task CheckGlass(){
        var before=Bounds;
        var mark=Handle;
        int hides=0;
        EventHandler watch=(s,e)=>{if(!Visible)hides++;};
        VisibleChanged+=watch;
        using(var sheet=new Form{ShowInTaskbar=false,FormBorderStyle=FormBorderStyle.None,TopMost=true,
            StartPosition=FormStartPosition.Manual,Bounds=Bounds}){
            int phase=0;
            sheet.Paint+=(s,e)=>{
                if(phase<2){
                    e.Graphics.Clear(phase==0?Color.Red:Color.Blue);
                    for(int x=phase*4;x<Width;x+=8)e.Graphics.FillRectangle(Brushes.White,x,0,4,Height);
                }else if(phase==2)e.Graphics.Clear(Color.FromArgb(170,170,170));
                else{
                    using(var g=new System.Drawing.Drawing2D.LinearGradientBrush(ClientRectangle,Color.FromArgb(154,154,154),Color.FromArgb(42,42,42),36f))
                        e.Graphics.FillRectangle(g,ClientRectangle);
                    for(int y=0;y<Height;y+=28)e.Graphics.FillRectangle(Brushes.LightGray,10,y,Width/3,6);
                }
            };
            SetWindowPos(sheet.Handle,Handle,Left,Top,Width,Height,0x50);
            var colors=new System.Collections.Generic.List<int>();
            int spread=0,neutral=0;
            sampleFixture=true;
            for(phase=0;phase<(blur?4:2);phase++){
                sheet.Refresh();await System.Threading.Tasks.Task.Delay(440);
                if(blur){
                    using(var bytes=new MemoryStream()){
                        await web.CoreWebView2.CapturePreviewAsync(Microsoft.Web.WebView2.Core.CoreWebView2CapturePreviewImageFormat.Png,bytes);
                        bytes.Position=0;
                        using(var bmp=new Bitmap(bytes)){
                            var c=bmp.GetPixel(108,24);colors.Add(c.R-c.B);
                            // Test the strip between the grip and the first button, away from borders.
                            if(phase<2){
                                for(int x=60;x<132;x++)
                                    spread=Math.Max(spread,Math.Abs(bmp.GetPixel(x,24).G-bmp.GetPixel(x+4,24).G));
                            }
                            if(phase==2)neutral=Math.Abs(c.R-c.G)+Math.Abs(c.G-c.B);
                            if(phase==3)bmp.Save("liquid.png",ImageFormat.Png);
                        }
                    }
                }else{
                    Point p=new Point(Left+109,Top+24);
                    if(GetAncestor(WindowFromPoint(p),2)!=Handle)continue;
                    IntPtr dc=GetDC(IntPtr.Zero);
                    try{var c=GetPixel(dc,p.X,p.Y);colors.Add((int)(c&255)-(int)((c>>16)&255));}
                    finally{ReleaseDC(IntPtr.Zero,dc);}
                }
            }
            sampleFixture=false;
            ReiEvent("{\"rei\":\"beginScreen\"}");
            await System.Threading.Tasks.Task.Delay(340);
            ReiEvent("{\"rei\":\"endScreen\"}");
            bool stable=Visible&&before==Bounds&&mark==Handle&&hides==0;
            bool ok=colors.Count>=2&&colors[0]-colors[1]>30&&stable&&
                (glassStyle!="blur"||(blur&&spread<12&&neutral<=5));
            Send(new{glassTest=ok,glassKind=glassStyle});
            File.AppendAllText("qa.log","Backdrop "+glassStyle+" "+String.Join(",",colors)+" stripe delta="+spread+" neutral="+neutral+" stable="+stable+"\n");
            sheet.Close();
        }
        VisibleChanged-=watch;
    }
#endif
}
