# ⚔ Zindan Avcıları

Zindan temalı, seviye atlamalı bir kart oyunu. Farklı bilgisayarlardan **online** oynanabilir.
3–6 oyuncu katılabilir; boş koltuklara bilgisayar oyuncuları oturur.
Görsel Programlama dersi projesi olarak C# ve Windows Forms (.NET 8) ile yazıldı.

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

```bash
dotnet run --project ZindanAvcilari
```

Visual Studio'da `ZindanAvcilari/ZindanAvcilari.csproj` açılıp F5 ile de çalıştırılabilir.

**Yeni sürüm yayınlamak için** bir etiket gönderin. GitHub Actions exe'yi derleyip Releases'a yükler:

```bash
git tag v1.0.1
git push origin v1.0.1
```

## 📁 Dosya yapısı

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
