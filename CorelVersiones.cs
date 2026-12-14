using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Runtime.InteropServices;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;

namespace CorelVersionesNative
{
    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new MainForm());
        }
    }

    public sealed class MainForm : Form
    {
        private bool busy;
        private readonly string sessionLog = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "ImprentaBrian", "CorelVersiones", "Logs", DateTime.Now.ToString("yyyyMMdd_HHmmss_fff") + ".log");
        private dynamic corel;
        private bool corelCreated;
        private string corelProgId = "";
        private int corelMajor = 0;
        private string corelVersionText = "";

        private ComboBox cmbEngine;
        private ComboBox cmbTarget;
        private Label lblDetected;
        private DataGridView grid;
        private TextBox txtOutput;
        private TextBox txtPreview;
        private CheckBox chkCompat;
        private CheckBox chkAppearance;
        private CheckBox chkOverwrite;
        private CheckBox chkKeepCompat;
        private CheckBox chkCloseCorel;
        private ProgressBar progress;
        private Label lblPercent;
        private Label lblState;
        private Button btnOpenFile;
        private Button btnOpenFolder;
        private Button btnConvert;
        private TextBox txtLog;

        private bool customOutputFolder = false;
        private string lastOutputFile = "";
        private string lastOutputFolder = "";

        private readonly string[] versions = new[]
        {
            "22 - CorelDRAW 2020 (v22)",
            "21 - CorelDRAW 2019 (v21)",
            "20 - CorelDRAW 2018 (v20)",
            "19 - CorelDRAW 2017 (v19)",
            "18 - CorelDRAW X8 (v18)",
            "17 - CorelDRAW X7 (v17)",
            "16 - CorelDRAW X6 (v16)",
            "15 - CorelDRAW X5 (v15)",
            "14 - CorelDRAW X4 (v14)",
            "13 - CorelDRAW X3 (v13)"
        };

        public MainForm()
        {
            BuildUi();
            RefreshCorelList();
            SetStage("Listo", 0);
        }

        private void BuildUi()
        {
            Text = "CorelVersiones v1.0";
            StartPosition = FormStartPosition.CenterScreen;
            ClientSize = new Size(920, 590);
            MinimumSize = new Size(320, 240);
            AutoScaleMode = AutoScaleMode.Dpi;
            Font = new Font("Segoe UI", 9f);
            BackColor = Color.FromArgb(247, 249, 252);
            AllowDrop = true;

            var header = new Panel
            {
                Left = 0, Top = 0, Width = 920, Height = 72,
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right,
                BackColor = Color.FromArgb(18, 32, 57)
            };
            Controls.Add(header);

            // Logo oficial de CorelVersiones v1.0 (recurso embebido en el EXE)
            try
            {
                var asm = Assembly.GetExecutingAssembly();
                using (var logoStream = asm.GetManifestResourceStream("CorelVersionesLogo"))
                {
                    if (logoStream != null)
                    {
                        var picLogo = new PictureBox
                        {
                            Left = 14,
                            Top = 8,
                            Width = 56,
                            Height = 56,
                            SizeMode = PictureBoxSizeMode.Zoom,
                            BackColor = Color.Transparent,
                            Image = new Bitmap(Image.FromStream(logoStream))
                        };
                        header.Controls.Add(picLogo);
                    }
                }
            }
            catch { }

            header.Controls.Add(new Label
            {
                Text = "CorelVersiones",
                AutoSize = true,
                Left = 80, Top = 8,
                Font = new Font("Segoe UI Semibold", 20f),
                ForeColor = Color.White
            });

            header.Controls.Add(new Label
            {
                Text = "Versión 1.0  •  CDR nuevo → CDR antiguo  •  El original no se modifica",
                AutoSize = true,
                Left = 82, Top = 42,
                Font = new Font("Segoe UI", 9f),
                ForeColor = Color.FromArgb(210, 220, 235)
            });

            var web = new LinkLabel
            {
                Text = "programas.imprentabrian.com",
                AutoSize = true,
                Left = 695, Top = 21,
                LinkColor = Color.White,
                ActiveLinkColor = Color.White,
                VisitedLinkColor = Color.White,
                Font = new Font("Segoe UI Semibold", 9f),
                Anchor = AnchorStyles.Top | AnchorStyles.Right
            };
            web.LinkClicked += (s, e) =>
            {
                try { Process.Start(new ProcessStartInfo("https://programas.imprentabrian.com") { UseShellExecute = true }); }
                catch { }
            };
            header.Controls.Add(web);

            Controls.Add(new Label
            {
                Text = "CorelDRAW:",
                Left = 18, Top = 85, Width = 72, Height = 22,
                Font = new Font("Segoe UI Semibold", 9f)
            });

            cmbEngine = new ComboBox
            {
                Left = 88, Top = 81, Width = 350,
                DropDownStyle = ComboBoxStyle.DropDownList
            };
            Controls.Add(cmbEngine);

            var btnDetect = new Button { Text = "Detectar", Left = 448, Top = 79, Width = 85, Height = 29 };
            btnDetect.Click += (s, e) => RefreshCorelList();
            Controls.Add(btnDetect);

            lblDetected = new Label
            {
                Text = "Detectado: --", Left = 545, Top = 86, Width = 140,
                ForeColor = Color.FromArgb(28, 138, 71),
                Font = new Font("Segoe UI Semibold", 9f)
            };
            Controls.Add(lblDetected);

            var btnLog = new Button
            {
                Text = "Registro", Left = 820, Top = 79, Width = 82, Height = 29,
                Anchor = AnchorStyles.Top | AnchorStyles.Right
            };
            btnLog.Click += (s, e) => ShowLog();
            Controls.Add(btnLog);

            var btnAdd = new Button
            {
                Text = "Agregar CDR", Left = 18, Top = 116, Width = 112, Height = 32,
                BackColor = Color.FromArgb(34, 104, 214), ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat
            };
            btnAdd.Click += (s, e) => AddFilesDialog();
            Controls.Add(btnAdd);

            var btnFolder = new Button { Text = "Agregar carpeta", Left = 138, Top = 116, Width = 120, Height = 32 };
            btnFolder.Click += (s, e) => AddFolderDialog();
            Controls.Add(btnFolder);

            var btnRemove = new Button { Text = "Quitar", Left = 266, Top = 116, Width = 78, Height = 32 };
            btnRemove.Click += (s, e) => RemoveSelectedRows();
            Controls.Add(btnRemove);

            var btnClear = new Button { Text = "Limpiar", Left = 352, Top = 116, Width = 78, Height = 32 };
            btnClear.Click += (s, e) =>
            {
                grid.Rows.Clear();
                txtPreview.Text = "Agrega un archivo CDR para ver dónde se guardará.";
                lastOutputFile = "";
                lastOutputFolder = "";
                btnOpenFile.Enabled = false;
                btnOpenFolder.Enabled = false;
                SetStage("Listo", 0);
            };
            Controls.Add(btnClear);

            var dropPanel = new Panel
            {
                Left = 440, Top = 116, Width = 462, Height = 32,
                BorderStyle = BorderStyle.FixedSingle,
                BackColor = Color.White,
                AllowDrop = true,
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right
            };
            dropPanel.Controls.Add(new Label
            {
                Text = "Arrastra aquí archivos CDR",
                Left = 145, Top = 7, Width = 185,
                ForeColor = Color.FromArgb(66, 92, 138)
            });
            dropPanel.DragEnter += DragEnterFiles;
            dropPanel.DragDrop += DragDropFiles;
            Controls.Add(dropPanel);

            grid = new DataGridView
            {
                Left = 18, Top = 157, Width = 884, Height = 125,
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right,
                AllowUserToAddRows = false,
                AllowUserToDeleteRows = false,
                ReadOnly = true,
                RowHeadersVisible = false,
                SelectionMode = DataGridViewSelectionMode.FullRowSelect,
                MultiSelect = true,
                BackgroundColor = Color.White,
                BorderStyle = BorderStyle.FixedSingle,
                AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.None
            };
            grid.ColumnHeadersHeight = 28;
            grid.RowTemplate.Height = 27;
            grid.Columns.Add("num", "#");
            grid.Columns.Add("name", "Archivo");
            grid.Columns.Add("folder", "Ruta");
            grid.Columns.Add("size", "Tamaño");
            grid.Columns.Add("version", "Versión");
            grid.Columns.Add("status", "Estado");
            grid.Columns.Add("full", "Full");
            grid.Columns["num"].Width = 38;
            grid.Columns["name"].Width = 290;
            grid.Columns["folder"].Width = 240;
            grid.Columns["size"].Width = 95;
            grid.Columns["version"].Width = 110;
            grid.Columns["status"].Width = 95;
            grid.Columns["full"].Visible = false;
            grid.AllowDrop = true;
            grid.DragEnter += DragEnterFiles;
            grid.DragDrop += DragDropFiles;
            Controls.Add(grid);

            var grp = new GroupBox
            {
                Text = "Conversión", Left = 18, Top = 292, Width = 884, Height = 112,
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right
            };
            Controls.Add(grp);

            grp.Controls.Add(new Label { Text = "Guardar como:", Left = 14, Top = 26, Width = 82 });
            cmbTarget = new ComboBox
            {
                Left = 96, Top = 21, Width = 250, DropDownStyle = ComboBoxStyle.DropDownList
            };
            cmbTarget.Items.AddRange(versions);
            cmbTarget.SelectedIndex = 5;
            cmbTarget.SelectedIndexChanged += (s, e) => UpdatePreview();
            grp.Controls.Add(cmbTarget);

            chkCompat = new CheckBox { Text = "Reintentar con copia local", Left = 370, Top = 24, Width = 185, Checked = true };
            grp.Controls.Add(chkCompat);
            chkAppearance = new CheckBox { Text = "Mantener apariencia", Left = 570, Top = 24, Width = 150, Checked = true };
            grp.Controls.Add(chkAppearance);
            chkOverwrite = new CheckBox { Text = "Numerar duplicados", Left = 730, Top = 24, Width = 145, Checked = false, Enabled = false, Visible = false };
            grp.Controls.Add(chkOverwrite);

            chkKeepCompat = new CheckBox { Text = "Conservar copia de trabajo", Left = 16, Top = 59, Width = 190 };
            grp.Controls.Add(chkKeepCompat);
            chkCloseCorel = new CheckBox { Text = "Cerrar CorelDRAW si el programa lo abrió", Left = 220, Top = 59, Width = 270, Checked = true };
            grp.Controls.Add(chkCloseCorel);
            grp.Controls.Add(new Label
            {
                Text = "El archivo original nunca se modifica.",
                Left = 570, Top = 61, Width = 260,
                ForeColor = Color.FromArgb(22, 66, 155),
                Font = new Font("Segoe UI Semibold", 9f)
            });

            Controls.Add(new Label
            {
                Text = "Salida:", Left = 18, Top = 421, Width = 48,
                Font = new Font("Segoe UI Semibold", 9f)
            });

            txtOutput = new TextBox { Left = 66, Top = 416, Width = 620, Height = 25, Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right };
            txtOutput.TextChanged += (s, e) =>
            {
                if (txtOutput.Focused) customOutputFolder = !string.IsNullOrWhiteSpace(txtOutput.Text);
                UpdatePreview();
            };
            Controls.Add(txtOutput);

            var btnChoose = new Button { Text = "Elegir", Left = 696, Top = 414, Width = 82, Height = 29, Anchor = AnchorStyles.Top | AnchorStyles.Right };
            btnChoose.Click += (s, e) => ChooseOutputFolder();
            Controls.Add(btnChoose);

            btnOpenFolder = new Button
            {
                Text = "Abrir carpeta", Left = 786, Top = 414, Width = 116, Height = 29,
                Anchor = AnchorStyles.Top | AnchorStyles.Right, Enabled = false
            };
            btnOpenFolder.Click += (s, e) => OpenOutputFolder();
            Controls.Add(btnOpenFolder);

            txtPreview = new TextBox
            {
                Left = 18, Top = 449, Width = 884, Height = 25,
                ReadOnly = true, BackColor = Color.White,
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right,
                Text = "Agrega un archivo CDR para ver dónde se guardará."
            };
            Controls.Add(txtPreview);

            var statusPanel = new Panel
            {
                Left = 18, Top = 482, Width = 884, Height = 46,
                Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right,
                BackColor = Color.FromArgb(235, 247, 239),
                BorderStyle = BorderStyle.FixedSingle
            };
            Controls.Add(statusPanel);
            statusPanel.Controls.Add(new Label
            {
                Text = "Estado:", Left = 12, Top = 7, Width = 50,
                Font = new Font("Segoe UI Semibold", 9.5f),
                ForeColor = Color.FromArgb(20, 89, 48)
            });
            lblState = new Label
            {
                Text = "Listo", Left = 66, Top = 8, Width = 650, Height = 20,
                AutoEllipsis = true, ForeColor = Color.FromArgb(20, 89, 48)
            };
            statusPanel.Controls.Add(lblState);
            btnOpenFile = new Button
            {
                Text = "Abrir archivo", Left = 750, Top = 7, Width = 115, Height = 30,
                Anchor = AnchorStyles.Top | AnchorStyles.Right, Enabled = false
            };
            btnOpenFile.Click += (s, e) =>
            {
                try
                {
                    if (File.Exists(lastOutputFile))
                        Process.Start(new ProcessStartInfo(lastOutputFile) { UseShellExecute = true });
                }
                catch { }
            };
            statusPanel.Controls.Add(btnOpenFile);

            btnConvert = new Button
            {
                Text = "CONVERTIR A CDR", Left = 18, Top = 537, Width = 205, Height = 38,
                BackColor = Color.FromArgb(27, 86, 183), ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat, Font = new Font("Segoe UI Semibold", 11f),
                Anchor = AnchorStyles.Bottom | AnchorStyles.Left
            };
            btnConvert.Click += (s, e) => ConvertAll();
            Controls.Add(btnConvert);

            progress = new ProgressBar
            {
                Left = 235, Top = 545, Width = 605, Height = 22,
                Anchor = AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right,
                Minimum = 0, Maximum = 100, Value = 0
            };
            Controls.Add(progress);

            lblPercent = new Label
            {
                Text = "0%", Left = 852, Top = 547, Width = 45,
                Anchor = AnchorStyles.Bottom | AnchorStyles.Right,
                Font = new Font("Segoe UI Semibold", 9f)
            };
            Controls.Add(lblPercent);

            txtLog = new TextBox { Visible = false, Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Both, WordWrap = false };
            Controls.Add(txtLog);

            DragEnter += DragEnterFiles;
            DragDrop += DragDropFiles;
            FormClosing += (sender, args) => { if (busy) { args.Cancel = true; return; } FinishCorel(); };
            // Preserve the compact layout and scroll rather than clipping at high DPI.
            var canvas = new Panel { AutoScroll = false, Size = ClientSize, Font = Font };
            Controls.Add(canvas);
            var children = new List<Control>();
            foreach (Control child in Controls) if (child != canvas) children.Add(child);
            foreach (Control child in children) { child.Anchor = AnchorStyles.Top | AnchorStyles.Left; canvas.Controls.Add(child); }
            grid.Columns["name"].Width = 205;
            grid.Columns["folder"].Width = 240;
            grid.Columns["size"].Width = 80;
            grid.Columns["version"].Width = 95;
            grid.Columns["status"].AutoSizeMode = DataGridViewAutoSizeColumnMode.Fill;
            AutoScroll = true;
            Shown += (sender, args) => {
                var area = Screen.FromControl(this).WorkingArea;
                Size = new Size(Math.Min(Width, area.Width), Math.Min(Height, area.Height));
                Location = new Point(area.Left + (area.Width - Width) / 2, area.Top + (area.Height - Height) / 2);
            };
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
        }

        private void SetStage(string message, int percent)
        {
            lblState.Text = message;
            percent = Math.Max(0, Math.Min(100, percent));
            progress.Value = percent;
            lblPercent.Text = percent + "%";
            Application.DoEvents();
        }

        private void Log(string text)
        {
            string line = "[" + DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + "] " + text + Environment.NewLine;
            txtLog.AppendText(line);
            try { Directory.CreateDirectory(Path.GetDirectoryName(sessionLog)); File.AppendAllText(sessionLog, line, Encoding.UTF8); } catch { }
        }

        private void ShowLog()
        {
            using (var f = new Form
            {
                Text = "Registro - CorelVersiones",
                StartPosition = FormStartPosition.CenterParent,
                ClientSize = new Size(800, 480),
                Font = new Font("Consolas", 9f)
            })
            {
                var box = new TextBox
                {
                    Multiline = true, ReadOnly = true, ScrollBars = ScrollBars.Both,
                    WordWrap = false, Dock = DockStyle.Fill, Text = txtLog.Text
                };
                f.Controls.Add(box);
                f.ShowDialog(this);
            }
        }

        private void RefreshCorelList()
        {
            cmbEngine.Items.Clear();
            var found = new List<int>();
            for (int n = 40; n >= 13; n--)
            {
                try
                {
                    var t = Type.GetTypeFromProgID("CorelDRAW.Application." + n, false);
                    if (t != null)
                    {
                        cmbEngine.Items.Add(GetCorelName(n) + "  [v" + n + "]");
                        found.Add(n);
                    }
                }
                catch { }
            }
            if (cmbEngine.Items.Count == 0)
            {
                cmbEngine.Items.Add("Automático - CorelDRAW predeterminado");
                lblDetected.Text = "No detectado";
            }
            else
            {
                lblDetected.Text = "Detectado: v" + found[0];
            }
            cmbEngine.SelectedIndex = 0;
        }

        private static string GetCorelName(int v)
        {
            switch (v)
            {
                case 22: return "CorelDRAW 2020";
                case 21: return "CorelDRAW 2019";
                case 20: return "CorelDRAW 2018";
                case 19: return "CorelDRAW 2017";
                case 18: return "CorelDRAW X8";
                case 17: return "CorelDRAW X7";
                case 16: return "CorelDRAW X6";
                case 15: return "CorelDRAW X5";
                case 14: return "CorelDRAW X4";
                case 13: return "CorelDRAW X3";
                default: return "CorelDRAW v" + v;
            }
        }

        private string SelectedProgId()
        {
            string text = cmbEngine.SelectedItem == null ? "" : cmbEngine.SelectedItem.ToString();
            var m = Regex.Match(text, @"\[v(\d+)\]");
            return m.Success ? "CorelDRAW.Application." + m.Groups[1].Value : "CorelDRAW.Application";
        }

        private bool ConnectCorel()
        {
            if (corel != null) return true;

            var candidates = new List<string>();
            string selected = SelectedProgId();
            if (selected != "CorelDRAW.Application") candidates.Add(selected);

            // Honor an explicitly selected engine, including when another version is active.
            if (candidates.Count == 0) candidates.Add("CorelDRAW.Application");

            foreach (var p in candidates)
            {
                try
                {
                    corel = Marshal.GetActiveObject(p);
                    if (corel != null)
                    {
                        corelCreated = false;
                        corelProgId = p;
                        ReadCorelVersion();
                        Log("Conectado a " + p + " | " + corelVersionText);
                        return true;
                    }
                }
                catch { corel = null; }
            }

            foreach (var p in candidates)
            {
                try
                {
                    var t = Type.GetTypeFromProgID(p, false);
                    if (t == null) continue;
                    bool existingProcess = Process.GetProcessesByName("CorelDRW").Length > 0;
                    corel = Activator.CreateInstance(t);
                    if (corel != null)
                    {
                        corelCreated = !existingProcess;
                        corelProgId = p;
                        ReadCorelVersion();
                        Log("CorelDRAW iniciado: " + p + " | " + corelVersionText);
                        return true;
                    }
                }
                catch (Exception ex)
                {
                    Log("No se pudo iniciar " + p + ": " + ex.Message);
                    corel = null;
                }
            }
            return false;
        }

        private void ReadCorelVersion()
        {
            try { corelMajor = Convert.ToInt32(corel.VersionMajor); } catch { corelMajor = 0; }
            try { corelVersionText = Convert.ToString(corel.Version); } catch { corelVersionText = ""; }
        }

        private void FinishCorel()
        {
            if (corel == null) return;
            try
            {
                if (corelCreated && chkCloseCorel.Checked && Convert.ToInt32(corel.Documents.Count) == 0) corel.Quit();
            }
            catch { }

            try
            {
                if (Marshal.IsComObject(corel)) Marshal.FinalReleaseComObject(corel);
            }
            catch { }

            corel = null;
            corelCreated = false;
            corelProgId = "";
            corelMajor = 0;
            corelVersionText = "";
            GC.Collect();
            GC.WaitForPendingFinalizers();
        }

        private void AddFilesDialog()
        {
            using (var dlg = new OpenFileDialog
            {
                Filter = "CorelDRAW (*.cdr;*.cdr.zip)|*.cdr;*.cdr.zip|Todos los archivos (*.*)|*.*",
                Multiselect = true
            })
            {
                if (dlg.ShowDialog(this) == DialogResult.OK)
                    foreach (var f in dlg.FileNames) AddCdr(f);
            }
        }

        private void AddFolderDialog()
        {
            using (var dlg = new FolderBrowserDialog())
            {
                if (dlg.ShowDialog(this) != DialogResult.OK) return;
                foreach (var f in Directory.GetFiles(dlg.SelectedPath, "*.cdr", SearchOption.AllDirectories))
                    AddCdr(f);
                foreach (var f in Directory.GetFiles(dlg.SelectedPath, "*.cdr.zip", SearchOption.AllDirectories))
                    AddCdr(f);
            }
        }

        private void DragEnterFiles(object sender, DragEventArgs e)
        {
            if (e.Data.GetDataPresent(DataFormats.FileDrop)) e.Effect = DragDropEffects.Copy;
        }

        private void DragDropFiles(object sender, DragEventArgs e)
        {
            var paths = (string[])e.Data.GetData(DataFormats.FileDrop);
            foreach (var p in paths)
            {
                if (Directory.Exists(p))
                {
                    foreach (var f in Directory.GetFiles(p, "*.cdr", SearchOption.AllDirectories)) AddCdr(f);
                    foreach (var f in Directory.GetFiles(p, "*.cdr.zip", SearchOption.AllDirectories)) AddCdr(f);
                }
                else AddCdr(p);
            }
        }

        private void AddCdr(string path)
        {
            if (!File.Exists(path)) return;
            string lower = path.ToLowerInvariant();
            if (!lower.EndsWith(".cdr") && !lower.EndsWith(".cdr.zip")) return;

            foreach (DataGridViewRow r in grid.Rows)
                if (string.Equals(Convert.ToString(r.Cells["full"].Value), path, StringComparison.OrdinalIgnoreCase))
                    return;

            var fi = new FileInfo(path);
            int coreVersion = GetCdrCoreVersion(path);
            string ver = coreVersion > 0 ? "v" + (coreVersion / 100) : "No detectada";

            int row = grid.Rows.Add();
            grid.Rows[row].Cells["num"].Value = row + 1;
            grid.Rows[row].Cells["name"].Value = Path.GetFileName(path);
            grid.Rows[row].Cells["folder"].Value = Path.GetDirectoryName(path) + "\\";
            grid.Rows[row].Cells["size"].Value = FormatSize(fi.Length);
            grid.Rows[row].Cells["version"].Value = ver;
            grid.Rows[row].Cells["status"].Value = "Listo";
            grid.Rows[row].Cells["full"].Value = path;
            UpdatePreview();
        }

        private static string FormatSize(long bytes)
        {
            if (bytes >= 1024L * 1024 * 1024) return (bytes / (1024d * 1024 * 1024)).ToString("N2") + " GB";
            if (bytes >= 1024L * 1024) return (bytes / (1024d * 1024)).ToString("N2") + " MB";
            if (bytes >= 1024) return (bytes / 1024d).ToString("N2") + " KB";
            return bytes + " bytes";
        }

        private void RemoveSelectedRows()
        {
            var indexes = new List<int>();
            foreach (DataGridViewRow r in grid.SelectedRows) indexes.Add(r.Index);
            indexes.Sort();
            indexes.Reverse();
            foreach (int i in indexes) if (i >= 0 && i < grid.Rows.Count) grid.Rows.RemoveAt(i);
            for (int i = 0; i < grid.Rows.Count; i++) grid.Rows[i].Cells["num"].Value = i + 1;
            UpdatePreview();
        }

        private int TargetVersion()
        {
            var m = Regex.Match(cmbTarget.SelectedItem == null ? "" : cmbTarget.SelectedItem.ToString(), @"^(\d+)");
            return m.Success ? int.Parse(m.Groups[1].Value) : 17;
        }

        private string DefaultOutputFolder(string source, int version)
        {
            return Path.Combine(Path.GetDirectoryName(source), "Convertidos_v" + version);
        }

        private string OutputFolderFor(string source, int version)
        {
            if (customOutputFolder && !string.IsNullOrWhiteSpace(txtOutput.Text))
                return txtOutput.Text.Trim();
            return DefaultOutputFolder(source, version);
        }

        private string CleanBaseName(string path)
        {
            string name = Path.GetFileName(path);
            if (name.EndsWith(".cdr.zip", StringComparison.OrdinalIgnoreCase))
                return name.Substring(0, name.Length - 8);
            return Path.GetFileNameWithoutExtension(path);
        }

        private string OutputPathFor(string source, int version)
        {
            string dir = OutputFolderFor(source, version);
            string baseName = CleanBaseName(source);
            string candidate = Path.Combine(dir, baseName + "_v" + version + ".cdr");


            int n = 2;
            string result = candidate;
            while (File.Exists(result) || string.Equals(Path.GetFullPath(result), Path.GetFullPath(source), StringComparison.OrdinalIgnoreCase))
            {
                result = Path.Combine(dir, baseName + "_v" + version + "_" + n + ".cdr");
                n++;
            }
            return result;
        }

        private void UpdatePreview()
        {
            if (grid.Rows.Count == 0)
            {
                txtPreview.Text = "Agrega un archivo CDR para ver dónde se guardará.";
                return;
            }

            string source = Convert.ToString(grid.Rows[0].Cells["full"].Value);
            int v = TargetVersion();

            if (!customOutputFolder)
            {
                string folder = DefaultOutputFolder(source, v);
                if (txtOutput.Text != folder) txtOutput.Text = folder;
            }

            txtPreview.Text = OutputPathFor(source, v);
        }

        private void ChooseOutputFolder()
        {
            using (var dlg = new FolderBrowserDialog())
            {
                if (dlg.ShowDialog(this) == DialogResult.OK)
                {
                    customOutputFolder = true;
                    txtOutput.Text = dlg.SelectedPath;
                    UpdatePreview();
                }
            }
        }

        private void OpenOutputFolder()
        {
            string folder = lastOutputFolder;
            if (string.IsNullOrWhiteSpace(folder) && grid.Rows.Count > 0)
            {
                string source = Convert.ToString(grid.Rows[0].Cells["full"].Value);
                folder = OutputFolderFor(source, TargetVersion());
            }
            try
            {
                if (!string.IsNullOrWhiteSpace(folder) && Directory.Exists(folder))
                    Process.Start(new ProcessStartInfo("explorer.exe", "\"" + folder + "\"") { UseShellExecute = true });
            }
            catch { }
        }

        private void ConvertAll()
        {
            if (grid.Rows.Count == 0)
            {
                MessageBox.Show(this, "Agrega al menos un archivo CDR.", "CorelVersiones",
                    MessageBoxButtons.OK, MessageBoxIcon.Information);
                return;
            }

            if (busy) return;
            busy = true;
            foreach (Control c in Controls) c.Enabled = false;
            Log("Inicio | " + (Environment.Is64BitProcess ? "x64" : "x86") + " | " + Environment.OSVersion);
            btnConvert.Enabled = false;
            btnOpenFile.Enabled = false;
            btnOpenFolder.Enabled = false;
            lastOutputFile = "";
            lastOutputFolder = "";

            try
            {
                SetStage("Conectando con CorelDRAW...", 2);
                if (!ConnectCorel())
                {
                    MessageBox.Show(this, "No pude conectar con CorelDRAW.\r\nAbre CorelDRAW manualmente y vuelve a intentar.",
                        "CorelVersiones", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    SetStage("No se encontró CorelDRAW", 0);
                    return;
                }

                try { corel.Visible = true; } catch { }

                int target = TargetVersion();
                int ok = 0, fail = 0, count = grid.Rows.Count;

                for (int i = 0; i < count; i++)
                {
                    string source = Convert.ToString(grid.Rows[i].Cells["full"].Value);
                    int basePercent = (int)Math.Floor((i / (double)count) * 100);
                    int maxPercent = (int)Math.Floor(((i + 1) / (double)count) * 100);

                    if (ConvertOne(source, target, i, basePercent, maxPercent)) ok++;
                    else fail++;
                }

                if (fail == 0 && !string.IsNullOrWhiteSpace(lastOutputFile))
                {
                    SetStage("Conversión completada: " + lastOutputFile, 100);
                    txtPreview.Text = lastOutputFile;
                    btnOpenFile.Enabled = true;
                    btnOpenFolder.Enabled = true;

                    MessageBox.Show(this,
                        "Conversión terminada correctamente.\r\n\r\nGuardado en:\r\n" + lastOutputFile +
                        "\r\n\r\nSi el nombre ya existía, se creó automáticamente _2, _3, etc.",
                        "CorelVersiones v1.0", MessageBoxButtons.OK, MessageBoxIcon.Information);
                }
                else
                {
                    SetStage("Proceso terminado. Correctos: " + ok + " | Fallidos: " + fail, 100);
                }
            }
            catch (Exception ex)
            {
                Log("Error general | HRESULT 0x" + ex.HResult.ToString("X8") + " | " + ex);
                SetStage("No se pudo completar el proceso. Consulta Registro.", 0);
            }
            finally
            {
                FinishCorel();
                busy = false;
                foreach (Control c in Controls) c.Enabled = true;
                btnConvert.Enabled = true;
                btnOpenFile.Enabled = File.Exists(lastOutputFile);
                btnOpenFolder.Enabled = Directory.Exists(lastOutputFolder);
            }
        }

        private bool ConvertOne(string source, int target, int rowIndex, int basePercent, int maxPercent)
        {
            dynamic doc = null;
            string tempDir = Path.Combine(Path.GetTempPath(), "CorelVersiones", Guid.NewGuid().ToString("N"));
            string stage = "Copia de trabajo";
            string destination = "";
            string recoveryDir = null;
            try
            {
                destination = OutputPathFor(source, target);
                Log("Archivo: " + source + " | destino: " + destination + " | motor: " + corelProgId);
                Directory.CreateDirectory(tempDir);
                string working = Path.Combine(tempDir, "documento.cdr");
                File.Copy(source, working, false);
                stage = "Apertura COM de copia intacta";
                SetRowStatus(rowIndex, "Abriendo", Color.AliceBlue);
                SetStage("Abriendo " + Path.GetFileName(source), basePercent);
                try { doc = corel.OpenDocument(working); }
                catch (Exception openError)
                {
                    Log(stage + " | HRESULT 0x" + openError.HResult.ToString("X8") + " | " + openError);
                    if (!chkCompat.Checked) throw;
                    stage = "Reintento con contenedor intacto";
                    string retry, retryDir;
                    CreateCompatibleCopy(source, corelMajor, out retry, out retryDir);
                    recoveryDir = retryDir;
                    try { doc = corel.OpenDocument(retry); }
                    catch (Exception retryError)
                    {
                        throw new InvalidOperationException("CorelDRAW no pudo abrir el CDR (apertura inicial: 0x" + openError.HResult.ToString("X8") + "). La copia conserva el contenido original; no se alteran versiones ni objetos internos. Selecciona un CorelDRAW más reciente que pueda abrirlo y guardar en la versión destino. Revisa también integridad, permisos y mensajes de CorelDRAW.", retryError);
                    }
                }
                if (doc == null) throw new Exception("CorelDRAW devolvió un documento nulo.");
                if (chkKeepCompat.Checked)
                {
                    string keepDir = Path.Combine(OutputFolderFor(source, target), "Copias_originales");
                    Directory.CreateDirectory(keepDir);
                    File.Copy(working, Path.Combine(keepDir, CleanBaseName(source) + "_" + Guid.NewGuid().ToString("N") + ".cdr"), false);
                }
                stage = "Guardado CDR v" + target;
                SetRowStatus(rowIndex, "Guardando", Color.AliceBlue);
                SetStage(stage + " — " + Path.GetFileName(source), basePercent + (maxPercent - basePercent) / 2);
                SaveAsVersion(doc, destination, target);
                doc = null;
                SetRowStatus(rowIndex, "Completado", Color.Honeydew);
                SetStage("Archivo convertido: " + destination, maxPercent);
                return true;
            }
            catch (Exception ex)
            {
                SetRowStatus(rowIndex, "Error", Color.MistyRose);
                string details = "Archivo: " + source + "\r\nEtapa: " + stage + "\r\nMotor: " + corelProgId + " " + corelVersionText + "\r\nDestino: " + destination + "\r\nHRESULT: 0x" + ex.HResult.ToString("X8") + "\r\n" + ex;
                Log(details);
                try { Log("Diagnóstico: " + SaveDiagnostic(details)); } catch (Exception logError) { Log("No se pudo escribir diagnóstico: " + logError.Message); }
                SetStage("Error en " + stage + ". Consulta Registro.", maxPercent);
                return false;
            }
            finally { CloseDoc((object)doc); TryDeleteDirectory(recoveryDir); TryDeleteDirectory(tempDir); }
        }

        private void SetRowStatus(int index, string status, Color color)
        {
            if (index < 0 || index >= grid.Rows.Count) return;
            grid.Rows[index].Cells["status"].Value = status;
            grid.Rows[index].DefaultCellStyle.BackColor = color;
            grid.Refresh();
            Application.DoEvents();
        }

        private void SaveAsVersion(dynamic doc, string destination, int version)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(destination));
            string staging = Path.Combine(Path.GetDirectoryName(destination), ".corelversiones_" + Guid.NewGuid().ToString("N") + ".cdr");
            dynamic opts = null;
            bool documentClosed = false;
            try
            {
                opts = corel.CreateStructSaveAsOptions();
                if (opts == null) throw new Exception("CorelDRAW no pudo crear SaveAsOptions.");
                opts.Version = version;
                opts.Overwrite = false;
                opts.KeepAppearance = chkAppearance.Checked;
                TrySet(() => opts.EmbedICCProfile = true);
                doc.SaveAs(staging, opts);
                if (!File.Exists(staging) || new FileInfo(staging).Length == 0)
                    throw new Exception("CorelDRAW no generó el CDR de salida.");
                int actual = GetCdrCoreVersion(staging);
                if (actual > 0 && actual / 100 != version)
                    throw new Exception("CorelDRAW guardó v" + actual / 100 + " en lugar de v" + version + ".");
                // CorelDRAW keeps the saved file locked until its document is closed.
                CloseDoc((object)doc);
                documentClosed = true;
                // File.Move refuses to overwrite even if another process creates the destination.
                File.Move(staging, destination);
                lastOutputFile = destination;
                lastOutputFolder = Path.GetDirectoryName(destination);
                Log("Guardado: " + destination + " | versión declarada: " + (actual > 0 ? actual.ToString() : "no verificable; revisar en CorelDRAW destino"));
            }
            finally
            {
                if (!documentClosed) CloseDoc((object)doc);
                if (opts != null && Marshal.IsComObject(opts)) Marshal.FinalReleaseComObject(opts);
                try { if (File.Exists(staging)) File.Delete(staging); } catch { }
            }
        }

        private static void TrySet(Action a)
        {
            try { a(); } catch { }
        }

        private static void CloseDoc(object value)
        {
            if (value == null) return;
            dynamic doc = value;
            try { doc.Dirty = false; } catch { }
            try { doc.Close(); } catch { }
            try { if (Marshal.IsComObject(doc)) Marshal.FinalReleaseComObject(doc); } catch { }
        }

        private static int GetCdrCoreVersion(string path)
        {
            try
            {
                using (var archive = ZipFile.OpenRead(path))
                {
                    var entry = archive.GetEntry("META-INF/metadata.xml");
                    if (entry == null) return 0;
                    using (var reader = new StreamReader(entry.Open()))
                    {
                        string text = reader.ReadToEnd();
                        var m = Regex.Match(text, @"<cdr:CoreVersion>(\d+)</cdr:CoreVersion>");
                        return m.Success ? int.Parse(m.Groups[1].Value) : 0;
                    }
                }
            }
            catch { return 0; }
        }

        private static void CreateCompatibleCopy(string source, int engineMajor, out string compatFile, out string tempDir)
        {
            // Container inspection is diagnostic only. A version marker is not a converter.
            using (var archive = ZipFile.OpenRead(source))
            {
                if (archive.GetEntry("content/root.dat") == null)
                    throw new InvalidDataException("El contenedor no contiene content/root.dat. No se intentará modificarlo.");
            }
            tempDir = Path.Combine(Path.GetTempPath(), "CorelVersiones", Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(tempDir);
            compatFile = Path.Combine(tempDir, "reintento.cdr");
            try { File.Copy(source, compatFile, false); }
            catch { TryDeleteDirectory(tempDir); throw; }
        }

        private static void TryDeleteDirectory(string dir)
        {
            try
            {
                if (!string.IsNullOrWhiteSpace(dir) && Directory.Exists(dir))
                    Directory.Delete(dir, true);
            }
            catch { }
        }

        private static string SaveDiagnostic(string text)
        {
            string root = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "ImprentaBrian", "CorelVersiones", "Diagnosticos");
            Directory.CreateDirectory(root);
            string file = Path.Combine(root, "diagnostico_" + DateTime.Now.ToString("yyyyMMdd_HHmmss_fff") + "_" + Guid.NewGuid().ToString("N") + ".txt");
            File.WriteAllText(file, text, Encoding.UTF8);
            return file;
        }
    }
}
