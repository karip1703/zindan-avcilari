# ⚔ Zindan Avcıları

Zindan temalı, seviye atlamalı bir kart oyunu. Farklı bilgisayarlardan **online** oynanabilir.
3–6 oyuncu katılabilir; boş koltuklara bilgisayar oyuncuları oturur.
Görsel Programlama dersi projesi olarak önce C# ve Windows Forms (.NET 8) ile yazıldı, sonra Python'a çevrildi (önce Tkinter, şimdi pygame-ce arayüzü).

| Klasör | Sürüm |
|---|---|
| [`ZindanAvcilariPy/`](ZindanAvcilariPy/) | **Python sürümü.** 1.6.0'dan beri Releases'taki exe budur. Ayrıntılar kendi [README](ZindanAvcilariPy/README.md)'sinde. |
| [`ZindanAvcilari/`](ZindanAvcilari/) | C# sürümü (1.0–1.5). Kodu burada duruyor. |

İki sürüm aynı mesaj biçimini kullanır, bu yüzden aynı odada birlikte oynanabilir.

## 📥 İndir ve Oyna

1. [**Releases**](../../releases/latest) sayfasından `ZindanAvcilari.exe` dosyasını indirin. Kurulum ya da .NET gerekmez.
2. Exe'yi çalıştırın. Windows SmartScreen "bilinmeyen yayıncı" uyarısı verirse **Ek bilgi → Yine de çalıştır** deyin.
3. Odayı açacak kişi:
   - **Oda Kur**'a basar.
   - Ekranda çıkan 6 haneli **oda kodunu** arkadaşlarına gönderir.
   - Herkes gelince **Oyunu Başlat** der.
4. Diğer oyuncular **Odaya Katıl**'a basıp kodu girer.

İnternet bağlantısı yeterlidir. IP adresi, port açma ya da VPN gerekmez.
Yeni sürüm çıktığında ana menüdeki **⟳ Güncelle** düğmesi parlar; basınca yeni exe indirilip program yeniden başlar.
C# sürümünü (1.5.0 ve öncesi) kullananlar da bu düğmeyle Python sürümüne geçer. Ad, dil ve kart rengi ayarları korunur.

Oyun **Türkçe** ve **İngilizce** oynanabilir: ana menünün sağ altındaki **🌐** düğmesi veya oyunda *Ayarlar → Dil / Language*. Aynı odada her oyuncu kendi dilini seçebilir. (English is supported: use the 🌐 button in the main menu.)
İnternetsiz oynamak için **Tek Bilgisayar** modu da var (bilgisayara karşı ya da aynı bilgisayarda sırayla).

## 🌐 Online oyun nasıl çalışıyor?

```
 Oyuncu A (oda kurucu)          Supabase Realtime            Oyuncu B, C ...
 ┌────────────────────┐         (mesaj aktarıcı)          ┌──────────────────┐
 │ Oyun motoru (Game) │ ── oyun durumu ──►  ┌─────┐ ──►   │ Ayna oyun + UI   │
 │ + yapay zekâ       │                     │ oda │       │                  │
 │ + arayüz           │ ◄── hamleler ─────  └─────┘ ◄──   │ hamle gönderir   │
 └────────────────────┘                                   └──────────────────┘
```

- **Oda kurucunun** bilgisayarı oyunun kurallarını çalıştırır; asıl oyun ondadır.
  Her değişiklikten sonra oyunun tam durumunu odaya yayınlar.
- **Katılanlar** sadece hamle gönderir (ör. "kapıyı tekmele", "şu kartı oyna").
  Kurucu hamleyi kurallara göre kontrol eder; geçersizse oyuncuya uyarı döner.
- Mesajları bir Supabase Realtime sunucusu taşır. Sunucuda oyun kodu yoktur; sadece aynı oda kodundaki herkese mesajı iletir.
- Bağlantı koparsa program kendiliğinden yeniden bağlanır. Oyundan çıkan oyuncunun yerine bilgisayar geçer; aynı adla tekrar katılırsa koltuğunu geri alır.
- Kurucu oyunu kapatırsa oyun herkes için biter.

## 🛠 Geliştirme

Python sürümü (Python 3.10+, dış paket gerekmez):

```bash
cd ZindanAvcilariPy
python main.py
```

C# sürümü: `dotnet run --project ZindanAvcilari` (ya da Visual Studio'da F5).

**Yeni sürüm yayınlamak için** önce `ZindanAvcilariPy/zindan/__init__.py` içindeki sürüm numarasını değiştirin, sonra aynı numarayla bir etiket gönderin. GitHub Actions şunları yapar:
- testleri çalıştırır,
- Python sürümünü PyInstaller ile tek dosyalık `ZindanAvcilari.exe` yapar,
- exe'nin bütün resimleri bulduğunu denetler,
- exe'yi Releases'a yükler.

```bash
git tag v1.7.0
git push origin v1.7.0
```

## 📁 Dosya yapısı (C# sürümü)

Python sürümünün dosyaları kendi [README](ZindanAvcilariPy/README.md)'sinde anlatılıyor.

| Dosya | İçerik |
|---|---|
| `Models.cs` | Kart (`Card`) ve oyuncu (`Player`) sınıfları, eşya yuvası kuralları |
| `CardDatabase.cs` | Bütün kartlar (66 kapı + 40 hazine) |
| `Game.cs` | Oyun motoru: tur aşamaları, savaş, kaçma, lanetler, ölüm/yağma, satış, bağış |
| `Ai.cs` | Bilgisayar oyuncularının karar mantığı |
| `Controls.cs` | Elle çizilen kontroller: kart, oyuncu kutusu, animasyonlu zar |
| `Dialogs.cs` | Oyun kurulumu, seçim, yardım isteme, kurallar pencereleri |
| `MainForm.cs` | Ana oyun penceresi (tek bilgisayar / kurucu / katılan modları) |
| `Net/RealtimeRoom.cs` | Supabase Realtime WebSocket istemcisi (Phoenix kanal protokolü) |
| `Net/Protocol.cs` | Ağ mesajları: hamle (`Intent`) ve oyun durumu (`Snapshot`) |
| `Net/GameSync.cs` | Durumun gönderilip uygulanması, hamlelerin yürütülmesi, oturum |
| `Net/LobbyForms.cs` | Açılış ekranı ve bekleme salonu |

## 🎲 Kurallar (özet)

- 10. seviyeye ilk ulaşan kazanır. Son seviye mutlaka canavar öldürerek alınır.
- Tur: **Kapıyı Tekmele** → (canavar yoksa) **Bela Ara** ya da **Odayı Yağmala** → **Bağış** (elde en fazla 5 kart).
- Savaş: senin gücün (seviye + eşyalar) canavardan büyükse kazanırsın. Kazanamazsan yardım iste ya da kaç (zarda 5+).
- Diğer oyuncular savaşa müdahale edebilir: canavar geliştirici, ek canavar, lanet.
- Eşya satarak her 1000 altına 1 seviye atlanır.

Ayrıntılı kurallar oyunun içinde, **Kurallar** menüsünde.
