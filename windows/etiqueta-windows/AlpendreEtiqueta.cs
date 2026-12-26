// Alpendre OS: etiqueta do computador para Windows (como a do Alpendre OS e a do Zorin).
// Mostra no canto de cima, à direita, junto do papel de parede (atrás das janelas):
//   NOME-DO-COMPUTADOR
//   Patrimônio: 000.000000000-0
//   IP: 10.0.0.15
//   Domínio: empresa.local
//   Usuário: Nome Completo (login)
//   Service Tag: ABC1234
// Os valores mostrados vêm de C:\ProgramData\Alpendre\info-maquina.conf (o mesmo
// formato do Alpendre OS). Atualiza a cada 10 segundos.
//
// Escrito em C# 5 para compilar com o csc.exe que já vem no Windows
// (.NET Framework 4), sem instalar nada: quem compila é o instalar-etiqueta-windows.ps1.
//
//   AlpendreEtiqueta.exe                  a etiqueta (o instalador põe para abrir no login de todos)
//   AlpendreEtiqueta.exe /patrimonio      janela para trocar o Patrimônio (pede administrador)
//   AlpendreEtiqueta.exe /gravar 1234567890123   grava o Patrimônio (como administrador)
//   AlpendreEtiqueta.exe /apagar          tira o Patrimônio (como administrador)
//   AlpendreEtiqueta.exe /todos           mostra numa janela como ficam todos os valores

using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Management;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Principal;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Alpendre Etiqueta")]
[assembly: AssemblyProduct("Alpendre Etiqueta")]
[assembly: AssemblyDescription("Etiqueta do computador no canto da área de trabalho")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]

namespace Alpendre
{
    static class Programa
    {
        public const string Titulo = "Patrimônio do computador";

        [STAThread]
        static int Main(string[] args)
        {
            string op = args.Length > 0 ? args[0].ToLowerInvariant().TrimStart('/', '-') : "";
            string valor = args.Length > 1 ? args[1] : "";

            if (op == "gravar" || op == "apagar")
                return Patrimonio.GravarComoAdmin(op == "apagar" ? "" : valor);

            if (op == "patrimonio" || op == "todos")
            {
                Nativo.DpiDoSistema();
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                if (op == "todos")
                {
                    MessageBox.Show(string.Join("\r\n", Dados.Linhas(Dados.Todos)), "Etiqueta do computador");
                    return 0;
                }
                return JanelaPatrimonio.Perguntar();
            }

            // a etiqueta: uma só por sessão de usuário
            bool nova;
            using (Mutex m = new Mutex(true, @"Local\AlpendreEtiqueta", out nova))
            {
                if (!nova) return 0;
                Nativo.DpiPorMonitor();
                Application.EnableVisualStyles();
                Application.Run(new Etiqueta());
                GC.KeepAlive(m);
            }
            return 0;
        }
    }

    // ---------------------------------------------------------------------------
    // Patrimônio: 13 números no formato 000.000000000-0, gravado em
    // C:\ProgramData\Alpendre\info-maquina-campo como "Patrimônio: 000.000000000-0"
    // ---------------------------------------------------------------------------
    static class Patrimonio
    {
        public static string Pasta
        {
            get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.CommonApplicationData), "Alpendre"); }
        }

        public static string Arquivo { get { return Path.Combine(Pasta, "info-maquina-campo"); } }

        // aceita só números, espaços, ponto e hífen; vazio = sem Patrimônio
        public static bool Formatar(string texto, out string formatado)
        {
            formatado = "";
            texto = (texto ?? "").Trim();
            if (texto.Length == 0) return true;
            if (!Regex.IsMatch(texto, @"^[0-9 .\-]+$")) return false;
            string n = new string(texto.Where(char.IsDigit).ToArray());
            if (n.Length != 13) return false;
            formatado = n.Substring(0, 3) + "." + n.Substring(3, 9) + "-" + n.Substring(12, 1);
            return true;
        }

        public static string Atual()
        {
            try
            {
                foreach (string l in File.ReadAllLines(Arquivo, Encoding.UTF8))
                {
                    Match m = Regex.Match(l, @"^\s*Patrim\S*:\s*(.*)$");
                    if (m.Success) return m.Groups[1].Value.Trim();
                }
            }
            catch { }
            return "";
        }

        public static bool EhAdmin()
        {
            using (WindowsIdentity id = WindowsIdentity.GetCurrent())
                return new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator);
        }

        // 0 = gravou; 1 = inválido; 2 = erro ao gravar; 3 = não é administrador
        public static int GravarComoAdmin(string valor)
        {
            string f;
            if (!Formatar(valor, out f)) return 1;
            if (!EhAdmin()) return 3;
            try
            {
                if (f.Length == 0)
                {
                    if (File.Exists(Arquivo)) File.Delete(Arquivo);
                }
                else
                {
                    Directory.CreateDirectory(Pasta);
                    File.WriteAllText(Arquivo, "Patrimônio: " + f + "\r\n", new UTF8Encoding(false));
                }
                return 0;
            }
            catch { return 2; }
        }
    }

    // janela para trocar o Patrimônio (o "alpendre-patrimonio" do Linux)
    class JanelaPatrimonio : Form
    {
        MaskedTextBox caixa;

        JanelaPatrimonio()
        {
            Text = Programa.Titulo;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            MinimizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            AutoScaleMode = AutoScaleMode.Font;
            Font = new Font("Segoe UI", 9f);
            ClientSize = new Size(440, 150);
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            Label texto = new Label();
            texto.Text = "Patrimônio deste computador, no formato 000.000000000-0 (digite só os números).\n" +
                         "Aparece na etiqueta do canto da tela, embaixo do nome do computador.\n" +
                         "Deixe em branco para tirar.";
            texto.SetBounds(14, 12, 412, 52);

            caixa = new MaskedTextBox();
            caixa.Mask = @"000\.000000000-0";
            caixa.TextMaskFormat = MaskFormat.ExcludePromptAndLiterals;
            caixa.CutCopyMaskFormat = MaskFormat.IncludeLiterals;
            caixa.Font = new Font("Consolas", 12f);
            caixa.SetBounds(14, 70, 200, 28);
            string atual = Patrimonio.Atual();
            caixa.Text = new string(atual.Where(char.IsDigit).ToArray());

            Button ok = new Button();
            ok.Text = "Gravar";
            ok.SetBounds(254, 110, 84, 28);
            ok.Click += delegate { Gravar(); };
            Button cancelar = new Button();
            cancelar.Text = "Cancelar";
            cancelar.DialogResult = DialogResult.Cancel;
            cancelar.SetBounds(344, 110, 84, 28);

            Controls.AddRange(new Control[] { texto, caixa, ok, cancelar });
            AcceptButton = ok;
            CancelButton = cancelar;
        }

        void Gravar()
        {
            string digitos = caixa.Text.Trim();
            string f;
            if (!Patrimonio.Formatar(digitos, out f))
            {
                MessageBox.Show(this, "Patrimônio incompleto. Ele tem 13 números, no formato 000.000000000-0.",
                    Programa.Titulo, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }

            int r;
            if (Patrimonio.EhAdmin())
            {
                r = Patrimonio.GravarComoAdmin(f);
            }
            else
            {
                // pede a senha de administrador (UAC) e grava com outra cópia do programa
                try
                {
                    ProcessStartInfo psi = new ProcessStartInfo(Application.ExecutablePath,
                        f.Length == 0 ? "/apagar" : "/gravar " + f);
                    psi.Verb = "runas";
                    psi.UseShellExecute = true;
                    using (Process p = Process.Start(psi))
                    {
                        p.WaitForExit();
                        r = p.ExitCode;
                    }
                }
                catch (Win32Exception)
                {
                    r = 3;
                }
            }

            if (r == 0)
            {
                MessageBox.Show(this, f.Length == 0
                        ? "Pronto: o Patrimônio saiu da etiqueta."
                        : "Pronto: Patrimônio " + f + ".\nAparece na etiqueta em até 10 segundos.",
                    Programa.Titulo, MessageBoxButtons.OK, MessageBoxIcon.Information);
                DialogResult = DialogResult.OK;
                Close();
            }
            else
            {
                MessageBox.Show(this, "Não deu para gravar (senha cancelada ou sem permissão de administrador).",
                    Programa.Titulo, MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        public static int Perguntar()
        {
            using (JanelaPatrimonio j = new JanelaPatrimonio())
                return j.ShowDialog() == DialogResult.OK ? 0 : 1;
        }
    }

    // ---------------------------------------------------------------------------
    // Os valores da etiqueta (os mesmos nomes do alpendre-info-maquina do Linux)
    // ---------------------------------------------------------------------------
    static class Dados
    {
        public static readonly string[] Todos = {
            "campo", "usuario", "sistema", "modelo", "serie", "processador", "memoria", "disco",
            "ligado", "ip", "mac", "gateway", "dns", "dominio", "kernel" };

        static readonly CultureInfo Br = new CultureInfo("pt-BR");

        // o que muda pouco é lido no máximo a cada 5 minutos (WMI e o nome do usuário)
        static DateTime lidoEm = DateTime.MinValue;
        static string dominio, fabricante, modelo, serie, nomeCompleto;

        static void LerDevagar()
        {
            if ((DateTime.UtcNow - lidoEm).TotalMinutes < 5) return;
            lidoEm = DateTime.UtcNow;
            try
            {
                using (ManagementObjectSearcher s = new ManagementObjectSearcher(
                    "SELECT PartOfDomain, Domain, Manufacturer, Model FROM Win32_ComputerSystem"))
                    foreach (ManagementObject o in s.Get())
                    {
                        dominio = (o["PartOfDomain"] is bool && (bool)o["PartOfDomain"]) ? Texto(o["Domain"]).ToLowerInvariant() : "";
                        fabricante = Texto(o["Manufacturer"]);
                        modelo = Texto(o["Model"]);
                    }
                if (Regex.IsMatch(fabricante ?? "", "^lenovo$", RegexOptions.IgnoreCase))
                    using (ManagementObjectSearcher s = new ManagementObjectSearcher("SELECT Version FROM Win32_ComputerSystemProduct"))
                        foreach (ManagementObject o in s.Get())
                        {
                            string v = Texto(o["Version"]);
                            if (!Ruim(v)) modelo = v;
                        }
                using (ManagementObjectSearcher s = new ManagementObjectSearcher("SELECT SerialNumber FROM Win32_BIOS"))
                    foreach (ManagementObject o in s.Get())
                        serie = Texto(o["SerialNumber"]);
            }
            catch { }
            if (string.IsNullOrEmpty(nomeCompleto)) nomeCompleto = Nativo.NomeCompleto();
        }

        static string Texto(object o)
        {
            return o == null ? "" : Regex.Replace(o.ToString(), @"\s+", " ").Trim();
        }

        static bool Ruim(string v)
        {
            if (string.IsNullOrEmpty(v)) return true;
            string[] ruins = { "To Be Filled By O.E.M.", "To be filled by O.E.M.", "System Product Name",
                "System manufacturer", "System Serial Number", "Default string", "Not Specified", "None",
                "0", "Unknown", "Not Applicable" };
            return ruins.Contains(v) || v.StartsWith("0000000");
        }

        public static List<string> Configuradas()
        {
            string[] arquivos = {
                Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), @"Alpendre\info-maquina.conf"),
                Path.Combine(Patrimonio.Pasta, "info-maquina.conf") };
            foreach (string a in arquivos)
            {
                try
                {
                    if (!File.Exists(a)) continue;
                    return File.ReadAllLines(a, Encoding.UTF8)
                        .Select(l => l.Trim().TrimStart('\uFEFF'))
                        .Where(l => l.Length > 0 && !l.StartsWith("#"))
                        .ToList();
                }
                catch { }
            }
            return new List<string> { "campo", "ip", "dominio" };
        }

        public static List<string> Linhas(IEnumerable<string> valores)
        {
            List<string> r = new List<string>();
            r.Add(Environment.MachineName);
            LerDevagar();
            foreach (string linha in valores)
            {
                string chave = linha.Split(new[] { ' ', '\t' }, 2)[0].ToLowerInvariant();
                try
                {
                    if (chave == "texto")
                    {
                        string resto = linha.Substring(5).Trim();
                        if (resto.Length > 0) r.Add(resto);
                    }
                    else
                    {
                        r.AddRange(Valor(chave));
                    }
                }
                catch { }
            }
            return r;
        }

        static IEnumerable<string> Valor(string chave)
        {
            switch (chave)
            {
                case "campo":
                    string p = Patrimonio.Atual();
                    if (p.Length > 0) yield return "Patrimônio: " + p;
                    break;
                case "ip":
                    List<string> ips = Rede.Ips();
                    if (ips.Count == 0) yield return "IP: sem rede";
                    foreach (string ip in ips) yield return "IP: " + ip;
                    break;
                case "dominio":
                    if (!string.IsNullOrEmpty(dominio)) yield return "Domínio: " + dominio;
                    break;
                case "usuario":
                    string login = Environment.UserName;
                    string nome = nomeCompleto;
                    if (!string.IsNullOrEmpty(nome) && !string.Equals(nome, login, StringComparison.OrdinalIgnoreCase))
                        yield return "Usuário: " + nome + " (" + login + ")";
                    else
                        yield return "Usuário: " + login;
                    break;
                case "serie":
                    if (!Ruim(serie))
                        yield return (Regex.IsMatch(fabricante ?? "", "^Dell", RegexOptions.IgnoreCase) ? "Service Tag: " : "Nº de série: ") + serie;
                    break;
                case "sistema":
                    yield return "Sistema: " + Sistema();
                    break;
                case "modelo":
                    if (!Ruim(modelo))
                    {
                        string fab = Regex.Replace(fabricante ?? "", @"(,? Inc\.?| Corporation| Computer)$", "");
                        if (Regex.IsMatch(fab, "^lenovo$", RegexOptions.IgnoreCase)) fab = "Lenovo";
                        if (Ruim(fab) || modelo.StartsWith(fab, StringComparison.OrdinalIgnoreCase))
                            yield return "Modelo: " + modelo;
                        else
                            yield return "Modelo: " + fab + " " + modelo;
                    }
                    break;
                case "processador":
                    string cpu = Registro(@"HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString");
                    if (cpu.Length > 0)
                    {
                        cpu = Regex.Replace(cpu, @"\((R|r|TM|tm|Tm)\)", "");
                        cpu = Regex.Replace(cpu, @" CPU( |$)", " ");
                        cpu = Regex.Replace(cpu, @" @ .*$", "");
                        cpu = Regex.Replace(cpu, @" [0-9]+-Core Processor$| Processor$| with Radeon.*$", "");
                        yield return "Processador: " + Texto(cpu);
                    }
                    break;
                case "memoria":
                    ulong total, livre;
                    if (Nativo.Memoria(out total, out livre))
                    {
                        double gb = 1024.0 * 1024 * 1024;
                        string uso = ((total - livre) / gb).ToString("0.0", Br);
                        if (uso.EndsWith(",0")) uso = uso.Substring(0, uso.Length - 2);
                        yield return "Memória: " + uso + " de " + (total / gb).ToString("0", Br) + " GB em uso";
                    }
                    break;
                case "disco":
                    DriveInfo d = new DriveInfo(Path.GetPathRoot(Environment.SystemDirectory));
                    yield return "Disco: " + (d.AvailableFreeSpace / 1e9).ToString("0", Br) + " GB livres de " +
                                 (d.TotalSize / 1e9).ToString("0", Br) + " GB";
                    break;
                case "ligado":
                    yield return Ligado(Nativo.Ligado());
                    break;
                case "mac":
                    string mac = Rede.Mac();
                    if (mac.Length > 0) yield return "MAC: " + mac;
                    break;
                case "gateway":
                    string gw = Rede.Gateway();
                    if (gw.Length > 0) yield return "Gateway: " + gw;
                    break;
                case "dns":
                    string dns = Rede.Dns();
                    if (dns.Length > 0) yield return "DNS: " + dns;
                    break;
                case "kernel":
                case "versao":
                    string build = Registro(@"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "CurrentBuild");
                    string ubr = Registro(@"SOFTWARE\Microsoft\Windows NT\CurrentVersion", "UBR");
                    Version v = Environment.OSVersion.Version;
                    yield return "Versão do Windows: " + v.Major + "." + v.Minor + "." +
                                 (build.Length > 0 ? build : v.Build.ToString()) + (ubr.Length > 0 ? "." + ubr : "");
                    break;
            }
        }

        static string Sistema()
        {
            const string chave = @"SOFTWARE\Microsoft\Windows NT\CurrentVersion";
            string nome = Registro(chave, "ProductName");
            if (nome.Length == 0) nome = "Windows";
            int build;
            // o Windows 11 ainda diz "Windows 10" no registro
            if (int.TryParse(Registro(chave, "CurrentBuild"), out build) && build >= 22000)
                nome = nome.Replace("Windows 10", "Windows 11");
            string versao = Registro(chave, "DisplayVersion");
            if (versao.Length == 0) versao = Registro(chave, "ReleaseId");
            return versao.Length > 0 ? nome + " " + versao : nome;
        }

        public static string Ligado(ulong ms)
        {
            ulong s = ms / 1000, d = s / 86400, h = s % 86400 / 3600, m = s % 3600 / 60;
            if (d > 0) return "Ligado há " + (d == 1 ? "1 dia" : d + " dias") + " e " + h + " h";
            if (h > 0) return "Ligado há " + h + " h " + m + " min";
            return "Ligado há " + m + " min";
        }

        static string Registro(string chave, string nome)
        {
            try
            {
                using (RegistryKey baseKey = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry64))
                using (RegistryKey k = baseKey.OpenSubKey(chave))
                {
                    object v = k == null ? null : k.GetValue(nome);
                    return Texto(v);
                }
            }
            catch { return ""; }
        }
    }

    // placas de rede: a principal é a que tem gateway e a menor métrica
    static class Rede
    {
        static readonly string[] virtuais = {
            "virtual", "vmware", "virtualbox", "hyper-v", "vethernet", "wsl", "docker", "loopback",
            "pseudo", "teredo", "isatap", "bluetooth" };

        static bool EhVirtual(NetworkInterface n)
        {
            string t = (n.Name + " " + n.Description).ToLowerInvariant();
            return virtuais.Any(v => t.Contains(v));
        }

        static IEnumerable<IPAddress> Ipv4(IEnumerable<IPAddress> lista)
        {
            return lista.Where(a => a.AddressFamily == AddressFamily.InterNetwork && !a.Equals(IPAddress.Any));
        }

        static string GatewayDe(NetworkInterface n)
        {
            try
            {
                IPAddress g = Ipv4(n.GetIPProperties().GatewayAddresses.Select(x => x.Address)).FirstOrDefault();
                return g == null ? "" : g.ToString();
            }
            catch { return ""; }
        }

        static int Metrica(NetworkInterface n)
        {
            try
            {
                IPv4InterfaceProperties p = n.GetIPProperties().GetIPv4Properties();
                return p == null ? int.MaxValue : p.Index;
            }
            catch { return int.MaxValue; }
        }

        // ativas, sem as virtuais; primeiro as que têm gateway
        static List<NetworkInterface> Placas()
        {
            NetworkInterface[] todas;
            try { todas = NetworkInterface.GetAllNetworkInterfaces(); }
            catch { return new List<NetworkInterface>(); }
            return todas
                .Where(n => n.OperationalStatus == OperationalStatus.Up &&
                            n.NetworkInterfaceType != NetworkInterfaceType.Loopback &&
                            n.NetworkInterfaceType != NetworkInterfaceType.Tunnel &&
                            !EhVirtual(n))
                .OrderBy(n => GatewayDe(n).Length > 0 ? 0 : 1)
                .ThenBy(n => Nativo.MetricaDaRota(n))
                .ThenBy(n => Metrica(n))
                .ToList();
        }

        static NetworkInterface Principal()
        {
            return Placas().FirstOrDefault(n => GatewayDe(n).Length > 0);
        }

        public static List<string> Ips()
        {
            List<string> r = new List<string>();
            foreach (NetworkInterface n in Placas())
            {
                try
                {
                    foreach (UnicastIPAddressInformation u in n.GetIPProperties().UnicastAddresses)
                    {
                        if (u.Address.AddressFamily != AddressFamily.InterNetwork) continue;
                        string ip = u.Address.ToString();
                        if (ip.StartsWith("169.254.") || ip.StartsWith("127.") || r.Contains(ip)) continue;
                        r.Add(ip);
                    }
                }
                catch { }
            }
            return r.Take(3).ToList();
        }

        public static string Mac()
        {
            NetworkInterface n = Principal() ?? Placas().FirstOrDefault(x => x.NetworkInterfaceType == NetworkInterfaceType.Ethernet);
            if (n == null) return "";
            byte[] b = n.GetPhysicalAddress().GetAddressBytes();
            return b.Length == 0 ? "" : string.Join(":", b.Select(x => x.ToString("X2")));
        }

        public static string Gateway()
        {
            NetworkInterface n = Principal();
            return n == null ? "" : GatewayDe(n);
        }

        public static string Dns()
        {
            NetworkInterface n = Principal();
            if (n == null) return "";
            try
            {
                return string.Join(", ", Ipv4(n.GetIPProperties().DnsAddresses)
                    .Select(a => a.ToString()).Where(a => !a.StartsWith("127.")).Distinct().Take(2));
            }
            catch { return ""; }
        }
    }

    // ---------------------------------------------------------------------------
    // A etiqueta: janela transparente, sem borda, que não recebe clique nem foco,
    // não aparece na barra de tarefas nem no Alt+Tab e fica atrás das janelas.
    // ---------------------------------------------------------------------------
    public class Etiqueta : Form
    {
        const int Intervalo = 10; // segundos
        const int Margem = 24;    // pixels a 100%

        System.Windows.Forms.Timer relogio;
        string desenhado;
        bool naFrente;            // na frente só enquanto a área de trabalho está em foco (Win+D)
        Nativo.WinEventDelegate aoMudarFoco;
        IntPtr gancho;

        public Etiqueta()
        {
            FormBorderStyle = FormBorderStyle.None;
            ShowInTaskbar = false;
            StartPosition = FormStartPosition.Manual;
            Text = "Alpendre Etiqueta";

            relogio = new System.Windows.Forms.Timer();
            relogio.Interval = Intervalo * 1000;
            relogio.Tick += delegate { Atualizar(false); };
            SystemEvents.DisplaySettingsChanged += delegate { Atualizar(true); };
            SystemEvents.UserPreferenceChanged += delegate { Atualizar(true); };
        }

        protected override CreateParams CreateParams
        {
            get
            {
                CreateParams cp = base.CreateParams;
                cp.ExStyle |= Nativo.WS_EX_LAYERED | Nativo.WS_EX_TRANSPARENT | Nativo.WS_EX_TOOLWINDOW | Nativo.WS_EX_NOACTIVATE;
                return cp;
            }
        }

        protected override bool ShowWithoutActivation { get { return true; } }

        protected override void OnLoad(EventArgs e)
        {
            base.OnLoad(e);
            aoMudarFoco = FocoMudou;
            gancho = Nativo.SetWinEventHook(Nativo.EVENT_SYSTEM_FOREGROUND, Nativo.EVENT_SYSTEM_FOREGROUND,
                IntPtr.Zero, aoMudarFoco, 0, 0, Nativo.WINEVENT_OUTOFCONTEXT);
            Atualizar(true);
            Nativo.ParaOFundo(Handle, false);
            relogio.Start();
        }

        protected override void OnFormClosed(FormClosedEventArgs e)
        {
            if (gancho != IntPtr.Zero) Nativo.UnhookWinEvent(gancho);
            base.OnFormClosed(e);
        }

        // Win+D e clique na área de trabalho: a área de trabalho vem para a frente e
        // cobriria a etiqueta; então ela sobe junto, e volta para o fundo quando outra
        // janela ganha o foco.
        void FocoMudou(IntPtr hook, uint ev, IntPtr hwnd, int obj, int filho, uint thread, uint tempo)
        {
            bool desktop = Nativo.EhAreaDeTrabalho(hwnd);
            if (desktop == naFrente) return;
            naFrente = desktop;
            Nativo.ParaOFundo(Handle, desktop);
        }

        protected override void WndProc(ref Message m)
        {
            if (m.Msg == Nativo.WM_WINDOWPOSCHANGING && !naFrente)
            {
                Nativo.WINDOWPOS wp = (Nativo.WINDOWPOS)Marshal.PtrToStructure(m.LParam, typeof(Nativo.WINDOWPOS));
                wp.hwndInsertAfter = Nativo.HWND_BOTTOM;
                wp.flags &= ~Nativo.SWP_NOZORDER;
                Marshal.StructureToPtr(wp, m.LParam, false);
            }
            else if (m.Msg == Nativo.WM_DPICHANGED || m.Msg == Nativo.WM_DISPLAYCHANGE)
            {
                BeginInvoke(new Action(delegate { Atualizar(true); }));
            }
            base.WndProc(ref m);
        }

        void Atualizar(bool forcar)
        {
            try
            {
                List<string> linhas = Dados.Linhas(Dados.Configuradas());
                Rectangle area = Screen.PrimaryScreen.WorkingArea;
                int dpi = Nativo.DpiPrincipal();
                string chave = string.Join("\n", linhas) + "|" + area + "|" + dpi;
                if (!forcar && chave == desenhado) return;
                desenhado = chave;
                Desenhar(linhas, area, dpi);
            }
            catch { }
        }

        void Desenhar(List<string> linhas, Rectangle area, int dpi)
        {
            int folga;
            using (Bitmap bmp = Renderizar(linhas, dpi, out folga))
            {
                int margem = (int)Math.Round(Margem * dpi / 96f);
                Point onde = new Point(area.Right - bmp.Width - margem + folga, area.Top + margem - folga);
                Nativo.MostrarComAlfa(this, bmp, onde);
            }
            if (!Visible) Show();
        }

        // o texto branco com sombra, alinhado à direita, em fundo transparente
        public static Bitmap Renderizar(List<string> linhas, int dpi, out int folga)
        {
            float escala = dpi / 96f;
            FontFamily familia;
            try { familia = new FontFamily("Segoe UI"); }
            catch { familia = FontFamily.GenericSansSerif; }
            FontStyle estilo = FontStyle.Bold;
            float tamNome = 17f * dpi / 72f, tamResto = 11f * dpi / 72f; // pontos -> pixels
            folga = (int)Math.Ceiling(4 * escala);

            List<GraphicsPath> caminhos = new List<GraphicsPath>();
            List<float> alturas = new List<float>();
            float largura = 0, altura = 0;
            for (int i = 0; i < linhas.Count; i++)
            {
                float tam = i == 0 ? tamNome : tamResto;
                GraphicsPath gp = new GraphicsPath();
                gp.AddString(linhas[i], familia, (int)estilo, tam, PointF.Empty, StringFormat.GenericTypographic);
                caminhos.Add(gp);
                float alt = tam * familia.GetLineSpacing(estilo) / familia.GetEmHeight(estilo);
                alturas.Add(alt);
                largura = Math.Max(largura, gp.GetBounds().Right);
                altura += alt;
            }

            int w = Math.Max(1, (int)Math.Ceiling(largura + 2 * folga));
            int h = Math.Max(1, (int)Math.Ceiling(altura + 2 * folga));
            Bitmap bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb);
            using (Graphics g = Graphics.FromImage(bmp))
            using (SolidBrush branco = new SolidBrush(Color.White))
            using (SolidBrush sombra = new SolidBrush(Color.FromArgb(215, 0, 0, 0)))
            using (Pen borrao = new Pen(Color.FromArgb(70, 0, 0, 0), 3 * escala))
            {
                g.Clear(Color.Transparent);
                g.SmoothingMode = SmoothingMode.AntiAlias;
                g.TextRenderingHint = TextRenderingHint.AntiAlias;
                borrao.LineJoin = LineJoin.Round;
                float y = folga, d = Math.Max(1f, escala);
                for (int i = 0; i < caminhos.Count; i++)
                {
                    GraphicsPath gp = caminhos[i];
                    float x = w - folga - gp.GetBounds().Right; // alinhado à direita
                    using (Matrix mSombra = new Matrix())
                    using (Matrix mTexto = new Matrix())
                    using (GraphicsPath s = (GraphicsPath)gp.Clone())
                    {
                        mSombra.Translate(x + d, y + d);
                        mTexto.Translate(x, y);
                        s.Transform(mSombra);
                        g.DrawPath(borrao, s);
                        g.FillPath(sombra, s);
                        gp.Transform(mTexto);
                        g.FillPath(branco, gp);
                    }
                    y += alturas[i];
                }
            }
            foreach (GraphicsPath gp in caminhos) gp.Dispose();
            return bmp;
        }
    }

    // ---------------------------------------------------------------------------
    // Chamadas do Windows
    // ---------------------------------------------------------------------------
    static class Nativo
    {
        public const int WS_EX_LAYERED = 0x80000, WS_EX_TRANSPARENT = 0x20, WS_EX_TOOLWINDOW = 0x80,
            WS_EX_NOACTIVATE = 0x8000000;
        public const int WM_WINDOWPOSCHANGING = 0x46, WM_DISPLAYCHANGE = 0x7E, WM_DPICHANGED = 0x2E0;
        public const uint SWP_NOZORDER = 0x4, SWP_NOSIZE = 0x1, SWP_NOMOVE = 0x2, SWP_NOACTIVATE = 0x10;
        public static readonly IntPtr HWND_BOTTOM = new IntPtr(1), HWND_TOPMOST = new IntPtr(-1),
            HWND_NOTOPMOST = new IntPtr(-2);
        public const uint EVENT_SYSTEM_FOREGROUND = 3, WINEVENT_OUTOFCONTEXT = 0;

        [StructLayout(LayoutKind.Sequential)]
        public struct WINDOWPOS
        {
            public IntPtr hwnd, hwndInsertAfter;
            public int x, y, cx, cy;
            public uint flags;
        }

        [StructLayout(LayoutKind.Sequential)] struct PONTO { public int x, y; }
        [StructLayout(LayoutKind.Sequential)] struct TAMANHO { public int cx, cy; }
        [StructLayout(LayoutKind.Sequential, Pack = 1)]
        struct BLENDFUNCTION { public byte BlendOp, BlendFlags, SourceConstantAlpha, AlphaFormat; }

        [StructLayout(LayoutKind.Sequential)]
        struct MEMORYSTATUSEX
        {
            public uint dwLength, dwMemoryLoad;
            public ulong ullTotalPhys, ullAvailPhys, ullTotalPageFile, ullAvailPageFile,
                ullTotalVirtual, ullAvailVirtual, ullAvailExtendedVirtual;
        }

        public delegate void WinEventDelegate(IntPtr hook, uint ev, IntPtr hwnd, int obj, int filho, uint thread, uint tempo);

        [DllImport("user32.dll")] public static extern IntPtr SetWinEventHook(uint min, uint max, IntPtr mod, WinEventDelegate f, uint pid, uint tid, uint flags);
        [DllImport("user32.dll")] public static extern bool UnhookWinEvent(IntPtr hook);
        [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr hwnd, IntPtr depois, int x, int y, int cx, int cy, uint flags);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetClassName(IntPtr hwnd, StringBuilder s, int max);
        [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern IntPtr FindWindowEx(IntPtr pai, IntPtr depois, string classe, string titulo);
        [DllImport("user32.dll")] static extern IntPtr GetDC(IntPtr hwnd);
        [DllImport("user32.dll")] static extern int ReleaseDC(IntPtr hwnd, IntPtr dc);
        [DllImport("user32.dll")] static extern bool UpdateLayeredWindow(IntPtr hwnd, IntPtr dcTela, ref PONTO pos, ref TAMANHO tam, IntPtr dc, ref PONTO origem, int chave, ref BLENDFUNCTION blend, int flags);
        [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
        [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr valor);
        [DllImport("user32.dll")] static extern IntPtr MonitorFromPoint(PONTO p, uint flags);
        [DllImport("shcore.dll")] static extern int GetDpiForMonitor(IntPtr monitor, int tipo, out uint x, out uint y);
        [DllImport("gdi32.dll")] static extern IntPtr CreateCompatibleDC(IntPtr dc);
        [DllImport("gdi32.dll")] static extern bool DeleteDC(IntPtr dc);
        [DllImport("gdi32.dll")] static extern IntPtr SelectObject(IntPtr dc, IntPtr obj);
        [DllImport("gdi32.dll")] static extern bool DeleteObject(IntPtr obj);
        [DllImport("gdi32.dll")] static extern int GetDeviceCaps(IntPtr dc, int indice);
        [DllImport("kernel32.dll")] static extern bool GlobalMemoryStatusEx(ref MEMORYSTATUSEX m);
        [DllImport("kernel32.dll")] static extern ulong GetTickCount64();
        [DllImport("secur32.dll", CharSet = CharSet.Unicode)] static extern bool GetUserNameEx(int formato, StringBuilder nome, ref uint tamanho);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)] static extern int NetUserGetInfo(string servidor, string usuario, int nivel, out IntPtr buf);
        [DllImport("netapi32.dll")] static extern int NetApiBufferFree(IntPtr buf);
        [DllImport("iphlpapi.dll")] static extern int GetBestInterface(uint destino, out uint indice);

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct USER_INFO_10 { public string nome, comentario, comentarioUsuario, nomeCompleto; }

        public static void DpiDoSistema()
        {
            try { SetProcessDPIAware(); } catch { }
        }

        public static void DpiPorMonitor()
        {
            try { if (SetProcessDpiAwarenessContext(new IntPtr(-4))) return; } catch { } // Windows 10 1703+
            DpiDoSistema();
        }

        public static int DpiPrincipal()
        {
            try
            {
                PONTO p = new PONTO();
                IntPtr mon = MonitorFromPoint(p, 1); // MONITOR_DEFAULTTOPRIMARY
                uint x, y;
                if (GetDpiForMonitor(mon, 0, out x, out y) == 0 && y > 0) return (int)y;
            }
            catch { }
            IntPtr dc = GetDC(IntPtr.Zero);
            try { return Math.Max(96, GetDeviceCaps(dc, 90)); } // LOGPIXELSY
            finally { ReleaseDC(IntPtr.Zero, dc); }
        }

        public static void MostrarComAlfa(Form f, Bitmap bmp, Point onde)
        {
            IntPtr tela = GetDC(IntPtr.Zero);
            IntPtr dc = CreateCompatibleDC(tela);
            IntPtr hbmp = bmp.GetHbitmap(Color.FromArgb(0));
            IntPtr antigo = SelectObject(dc, hbmp);
            try
            {
                PONTO pos = new PONTO { x = onde.X, y = onde.Y };
                PONTO origem = new PONTO();
                TAMANHO tam = new TAMANHO { cx = bmp.Width, cy = bmp.Height };
                BLENDFUNCTION b = new BLENDFUNCTION { BlendOp = 0, BlendFlags = 0, SourceConstantAlpha = 255, AlphaFormat = 1 };
                UpdateLayeredWindow(f.Handle, tela, ref pos, ref tam, dc, ref origem, 0, ref b, 2); // ULW_ALPHA
            }
            finally
            {
                SelectObject(dc, antigo);
                DeleteObject(hbmp);
                DeleteDC(dc);
                ReleaseDC(IntPtr.Zero, tela);
            }
        }

        // a área de trabalho é a janela Progman ou uma WorkerW com os ícones dentro
        public static bool EhAreaDeTrabalho(IntPtr hwnd)
        {
            if (hwnd == IntPtr.Zero) return false;
            StringBuilder s = new StringBuilder(64);
            GetClassName(hwnd, s, s.Capacity);
            string c = s.ToString();
            if (c == "Progman") return true;
            return c == "WorkerW" && FindWindowEx(hwnd, IntPtr.Zero, "SHELLDLL_DefView", null) != IntPtr.Zero;
        }

        public static void ParaOFundo(IntPtr hwnd, bool naFrente)
        {
            uint fl = SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE;
            if (naFrente)
            {
                SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, fl);
            }
            else
            {
                SetWindowPos(hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, fl);
                SetWindowPos(hwnd, HWND_BOTTOM, 0, 0, 0, 0, fl);
            }
        }

        public static bool Memoria(out ulong total, out ulong livre)
        {
            MEMORYSTATUSEX m = new MEMORYSTATUSEX();
            m.dwLength = (uint)Marshal.SizeOf(typeof(MEMORYSTATUSEX));
            bool ok = GlobalMemoryStatusEx(ref m);
            total = m.ullTotalPhys;
            livre = m.ullAvailPhys;
            return ok && total > 0;
        }

        public static ulong Ligado() { return GetTickCount64(); }

        // a placa que o Windows usa para sair para a internet vem primeiro
        public static int MetricaDaRota(NetworkInterface n)
        {
            try
            {
                uint indice;
                if (GetBestInterface(0x01010101, out indice) == 0) // 1.1.1.1
                {
                    IPv4InterfaceProperties p = n.GetIPProperties().GetIPv4Properties();
                    if (p != null && p.Index == indice) return 0;
                }
            }
            catch { }
            return 1;
        }

        // nome completo: do AD (usuário do domínio) ou da conta local
        public static string NomeCompleto()
        {
            try
            {
                uint tam = 256;
                StringBuilder s = new StringBuilder((int)tam);
                if (GetUserNameEx(3, s, ref tam) && s.Length > 0) return s.ToString().Trim(); // NameDisplay
            }
            catch { }
            try
            {
                IntPtr buf;
                if (NetUserGetInfo(null, Environment.UserName, 10, out buf) == 0)
                {
                    try
                    {
                        USER_INFO_10 u = (USER_INFO_10)Marshal.PtrToStructure(buf, typeof(USER_INFO_10));
                        if (!string.IsNullOrEmpty(u.nomeCompleto)) return u.nomeCompleto.Trim();
                    }
                    finally { NetApiBufferFree(buf); }
                }
            }
            catch { }
            return "";
        }
    }
}
