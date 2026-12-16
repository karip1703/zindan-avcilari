# Zindan Avcıları — Python sürümü

Zindan Avcıları kart oyununun Python ile yazılmış sürümü. Arayüzde Python'un kendi kütüphanesi **Tkinter** kullanılıyor; dışarıdan paket kurmak gerekmiyor.

## Çalıştırma

Python 3.10 veya daha yeni bir sürüm gerekir. Bu klasörde şu komutu çalıştır:

```
python main.py
```

Hazır exe: [Releases](../../../releases/latest) sayfasındaki `ZindanAvcilari.exe` bu sürümdür (PyInstaller ile paketlenir, Python kurulumu gerekmez). Ana menüdeki **⟳ Güncelle** düğmesi yeni sürümü indirip programı yeniden başlatır (`zindan/updater.py`).

Testleri çalıştırmak için:

```
python -m unittest discover tests
```

## Oyun

- 3-6 oyuncu oynayabilir. Her koltuğa insan ya da bilgisayar oturabilir.
- **Online:** Ana menüden **Oda Kur** ile bir oda açılır ve 6 karakterli bir oda kodu verilir. Arkadaşların bu kodu **Odaya Katıl** kutusuna yazıp katılır. Odayı kuran istediği an oyunu başlatır; boş koltuklara bilgisayar oturur.
- **Tek bilgisayar:** Aynı bilgisayarda birden fazla kişi sırayla oynayabilir. Sırası gelen oyuncunun kartları gösterilir.
- Üç zindan zorluğu var: Kolay, Orta ve Zor. Bitiş seviyesi 4 ile 20 arasında ayarlanabilir.
- Oyun Türkçe ve İngilizce oynanabilir. Dil, oyun sırasında da değiştirilebilir (Ayarlar → Dil / Language).
- 90 farklı kartın her birinin kendi resmi var. Toplam deste 107 karttır.
- Kurallar oyunun içindeki **Nasıl Oynanır?** penceresinde anlatılıyor.

## Klasör yapısı

```
main.py                 başlatma dosyası
kartlar/                kart resimleri (PNG, dosya adı kartın adı: dev-orumcek.png)
resimler/               arka planlar: ana menü, oyun masasının taş duvarı, savaş alanının zemini, kart panelleri, köşe süsleri; programın simgesi (simge.ico)
tests/test_game.py      oyun motorunun testleri
zindan/
  lang.py               dil desteği ve kart adlarının İngilizce karşılıkları
  models.py             kart, oyuncu, oyun ayarları, sabitler (Enum)
  cards.py              107 kartlık iki deste: kapı ve hazine
  game.py               oyun kuralları (tur akışı, savaş, kart oynama, satış...)
  ai.py                 bilgisayar oyuncularının kararları
  prefs.py              ayarların kaydı (JSON); ilk açılışta C# sürümünün ayarlarını devralır
  updater.py            GitHub Releases'tan güncelleme
  net/
    websocket.py        küçük bir WebSocket istemcisi (sadece standart kütüphane: socket + ssl)
    room.py             online oda bağlantısı (Supabase Realtime kanalı)
    protocol.py         mesaj biçimi: oyun durumunun JSON'a çevrilmesi ve oyuncu hamleleri
  ui/
    app.py              ana pencere ve ana menü (meşaleler, oda kur / odaya katıl)
    lobby.py            online bekleme salonu (oda kodu, oyuncular, zindan seçimi)
    game_view.py        oyun masası
    widgets.py          kart, oyuncu kutusu, zar, düğme çizimleri
    dialogs.py          mesaj, seçim, yeni oyun ve kurallar pencereleri
    theme.py            renkler ve yazı tipleri
    backdrop.py         arka plan dokuları ve "sahte saydamlık"
    art.py              kart resimlerinin yüklenmesi
```

## Tasarım

- **Kurallar arayüzden ayrı tutuldu.** `game.py` Tkinter'i hiç kullanmaz. Arayüz, oyuncunun hamlesini `Game` sınıfının bir metoduyla yapar (`kick_door()`, `play()`, `sell()` gibi).
  - Hamle geçersizse metot hatayı açıklayan bir metin döndürür; geçerliyse `None` döner.
  - Bu ayrım sayesinde kurallar, testlerde ekran açmadan yüzlerce oyun oynatılarak denenebiliyor.
- **Oyun olayları dinleyicilerle duyurulur.** Oyunda olan her şey `on_log` dinleyicilerine bir günlük satırı olarak, zar atışları da `on_dice` dinleyicilerine bildirilir. Arayüz bunları dinleyip ekrana yazar.
- **Günlük satırları iki dillidir.** Her satır Türkçe ve İngilizce metni birlikte taşır (`lang.B`); ekrana o anki dildeki hali yazılır (`lang.pick`). Bu yüzden dil değişince günlüğün tamamı yeni dille baştan yazılabiliyor.
- **Bilgisayar oyuncuları basit kurallarla oynar** (`ai.py`):
  - Kazanabileceği canavarla savaşır.
  - Gerekirse tek seferlik kart oynar ya da başka bir bilgisayardan yardım ister.
  - Rakibi kazanmak üzereyse savaşına canavar geliştirici veya lanet oynayarak müdahale eder.
- **Online oyunda kuralları sadece odayı kuranın bilgisayarı çalıştırır.**
  - Katılan oyuncunun bilgisayarı hamleyi bir "intent" mesajı olarak gönderir (ör. `{"A": "kick"}`). Odayı kuran hamleyi uygular ve oyunun yeni durumunu odadaki herkese yayınlar.
  - Tek bilgisayarlı oyunda da aynı hamle yolu kullanılır (`net/protocol.py` → `execute`). Böylece kurallar iki yerde ayrı ayrı yazılmaz.
  - Sunucu sadece mesajları taşır. Ağ işleri arka plandaki iş parçacıklarında yapılır; gelen mesajlar bir kuyruğa konur ve arayüz onları Tkinter'in kendi döngüsünde işler.
  - Bağlantı koparsa oyun birkaç kez yeniden bağlanmayı dener. Ayrılan oyuncunun yerine bilgisayar oynar.
  - Mesaj biçimi C# sürümüyle aynı olacak şekilde yazıldı.
- **Ana menü:** Taş duvar arka planı bir resimdir. Meşalelerin alevi ise her karede yeniden çizilir, böylece titrer.
- **Oyun masasının arka planı:** Taş duvarın üst köşelerinde örümcek ağları ve sarmaşıklar var. Savaş alanında kaldırım taşı bir zemin ve meşale ışığı, el ve önündeki kartların arkasında is tutmuş taş paneller var. Dokular C# sürümünün tema kodu ile çizildi.
  - Tkinter'de bir pencere parçası saydam olamaz. Bunun yerine her düğme, yazı ve kart, arkadaki dokunun tam kendi altına düşen parçasını önce kendisi çizer. Böylece doku kesintisiz görünür (`ui/backdrop.py`).
