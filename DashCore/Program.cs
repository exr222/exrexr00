using System;
using System.Windows.Forms;

namespace DashCore
{
    static class Program
    {
        /// <summary>
        ///  The main entry point for the application.
        /// </summary>
        [STAThread]
        static void Main()
        {
            ApplicationConfiguration.Initialize();

            // Run Resumable Download Bootstrapper on startup
            using (var bootstrapper = new BootstrapperForm())
            {
                var result = bootstrapper.ShowDialog();
                if (result == DialogResult.Cancel)
                {
                    // User aborted or unrecoverable error
                    return;
                }
            }

            Application.Run(new Form1());
        }
    }
}
