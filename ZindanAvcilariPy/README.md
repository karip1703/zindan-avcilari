# Zindan Avcıları — Python sürümü

Zindan Avcıları kart oyununun Python ile yazılmış sürümü. Arayüz **pygame-ce** ile çiziliyor; oyunun geri kalanı yalnızca Python'un standart kütüphanesini kullanıyor.

## Çalıştırma

Python 3.10 veya daha yeni bir sürüm gerekir. Bu klasörde şu komutları çalıştır:

```
python -m pip install -r requirements.txt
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
- Oyun Türkçe ve İngilizce oynanabilir. Dil, oyun sırasında da değiştirilebilir (⚙ Ayarlar → Dil / Language).
- **Karakter penceresi:** Önündeki kartlar bölümündeki **🧍 Karakter** düğmesi ya da bir oyuncu kutusuna çift tıklama, o oyuncunun 3B karakterini açar. Karakter ırkına, sınıfına ve kuşandığı eşyalara göre görünür (kask kafasında, kılıç elinde...). Çevresindeki yuvalarda takılı eşyalar durur; çift el eşyası öteki elde yarı saydam görünür. Kendi karakterinde yuvaya çift tıklayınca eşya çıkarılır. Karakter fareyle sürüklenerek çevrilir.
- 106 farklı kartın her birinin kendi resmi var. Tam deste 123 karttır; hedef seviyenin 10 üstünden güçlü canavarlar desteye konmaz.
- **Zindan derinliği:** Kapıdan çıkan canavar, kapıyı kıranın seviyesine uygun aralıktan gelir. 5. seviyeden sonra bazen yanında küçük bir canavar daha çıkar (pusu). Oyuncunun seviyesinin üçte birinden zayıf canavar hazine verir ama seviye vermez.
- Kurallar oyunun içindeki **Nasıl Oynanır?** penceresinde anlatılıyor.

## Klasör yapısı

```
main.py                 başlatma dosyası
kartlar/                kart resimleri (PNG, dosya adı kartın adı: dev-orumcek.png)
resimler/               arka planlar: ana menü, oyun masasının taş duvarı, savaş alanının zemini, kart panelleri, köşe süsleri; programın simgesi (simge.ico)
tests/test_game.py      oyun motorunun testleri
tests/test_gui.py       arayüzün görünmez ekranda denenmesi
zindan/
  lang.py               dil desteği ve kart adlarının İngilizce karşılıkları
  models.py             kart, oyuncu, oyun ayarları, sabitler (Enum)
  cards.py              123 kartlık iki deste: kapı ve hazine
  game.py               oyun kuralları (tur akışı, savaş, kart oynama, satış...)
  ai.py                 bilgisayar oyuncularının kararları
  prefs.py              ayarların kaydı (JSON); ilk açılışta C# sürümünün ayarlarını devralır
  updater.py            GitHub Releases'tan güncelleme
  net/
    websocket.py        küçük bir WebSocket istemcisi (sadece standart kütüphane: socket + ssl)
    room.py             online oda bağlantısı (Supabase Realtime kanalı)
    protocol.py         mesaj biçimi: oyun durumunun JSON'a çevrilmesi ve oyuncu hamleleri
  gui/                  arayüz (pygame-ce)
    app.py              başlangıç: ayarlar, pencere, ana menü
    core.py             pencere, 60 FPS döngü, zamanlayıcılar, iletişim pencereleri, ipuçları
    theme.py            renkler, yazı tipleri (emoji ve sembol yedekleriyle)
    draw.py             yuvarlak köşe, gölge, parıltı, degrade çizimleri
    widgets.py          düğme, yazı kutusu, sayı kutusu, liste, kaydırmalı metin
    cards.py            kart yüzleri ve kayarak hareket eden kartlar
    dialogs.py          mesaj, soru, yeni oyun, ayarlar ve kurallar pencereleri
    menu.py             ana menü (meşaleler, oda kur / odaya katıl, güncelleme)
    lobby.py            online bekleme salonu (oda kodu, oyuncular, zindan seçimi)
    table.py            oyun masası
    cinema.py           kapı sahnesi: kapı kırılır, koridorda ilerlenir, çıkan canavar karşılanır
    model3d.py          küçük 3B çizici ve ilk 27 canavarın koddan kurulan low-poly modelleri
    monsters3d.py       özel yetenekli ve yüksek seviyeli 16 canavarın modelleri
    cards3d.py          ırk, sınıf, lanet ve güçlendirici kartlarının 3B modelleri
    hero3d.py           oyuncunun 3B karakteri (ırk, sınıf ve kuşandığı eşyalara göre)
    character.py        karakter penceresi: ortada 3B karakter, çevresinde eşya yuvaları
    assets.py           kart resimleri, arka planlar, simge
    rules.py            "Nasıl Oynanır?" metni
```

## Tasarım

- **Kurallar arayüzden ayrı tutuldu.** `game.py` ekran kütüphanesini hiç kullanmaz. Arayüz, oyuncunun hamlesini `Game` sınıfının bir metoduyla yapar (`kick_door()`, `play()`, `sell()` gibi).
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
  - Sunucu sadece mesajları taşır. Ağ işleri arka plandaki iş parçacıklarında yapılır; gelen mesajlar bir kuyruğa konur ve arayüz onları her karede kendi döngüsünde işler.
  - Bağlantı koparsa oyun birkaç kez yeniden bağlanmayı dener. Ayrılan oyuncunun yerine bilgisayar oynar.
  - Mesaj biçimi C# sürümüyle aynı olacak şekilde yazıldı.
- **Ana menü:** Taş duvar arka planı bir resimdir. Meşalelerin alevi ise her karede yeniden çizilir, böylece titrer.
- **Oyun masasının arka planı:** Taş duvarın üst köşelerinde örümcek ağları ve sarmaşıklar var. Savaş alanında kaldırım taşı bir zemin ve meşale ışığı, el ve önündeki kartların arkasında is tutmuş taş paneller var. Dokular C# sürümünün tema kodu ile çizildi.
- **Arayüz her karede baştan çizilir** (saniyede 60 kare, `gui/core.py`). Kartlar her kare hedef konumlarına doğru biraz kayar. Böylece kartlar desteden ele uçar, satılan ve atılan kartlar solarak kaybolur.
  - Üstüne gelinen kart hafifçe yükselir, seçili kartın çevresi parlar, biraz bekleyince kartın açıklaması çıkar.
  - Sıra değişince ekranın ortasında bir şerit belirir, seviye değişimleri oyuncu kutusunun üstünde yükselen yazılarla gösterilir, savaş gücü kayan bir çubukla karşılaştırılır.
  - **Kapı sahnesi:** Kapı tekmelenince kısa bir sahne oynar. Kapı iki tekmede çatlar, üçüncüde parçalanır. Ardından sahte 3B bir zindan koridorunda (perspektifle küçülen taş halkalar ve meşaleler) ilerlenir. Canavar çıktıysa 3B modeli karanlıktan dönerek yaklaşır ve kükrer (kollarını kaldırır, kanat çırpar, çenesini açar). Modeller dosyadan yüklenmez: her canavar küre, silindir, koni ve yüzeylerden kodla kurulur, pygame ile ışıklandırılıp çizilir (`gui/model3d.py`); Irklar ve sınıflar ayakta duran kahramanlar, lanetler canlanan nesneler ya da yaratıklar (kara kedi, uçan şapka, şimşekli bulut...), güçlendiriciler havada dönen nesneler olarak gelir; lanetler mor, diğerleri altın ışıkla. Sahne sürerken bilgisayarlar bekler. Tıklayınca geçilir, Ayarlar'dan kapatılabilir (`gui/cinema.py`).
  - Pencereler (iletişim kutuları) kendi küçük döngülerinde çalışır, arkadaki masa çizilmeye ve bilgisayarlar oynamaya devam eder.
