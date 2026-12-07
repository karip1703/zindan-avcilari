using ZindanAvcilari.Net;

namespace ZindanAvcilari
{
    internal static class Program
    {
        [STAThread]
        private static void Main()
        {
            ApplicationConfiguration.Initialize();
            Prefs.Load();
            // Önceki güncellemeden kalan eski exe: eski süreç kapanırken birkaç kez dene
            Task.Run(async () => { for (int i = 0; i < 10; i++) { Updater.CleanupOld(); await Task.Delay(1000); } });
            Application.Run(new AppFlow());
        }
    }

    /// <summary>
    /// Pencere akışı: önce yalnızca ana menü açılır; oda kurulup oyun başlayınca
    /// (veya odaya katılınınca) oyun ekranı gelir. Oyundan "Ana Menüye Dön" ile
    /// menüye geri dönülür. Tek mesaj döngüsü kullanıldığı için ağ olayları
    /// pencere değişiminde kaybolmaz.
    /// </summary>
    internal class AppFlow : ApplicationContext
    {
        public AppFlow() => ShowMenu();

        private void ShowMenu()
        {
            var menu = new StartForm();
            bool launched = false;
            menu.Launched += launch =>
            {
                launched = true;
                ShowGame(launch);
                menu.Close();
            };
            menu.FormClosed += (s, e) =>
            {
                menu.Dispose();
                if (!launched) ExitThread();
            };
            menu.Show();
        }

        private void ShowGame(Launch launch)
        {
            var game = new MainForm(launch);
            game.FormClosed += (s, e) =>
            {
                bool back = game.ReturnToMenu;
                game.Dispose();
                if (back) ShowMenu();
                else ExitThread();
            };
            game.Show();
        }
    }
}
