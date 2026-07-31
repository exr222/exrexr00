using System;
using System.IO;
using System.Net.Http;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Drawing;
using System.Diagnostics;
using System.IO.Compression;

namespace DashCore
{
    public class BootstrapperForm : Form
    {
        private ProgressBar progressBar;
        private Label lblStatus;
        private Label lblMBStatus;
        private Button btnCancel;

        private string targetDir;
        private string zipPath;
        private string tempZipPath;
        private string extractDir;

        private const string PythonDownloadUrl = "https://www.python.org/ftp/python/3.12.1/python-3.12.1-embed-amd64.zip";
        private const string PipDownloadUrl = "https://bootstrap.pypa.com/get-pip.py";
        private CancellationTokenSource? cts;

        public BootstrapperForm()
        {
            // Set up isolation paths
            string appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            targetDir = Path.Combine(appData, "DashCore_System");
            if (!Directory.Exists(targetDir))
            {
                Directory.CreateDirectory(targetDir);
            }

            zipPath = Path.Combine(targetDir, "python_embed.zip");
            tempZipPath = zipPath + ".tmp";
            extractDir = Path.Combine(targetDir, "python_engine");

            InitializeForm();
        }

        private void InitializeForm()
        {
            this.Size = new Size(550, 220);
            this.Text = "DashCore - Bootstrapping Embedded Python Engine";
            this.FormBorderStyle = FormBorderStyle.FixedDialog;
            this.MaximizeBox = false;
            this.MinimizeBox = false;
            this.StartPosition = FormStartPosition.CenterScreen;
            this.BackColor = Color.FromArgb(15, 23, 42); // Flat Dark Theme Match

            progressBar = new ProgressBar
            {
                Location = new Point(30, 70),
                Size = new Size(470, 25),
                Style = ProgressBarStyle.Continuous
            };

            lblStatus = new Label
            {
                Text = "Setting up clean isolated worker backend...",
                Location = new Point(30, 25),
                Size = new Size(470, 20),
                ForeColor = Color.FromArgb(248, 250, 252),
                Font = new Font("Segoe UI", 10F, FontStyle.Bold)
            };

            lblMBStatus = new Label
            {
                Text = "Checking existing files...",
                Location = new Point(30, 110),
                Size = new Size(300, 20),
                ForeColor = Color.FromArgb(148, 163, 184),
                Font = new Font("Segoe UI", 9F)
            };

            btnCancel = new Button
            {
                Text = "Cancel",
                Location = new Point(400, 130),
                Size = new Size(100, 30),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(59, 130, 246),
                ForeColor = Color.White
            };
            btnCancel.FlatAppearance.BorderColor = Color.FromArgb(37, 99, 235);
            btnCancel.Click += BtnCancel_Click;

            this.Controls.AddRange(new Control[] { progressBar, lblStatus, lblMBStatus, btnCancel });

            this.Load += async (s, e) => await StartSetupAsync();
        }

        private void BtnCancel_Click(object? sender, EventArgs e)
        {
            cts?.Cancel();
            this.DialogResult = DialogResult.Cancel;
            this.Close();
        }

        private async Task StartSetupAsync()
        {
            // If the python binary already exists and dependencies are verified, bypass bootstrapper
            string pythonExe = Path.Combine(extractDir, "python.exe");
            if (File.Exists(pythonExe) && File.Exists(Path.Combine(extractDir, "Lib", "site-packages", "requests", "__init__.py")))
            {
                lblStatus.Text = "Isolated Python engine already bootstrapped.";
                await Task.Delay(800);
                this.DialogResult = DialogResult.OK;
                this.Close();
                return;
            }

            cts = new CancellationTokenSource();

            // Step 1: Download Python Embed ZIP
            if (!File.Exists(pythonExe))
            {
                bool success = await DownloadFileWithResumeAsync(PythonDownloadUrl, tempZipPath, cts.Token);
                if (!success)
                {
                    this.DialogResult = DialogResult.Cancel;
                    this.Close();
                    return;
                }

                try
                {
                    lblStatus.Text = "Extracting Python environment...";
                    progressBar.Style = ProgressBarStyle.Marquee;
                    lblMBStatus.Text = "Unzipping engine files...";

                    if (File.Exists(zipPath)) File.Delete(zipPath);
                    File.Move(tempZipPath, zipPath);

                    if (Directory.Exists(extractDir)) Directory.Delete(extractDir, true);
                    Directory.CreateDirectory(extractDir);

                    // Extract embedded package
                    await Task.Run(() => ZipFile.ExtractToDirectory(zipPath, extractDir));

                    // Clean up ZIP
                    if (File.Exists(zipPath)) File.Delete(zipPath);
                }
                catch (Exception ex)
                {
                    MessageBox.Show($"Extraction failed: {ex.Message}", "DashCore Setup Error");
                    this.DialogResult = DialogResult.Cancel;
                    this.Close();
                    return;
                }
            }

            // Step 2: Configure site-packages in python312._pth
            try
            {
                lblStatus.Text = "Configuring Python environment bindings...";
                progressBar.Style = ProgressBarStyle.Marquee;
                string pthFile = Path.Combine(extractDir, "python312._pth");
                if (File.Exists(pthFile))
                {
                    string content = File.ReadAllText(pthFile);
                    // Enable site packages by uncommenting import site
                    content = content.Replace("#import site", "import site");
                    if (!content.Contains("import site"))
                    {
                        content += "\nimport site\n";
                    }
                    File.WriteAllText(pthFile, content);
                }
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[Warning] Failed to edit ._pth file: {ex.Message}");
            }

            // Step 3: Download pip and bootstrap dependencies inside isolated environment
            if (File.Exists(pythonExe))
            {
                string getPipPath = Path.Combine(targetDir, "get-pip.py");
                lblStatus.Text = "Downloading Python package manager (pip)...";
                progressBar.Style = ProgressBarStyle.Continuous;
                progressBar.Value = 0;

                bool pipDownloadSuccess = await DownloadFileWithResumeAsync(PipDownloadUrl, getPipPath, cts.Token);
                if (pipDownloadSuccess)
                {
                    try
                    {
                        lblStatus.Text = "Installing pip in isolated environment...";
                        progressBar.Style = ProgressBarStyle.Marquee;
                        lblMBStatus.Text = "Running bootstrap process...";

                        await Task.Run(() => {
                            var psi = new ProcessStartInfo
                            {
                                FileName = pythonExe,
                                Arguments = $"\"{getPipPath}\" --no-warn-script-location",
                                CreateNoWindow = true,
                                UseShellExecute = false
                            };
                            using (var proc = Process.Start(psi))
                            {
                                proc?.WaitForExit();
                            }
                        });

                        // Clean up get-pip.py
                        if (File.Exists(getPipPath)) File.Delete(getPipPath);

                        // Step 4: Install required pip dependencies (requests, beautifulsoup4, pillow, qrcode)
                        lblStatus.Text = "Installing worker dependencies (requests, bs4, pillow, qrcode)...";
                        lblMBStatus.Text = "Executing isolated pip installation...";

                        await Task.Run(() => {
                            var psi = new ProcessStartInfo
                            {
                                FileName = pythonExe,
                                Arguments = "-m pip install requests beautifulsoup4 pillow qrcode",
                                CreateNoWindow = true,
                                UseShellExecute = false
                            };
                            using (var proc = Process.Start(psi))
                            {
                                proc?.WaitForExit();
                            }
                        });
                    }
                    catch (Exception ex)
                    {
                        Console.WriteLine($"[Warning] Pip bootstrapping had issues: {ex.Message}");
                    }
                }
            }

            lblStatus.Text = "Setup complete!";
            this.DialogResult = DialogResult.OK;
            this.Close();
        }

        private async Task<bool> DownloadFileWithResumeAsync(string url, string localPath, CancellationToken token)
        {
            int maxRetries = 5;
            int baseDelaySec = 2;
            int attempt = 0;

            using (var client = new HttpClient())
            {
                client.Timeout = TimeSpan.FromMinutes(5);

                while (attempt < maxRetries)
                {
                    if (token.IsCancellationRequested) return false;

                    long existingLength = 0;
                    if (File.Exists(localPath))
                    {
                        existingLength = new FileInfo(localPath).Length;
                    }

                    try
                    {
                        var request = new HttpRequestMessage(HttpMethod.Get, url);
                        if (existingLength > 0)
                        {
                            request.Headers.Range = new System.Net.Http.Headers.RangeHeaderValue(existingLength, null);
                            Console.WriteLine($"[Bootstrapper] Resuming download for {url}. Range bytes={existingLength}-");
                        }

                        using (var response = await client.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, token))
                        {
                            if (response.StatusCode == System.Net.HttpStatusCode.RequestedRangeNotSatisfiable)
                            {
                                return true;
                            }

                            response.EnsureSuccessStatusCode();

                            long? totalBytes = response.Content.Headers.ContentLength;
                            if (totalBytes.HasValue && existingLength > 0)
                            {
                                totalBytes += existingLength;
                            }

                            using (var remoteStream = await response.Content.ReadAsStreamAsync(token))
                            using (var localStream = new FileStream(localPath, existingLength > 0 ? FileMode.Append : FileMode.Create, FileAccess.Write, FileShare.None))
                            {
                                byte[] buffer = new byte[8192];
                                int bytesRead;
                                long totalDownloaded = existingLength;

                                while ((bytesRead = await remoteStream.ReadAsync(buffer, 0, buffer.Length, token)) > 0)
                                {
                                    await localStream.WriteAsync(buffer, 0, bytesRead, token);
                                    totalDownloaded += bytesRead;

                                    if (totalBytes.HasValue)
                                    {
                                        double progressPct = (double)totalDownloaded / totalBytes.Value * 100;
                                        progressBar.Value = Math.Min(100, (int)progressPct);

                                        double curMB = (double)totalDownloaded / (1024 * 1024);
                                        double totalMB = (double)totalBytes.Value / (1024 * 1024);
                                        lblMBStatus.Text = $"{curMB:F2} MB / {totalMB:F2} MB ({progressPct:F1}%)";
                                    }
                                    else
                                    {
                                        double curMB = (double)totalDownloaded / (1024 * 1024);
                                        lblMBStatus.Text = $"{curMB:F2} MB downloaded";
                                    }
                                }
                            }
                        }
                        return true;
                    }
                    catch (Exception ex)
                    {
                        if (token.IsCancellationRequested) return false;

                        attempt++;
                        int delay = baseDelaySec * (int)Math.Pow(2, attempt);
                        lblStatus.Text = $"Network issue. Retrying in {delay}s (Attempt {attempt}/{maxRetries})...";

                        try
                        {
                            await Task.Delay(delay * 1000, token);
                        }
                        catch (TaskCanceledException)
                        {
                            return false;
                        }
                    }
                }
            }

            return false;
        }
    }
}
