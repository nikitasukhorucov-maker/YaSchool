using System.Diagnostics;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

namespace YaSchool.Windows;

internal static class Program
{
    [STAThread]
    static void Main()
    {
        ApplicationConfiguration.Initialize();
        Application.Run(new MainForm());
    }
}

internal sealed class MainForm : Form
{
    private const string DefaultUrl = "https://yaschool-demo.onrender.com/";
    private readonly TextBox address = new() { Dock = DockStyle.Fill, Text = DefaultUrl };
    private readonly WebView2 browser = new() { Dock = DockStyle.Fill };
    private readonly Label status = new() { AutoSize = true, Text = "Подключение к YaSchool…" };
    private readonly Button go = new() { Text = "Открыть", AutoSize = true };
    private readonly Button reload = new() { Text = "Обновить", AutoSize = true };

    public MainForm()
    {
        Text = "YaSchool";
        Width = 1280;
        Height = 820;
        MinimumSize = new Size(800, 560);
        StartPosition = FormStartPosition.CenterScreen;
        BackColor = Color.FromArgb(245, 247, 251);

        var header = new TableLayoutPanel { Dock = DockStyle.Top, Height = 54, Padding = new Padding(10, 8, 10, 8), ColumnCount = 4 };
        header.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
        var title = new Label { Text = "YaSchool", AutoSize = true, Font = new Font("Segoe UI", 15, FontStyle.Bold), ForeColor = Color.FromArgb(30, 45, 80), Anchor = AnchorStyles.Left };
        header.Controls.Add(title, 0, 0);
        header.Controls.Add(address, 1, 0);
        header.Controls.Add(go, 2, 0);
        header.Controls.Add(reload, 3, 0);
        Controls.Add(browser);
        Controls.Add(header);
        var footer = new Panel { Dock = DockStyle.Bottom, Height = 26, Padding = new Padding(10, 3, 10, 3) };
        footer.Controls.Add(status);
        Controls.Add(footer);

        go.Click += (_, _) => Navigate();
        reload.Click += (_, _) => browser.Reload();
        address.KeyDown += (_, e) => { if (e.KeyCode == Keys.Enter) { Navigate(); e.SuppressKeyPress = true; } };
        Shown += async (_, _) => await InitializeBrowser();
    }

    private async Task InitializeBrowser()
    {
        try
        {
            await browser.EnsureCoreWebView2Async();
            browser.CoreWebView2.Settings.AreDevToolsEnabled = false;
            browser.CoreWebView2.Settings.AreDefaultContextMenusEnabled = true;
            browser.CoreWebView2.NavigationStarting += (_, e) =>
            {
                if (!Uri.TryCreate(e.Uri, UriKind.Absolute, out var target)) { e.Cancel = true; return; }
                if (target.Scheme != Uri.UriSchemeHttps)
                {
                    e.Cancel = true;
                    status.Text = "Разрешено только защищённое HTTPS-подключение.";
                    return;
                }
                if (!string.Equals(target.Host, new Uri(address.Text).Host, StringComparison.OrdinalIgnoreCase))
                {
                    e.Cancel = true;
                    try { Process.Start(new ProcessStartInfo(target.AbsoluteUri) { UseShellExecute = true }); } catch { }
                }
            };
            browser.CoreWebView2.NavigationCompleted += (_, e) =>
                status.Text = e.IsSuccess ? "Подключено к YaSchool" : "Не удалось загрузить сервер. Проверьте интернет и повторите.";
            Navigate();
        }
        catch (Exception ex)
        {
            status.Text = "Не удалось запустить встроенный браузер. Установите Microsoft Edge WebView2 Runtime.";
            MessageBox.Show(this, ex.Message, "YaSchool", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
    }

    private void Navigate()
    {
        if (browser.CoreWebView2 is null) return;
        if (!Uri.TryCreate(address.Text.Trim(), UriKind.Absolute, out var uri) || uri.Scheme != Uri.UriSchemeHttps || string.IsNullOrWhiteSpace(uri.Host))
        {
            MessageBox.Show(this, "Введите полный HTTPS-адрес сервера.", "YaSchool", MessageBoxButtons.OK, MessageBoxIcon.Information);
            return;
        }
        address.Text = uri.AbsoluteUri;
        browser.CoreWebView2.Navigate(uri.AbsoluteUri);
        status.Text = "Загрузка YaSchool…";
    }
}