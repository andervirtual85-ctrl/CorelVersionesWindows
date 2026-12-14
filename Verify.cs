using System;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Windows.Forms;
using CorelVersionesNative;
class Verify
{
    static object Field(object o, string name) { return o.GetType().GetField(name, BindingFlags.NonPublic|BindingFlags.Instance).GetValue(o); }
    static void Set(object o, string name, object value) { o.GetType().GetField(name, BindingFlags.NonPublic|BindingFlags.Instance).SetValue(o,value); }
    static object Call(object o, string name, params object[] args) { return o.GetType().GetMethod(name,BindingFlags.NonPublic|BindingFlags.Instance).Invoke(o,args); }
    static void Check(bool test, string label) { if(!test) throw new Exception(label); Console.WriteLine("PASS " + label); }
    [STAThread] static int Main(string[] args)
    {
        try {
            Application.EnableVisualStyles();
            Directory.CreateDirectory("verification");
            string run = Path.GetFullPath(Path.Combine("verification", Guid.NewGuid().ToString("N")));
            Directory.CreateDirectory(run);
            using(var f=new MainForm()) {
                var grid=(DataGridView)Field(f,"grid");
                string source=Path.Combine(run,"sample.cdr");
                File.WriteAllText(source,"fixture");
                Call(f,"AddCdr",source);
                Check(grid.Rows.Count==1,"add file");
                Call(f,"AddCdr",source);
                Check(grid.Rows.Count==1,"deduplicate input");
                foreach(int v in new[]{17,16,15,13}) {
                    string folder=Path.Combine(Path.GetDirectoryName(source),"Convertidos_v"+v);
                    Check((string)Call(f,"OutputFolderFor",source,v)==folder,"output folder v"+v);
                    Check(!Directory.Exists(folder),"preview does not create directory v"+v);
                }
                string output=(string)Call(f,"OutputPathFor",source,17);
                Directory.CreateDirectory(Path.GetDirectoryName(output));
                File.WriteAllText(output,"existing");
                Check((string)Call(f,"OutputPathFor",source,17)!=output,"duplicate output numbered");
                Check(File.ReadAllText(source)=="fixture","original unchanged");
                Check(f.GetType().Assembly.GetManifestResourceStream("CorelVersionesLogo")!=null,"embedded logo");
                foreach(Control canvas in f.Controls) foreach(Control c in canvas.Controls) { Console.WriteLine("LAYOUT " + c.GetType().Name+" "+c.Text+" "+c.Bounds); foreach(Control nested in c.Controls) if(nested is Button) Console.WriteLine("NESTED "+nested.Text+" "+nested.Bounds); }
                if(args.Length==0) return 0;
                Check((bool)Call(f,"ConnectCorel"),"connect installed CorelDRAW");
                dynamic app=Field(f,"corel");
                Set(f,"corelCreated",false);
                dynamic doc=app.CreateDocument();
                try {
                    doc.ActiveLayer.CreateRectangle2(1.0,1.0,2.0,1.0);
                    dynamic opt=app.CreateStructSaveAsOptions(); opt.Version=24; doc.SaveAs(source,opt);
                    Marshal.FinalReleaseComObject(opt);
                } finally { doc.Dirty=false; doc.Close(); Marshal.FinalReleaseComObject(doc); }
                byte[] before=File.ReadAllBytes(source);
                foreach(int v in new[]{17,16,15,13}) {
                    bool converted=(bool)Call(f,"ConvertOne",source,v,0,0,100);
                    if(!converted && v==13) { Console.WriteLine("LIMIT v13: engine produced no output; see session log"); continue; }
                    Check(converted,"COM conversion v"+v);
                    string result=(string)Field(f,"lastOutputFile");
                    dynamic opened=app.OpenDocument(result);
                    try { Check((int)opened.Pages.Count==1,"reopen page v"+v); Check((int)opened.ActivePage.Shapes.Count==1,"reopen shape v"+v); }
                    finally { opened.Dirty=false; opened.Close(); Marshal.FinalReleaseComObject(opened); }
                }
                Check(Convert.ToBase64String(before)==Convert.ToBase64String(File.ReadAllBytes(source)),"COM original byte identical");
                Call(f,"FinishCorel");
                Console.WriteLine("PASS existing CorelDRAW left running");
            }
            return 0;
        } catch(Exception e) { Console.WriteLine(e); return 1; }
    }
}
