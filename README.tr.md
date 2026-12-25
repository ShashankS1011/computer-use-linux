<div align="center">
  <a href="https://computeruselinux.vercel.app/tr/">
    <img src="./site/assets/logo.png" alt="Computer Use Linux" width="124">
  </a>

  <p align="center"><strong>Ajanların, doğrudan gerçek masaüstünde.</strong><br>AI ajanlarına pencereleri, erişilebilirlik ağaçlarını, açık terminalleri ve paralel imleçleri kullanma yetkisi verir. Linux'ta doğdu (KDE, GNOME, Wayland, X11); aynı komutlar Windows ve macOS'ta da çalışır.</p>

  <p align="center"><strong><a href="#kurulum">Kurulum</a></strong> · <strong><a href="https://computeruselinux.vercel.app/tr/">Web sitesi</a></strong> · <a href="./README.md">English</a></p>

  <p align="center">
    <a href="https://github.com/omerdeb/computer-use-linux/stargazers"><img src="https://img.shields.io/github/stars/omerdeb/computer-use-linux?style=flat-square&color=f2922b" alt="GitHub yıldızları"></a>
    <a href="https://github.com/omerdeb/computer-use-linux/releases/latest"><img src="https://img.shields.io/github/v/release/omerdeb/computer-use-linux?style=flat-square&color=38bdf8" alt="Son sürüm"></a>
    <a href="https://github.com/omerdeb/computer-use-linux/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/omerdeb/computer-use-linux/ci.yml?branch=master&style=flat-square&label=tests" alt="Testler"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-8f8a7f?style=flat-square" alt="Lisans: MIT"></a>
  </p>
</div>

## Yolunu seç

<div align="center">
  <table width="100%">
    <tr>
      <td colspan="3" align="center" valign="top">
        <a href="#masaüstü-kontrolü">
          <img src="./docs/assets/card-desktop-wide-tr.webp" alt="Masaüstü Kontrolü: önce AT-SPI, UIA ve AX ağacı; 3 ms kimlik kanıtlı ref'ler ve 0,1 sn PipeWire karesi" width="100%">
        </a>
      </td>
    </tr>
    <tr>
      <td align="center" valign="top" width="33.33%">
        <a href="#açık-terminaller">
          <img src="./docs/assets/card-terminals-tr.webp" alt="Açık Terminaller: Konsole, tmux, kitty, wezterm, iTerm2 ve Windows konsollarını oku ve yönet" width="100%">
        </a>
      </td>
      <td align="center" valign="top" width="33.33%">
        <a href="#paralel-ajanlar">
          <img src="./docs/assets/card-parallel-tr.webp" alt="Paralel Ajanlar: ayrı servisler, renkli click-through imleçler ve sıralı girdi kirası" width="100%">
        </a>
      </td>
      <td align="center" valign="top" width="33.33%">
        <a href="#ajanına-bağla">
          <img src="./docs/assets/card-interfaces-tr.webp" alt="Her ajan ve yerel model için CLI, MCP, HTTP ve Python arayüzleri" width="100%">
        </a>
      </td>
    </tr>
  </table>
</div>

- **Kurulum:** [Linux, Windows veya macOS üzerinde çalıştır](#kurulum).
- **Masaüstü kontrolü:** [Erişilebilirlik ağacını oku, adımları birleştir ve 0,1 sn kare al](#masaüstü-kontrolü).
- **Açık terminaller:** [Çalışan Konsole, tmux, kitty veya SSH oturumlarını oku ve yaz](#açık-terminaller).
- **Paralel ajanlar ve bağlantılar:** [`--agent` ile eşzamanlı çalıştır](#paralel-ajanlar) ya da [CLI, MCP veya HTTP ile bağla](#ajanına-bağla).

Kabukla yapılabilen her iş için kabuğu kullanmaya devam et. `cul`, kabuğun tıkandığı yerde devreye girer: zaten oturum açılmış tarayıcın, geliştirdiğin arayüzün görsel kontrolü, API'si olmayan masaüstü uygulamaları ve masaüstünde açık duran canlı terminal oturumları.

---

## Kurulum

**Linux**

```bash
git clone https://github.com/omerdeb/computer-use-linux
cd computer-use-linux
./install.sh                    # ~/bin altına komutları ve cul kısayolunu kurar, eksik paketleri listeler
computer-use-linux setup        # erişilebilirliği açar; Wayland diyaloğunda "Allow restoring…" işaretle → Share
computer-use-linux caps         # etkin arka uçları ve izinleri gösterir
```

`pipx` ile kuracaksan `python3-dbus` ve `python3-gi` sistem paketlerinin görünür kalması için: `pipx install --system-site-packages .`

**Windows (PowerShell, Python 3.9+)**

```powershell
git clone https://github.com/omerdeb/computer-use-linux
cd computer-use-linux
py -m pip install .[all]        # comtypes (UI Automation), pillow ve mcp otomatik gelir
computer-use-linux caps
```

**macOS (Python 3.9+)**

```bash
git clone https://github.com/omerdeb/computer-use-linux
cd computer-use-linux
python3 -m pip install '.[all]'
computer-use-linux setup        # Erişilebilirlik ve Ekran Kaydı izinlerini bir kez açar
computer-use-linux caps
```

**İlk sonucun:** `cul observe` ile açık pencereleri listele, `cul tree --window win:{…} -i` ile etkileşimli ağacı oku ve `cul click @s…:eN` ile fiziksel fareni hiç oynatmadan bir düğmeye bas.

**[Sistem bağımlılıkları](docs/DEPENDENCIES.tr.md)** | **[Harness matrisi](docs/HARNESSES.tr.md)** | **[Ajan talimatı](adapters/skill/computer-use-linux.md)**

---

## Masaüstü kontrolü

Önce yapı (Linux'ta AT-SPI, Windows'ta UI Automation, macOS'ta AX) okunur; ağacını açmayan uygulamalarda (oyunlar, özel canvas'lar) piksel yoluna geçilir. Ekran görüntüsü açık bir PipeWire akışından ~0,1 sn'de gelir, varsayılan olarak etkin pencerenin monitörünü alır (`--window win:{…}`, `--region X Y W H`, `--screen DP-4 | all`) ve `cul click X Y --from-shot` resimdeki pikseli doğrudan ekrana eşler.

```console
$ cul tree --window win:{…} -i
# anlık görüntü @s7k2m9qx — Hesap Makinesi
[frame] Hesap Makinesi
  [button] 7  <click>  ref=@s7k2m9qx:e4
  [button] Temizle  <click>  ref=@s7k2m9qx:e11

$ cul do 'click-text "Yeni"' 'fill @s…:e9 "rapor.txt" --enter' 'wait --element Kaydedildi' --after
[1] ✓ click-text "Yeni"
[2] ✓ fill @s…:e9 "rapor.txt" --enter
[3] ✓ wait --element Kaydedildi
# sonrası @s7q… — Belge
+ [button] Kapat  ref=@s7q…:e4
```

Her `tree` okuması anlık görüntü alır ve eyleme açık öğelere koordinat yerine pencere süreci, başlık, rol, kararlı ad ve adlı atalarla doğrulanan ref'ler (`@sid:eN`) verir. Tıklamadan hemen önce canlı ağaçta bu kanıt yeniden kontrol edilir; eşleşmezse tahmin yürütmek yerine `STALE_REF`, `AMBIGUOUS_TARGET` veya `TIMEOUT` (`CUL_WAIT`, varsayılan 5 sn) döner. Yoğun pencereler `tree --root @s…:e3 -i` ile daraltılır; Electron/Chromium uygulamalarına `cul launch <program>` otomatik `--force-renderer-accessibility` bayrağını ekler.

Model turunu azaltmak için `do` birden fazla adımı tek çağrıda sırayla çalıştırır ve `--after` yalnızca değişen arayüz farkını (`+`/`-`/`~`) yazdırır (MCP'de `cul_batch`, HTTP'de `POST /batch`). Linux'ta sıcak arka plan servisi kod değişince kendini yeniler ve 10 dk boşta kalınca kapanır (`cul service status|stop`, kapatmak için `CUL_SERVICE=0`); ref hızlı yolu ise yalnızca hedef düğüm ve atalarını okuyarak ~3 ms'de çözer (`CUL_STRICT=1` tam okumayı zorlar). Süre ölçümü için `CUL_TRACE=1` ve `cul bench` kullanılır.

### Canlı örnek

`cul` KCalc düğmelerine adıyla basarken üç paralel ajan (`a1`, `a2`, `a3`) kendi renkli imleçleriyle aynı anda tıklıyor — kullanıcının kendi faresi kıpırdamıyor.

![Terminal komutlarını ve KCalc üzerinde paralel tıklayan üç renkli ajan imlecini gösteren gerçek KDE Plasma ekran görüntüsü](./docs/assets/demo-real.webp)

---

## Açık terminaller

GUI pencerelerinin yanında `cul`, masaüstünde hâlihazırda açık duran terminalleri (başka bir CLI ajanı, `ssh` oturumu veya çalışan bir build) okuyup komut gönderebilir ya da kendi kalıcı `tmux`/PTY oturumlarını yönetir.

```console
$ cul observe                                   # pencereleri (win:{…}) ve açık terminalleri listeler
$ cul terms                                     # konsole:7891:1  claude | konsole:29769:1  ssh
$ cul term-read konsole:29769:1                 # odağı çalmadan görünen ekranı okur
$ cul term-send konsole:7891:1 "pytest" --enter # metin veya tuş (C-c, Up, Tab) gönderir
$ cul run "pytest -q" --session build           # kendi yalıtılmış oturumu (screen, keys, cleanup)
```

Desteklenen canlı terminaller: Konsole (D-Bus), `tmux`, `kitty`, `wezterm`, `screen`, `Terminal.app`, `iTerm2` ve Windows konsolları (`AttachConsole`).

---

## Paralel ajanlar

```console
$ cul --agent research screenshot
$ cul --agent writer type "Merhaba dünya — ğüşıöç" --window win:{a41f…}
```

`--agent AD` (veya `CUL_AGENT=AD`) her ajana kendi arka plan servisini, kendi `--from-shot` durumunu ve ayrı renkli click-through imlecini verir; böylece bir ajanın `wait` veya `do` beklemesi ötekini durdurmaz (ortak serviste 4,75 sn, ayrı ajanlarda 0,2 sn). Fare ve klavye gönderimi yalnız teslimat süresince tutulan makine çapında girdi kirasıyla sıraya girer; `type` ve `key --window` öne getirmeyle yazmayı tek kira içinde bitirir.

Görünür imleç hedefe ~300 ms'de süzülüp vardığında tıklar (`CUL_CURSOR_MS`, hızlı kip için ör. `60`). Varsayılan olarak hareket yönüne yatan parlak yuvarlatılmış bir dart olarak çizilir ve varışta bloklamayan bir tıklama halkası bırakır (`CUL_CURSOR_ORB=0` ile kapatılır); `CUL_CURSOR_THEME=dart|bibata|arrow|tint|1` ile görünümler arasında (her `--agent` için ayrı [Material Bibata](https://github.com/SakibShahariar/material-bibata-cursor) rengi dahil) geçiş yapılabilir.

---

## Ajanına bağla

| Ajan / Harness | Bağlantı |
|---|---|
| Kabuk çalıştıran her ajan (Claude Code, Codex, Aider, opencode) | `computer-use-linux skill` çıktısını sistem talimatına ekle |
| MCP istemcisi (Claude Code, Claude Desktop, Cursor) | `claude mcp add computer-use-linux -- ~/bin/computer-use-linux-mcp` — `ToolAnnotations` destekli 36 araç (`cul_batch`, `cul_move`, `cul_tree_page`, `cul_window_move`, `cul_window_resize`; eski `computer_use_linux_click*` takma adları) + canlı kaynaklar (`cul://windows`, `cul://terminals`, `cul://tree/{ref}`); ekran görüntüsü görsel olarak döner |
| Claude Code eklentisi | Beceri ve MCP sunucusunu birlikte kurmak için [`.claude-plugin/marketplace.json`](.claude-plugin/marketplace.json) manifestini ekle |
| HTTP / HTTPS konuşan uzak ajan | `CUL_TOKEN=… computer-use-linux-http --port 8788` ya da `deploy/install-service.sh` ile kullanıcı servisi |
| Tool-calling'i olmayan yerel model | `computer-use-linux-agent --model-cmd "ollama run qwen2.5" --goal "…"` |

<details>
<summary>SSH tüneli veya HTTPS üzerinden uzaktan erişim</summary>

`deploy/install-service.sh`, sıfır bağımlılıklı HTTP adaptörünü grafik oturumla açılıp kapanan bir systemd kullanıcı servisi olarak kurar ve token'ı komut satırında görünmeyecek şekilde `~/.config/computer-use-linux/http.token` (`0600`) içine yazar. Varsayılan olarak `127.0.0.1` dinlenir; uzaktan bağlantı için SSH tüneli veya TLS önerilir:

```bash
deploy/install-service.sh                         # bu makinede 127.0.0.1:8788
ssh -N -L 8788:127.0.0.1:8788 kullanici@masaustu  # uzak ajanın makinesinde
deploy/install-service.sh --host 0.0.0.0 --tls-cert cert.pem --tls-key key.pem   # doğrudan HTTPS
deploy/install-service.sh --uninstall
```

Ağa açık bağlamalarda en az 24 karakterlik token zorunludur (sabit zamanlı karşılaştırılır), 4 MB üzerindeki gövdeler `400` döner, tarayıcı `Origin`/çapraz site istekleri reddedilir ve token'sız yerel kipte DNS yeniden bağlamaya karşı `Host` başlığı doğrulanır.

</details>

---

## Karşılaştırma

| Yetenek | **Computer Use Linux** | Anthropic Computer Use (Docker) | PyAutoGUI / `xdotool` | Playwright MCP |
| :--- | :---: | :---: | :---: | :---: |
| Gerçek yerel masaüstü (yalıtılmış konteyner yerine) | ✅ Yerel | ❌ Yalnız konteyner | ✅ Yerel | ❌ Yalnız tarayıcı |
| Erişilebilirlik ağacı ref'leri (`@sid:eN`, 3 ms) | ✅ AT-SPI / UIA / AX | ❌ Yalnız piksel | ❌ Yalnız piksel / koordinat | ⚠️ Yalnız DOM |
| Ekran görüntüsü hızı | ✅ ~0,1 sn (PipeWire akışı) | ⚠️ ~1–2 sn | ⚠️ Araca göre değişir | ⚠️ Sayfa yakalama |
| Açık terminalleri canlı kontrol (`tmux`, Konsole, kitty) | ✅ Yerleşik | ❌ Ayrı kabuk | ❌ Elle yazma | ❌ Yok |
| Paralel ajanlar + ayrı imleçler / girdi kirası | ✅ Yerleşik (`--agent`) | ❌ Tek oturum | ❌ Farede çakışır | ⚠️ Ayrı sekmeler |
| Wayland desteği (KDE, GNOME, Sway, Hyprland, niri) | ✅ Portal / ext / IPC | ❌ Yalnız X11 (`Xvfb`) | ⚠️ X11 odaklı | Geçerli değil |
| Arayüzler | MCP · CLI · HTTP · Python | Referans API döngüsü | Python / CLI | MCP |

---

## Platform desteği

| Yetenek | Linux | Windows | macOS |
|---|---|---|---|
| **Pencereler** (listele, odakla, küçült, kapat) | KWin · GNOME ext · hyprctl · swaymsg · i3 · niri · labwc · EWMH | `EnumWindows` | `CGWindowList` + AX |
| **Fare** (tık, sağ/çift tık, kaydır, sürükle) | XTEST · `RemoteDesktop` portalı · `/dev/uinput` kalem · Sway IPC | `SendInput` | `CGEvent` |
| **Klavye** (kısayollar, Unicode metin) | XTEST · portal + pano · `wtype` | `SendInput` (Unicode) | `CGEvent` (Unicode) |
| **UI ağacı** (fareyi oynatmadan tıkla/oku) | AT-SPI | UI Automation | Accessibility (AX) |
| **Electron / Chromium erişilebilirliği** | `cul launch` (`--force-renderer-accessibility`) | bayrak | bayrak |
| **Açık terminaller** | Konsole D-Bus, `tmux`, `kitty`, `wezterm`, `screen` | `AttachConsole` | `Terminal.app`, `iTerm2`, `tmux` |
| **Geçici terminal** | `tmux` / PTY | `cmd.exe` | `tmux` / PTY |
| **Görünür ajan imleci** | X11/XWayland pencere · parlak dart, Bibata veya ok | Katmanlı `WS_EX_TRANSPARENT` | `NSWindow` |
| **Ekran görüntüsü** | PipeWire akışı (~0,1 sn) · `spectacle` · `grim` · Xlib | GDI | `screencapture` |

<details>
<summary>Bilinen sınırlar ve test kapsamı</summary>

- **Linux:** Gerçek KDE Plasma 6 Wayland, X11 (`Xvfb`), başsız gerçek Sway 1.10 ve GNOME Shell 48 üzerinde; Hyprland, `i3`, `niri` ve `labwc` için sahte IPC ile test edildi. GNOME'da paket içi eklenti (`computer-use-linux setup-gnome`) yerel pencere yönetimi ve sanal kalemle arka plan girdisi açar (kurulu değilse AT-SPI'ye düşer).
- **Windows:** Wine 10'da (Notepad ve `cmd.exe`) test edildi; fiziksel Windows 10/11 donanımında henüz doğrulanmadı. Wine'ın UIA'sı ağaç gezemediği için isimle tıklama orada sınanamadı; yönetici pencereleri için yükseltilmiş süreç gerekir (UIPI).
- **macOS:** Kodu yazıldı ve sahte Quartz ile test edildi (`tests/test_macos_logic.py`), gerçek Mac donanımında henüz doğrulanmadı (önizleme sürümü).
- **Electron ve terminaller:** Electron/Chromium uygulamaları `cul launch <program>` ile başlatılmalıdır (çalışan tek-örnek uygulamalar yeniden başlatılmadan bayrağı almaz). Firefox tabanlı tarayıcılar ağacı varsayılan yayınlar. Konsole D-Bus yalnız görünen ekranı verir; geçmiş satırlar için `tmux` gerekir.
- **v0.7 yolları ve imleç:** Kalıcı KWin izleyici, tek komutta portal tık + imleç geri koyma ve daemon tarafında kırpma sahte servisle sınandı (`CUL_KWIN_WATCH=0` izleyiciyi kapatır; arka plan servisi Windows/macOS'ta varsayılan kapalıdır, `CUL_SERVICE=1`). Linux'ta görünür imleç penceresi X11/XWayland ister (XWayland'siz saf Wayland'de tıklama yine çalışır).

</details>

---

## Mimari ve testler

| Yol | Görev |
|---|---|
| [`core/computer_use_linux/desktop.py`](core/computer_use_linux/desktop.py) | Tek facade giriş noktası (`ComputerUseLinux`): eylem kapsamı, `--after`, `wait`, `click_text` |
| [`core/computer_use_linux/snapshot.py`](core/computer_use_linux/snapshot.py) | Kimlik kanıtlı `@sid:eN` anlık görüntü ref'leri, hızlı yol + katı doğrulama, fark |
| [`core/computer_use_linux/lease.py`](core/computer_use_linux/lease.py) | Makine çapında tek yazarlı fare/klavye girdi kirası |
| [`core/computer_use_linux/platforms/`](core/computer_use_linux/platforms) | İşletim sistemi sözleşmesi (`base.py`): Linux (KWin, GNOME ext, wlroots, X11), Windows, macOS |
| [`core/computer_use_linux/backends/`](core/computer_use_linux/backends) | UI ağacı ve terminal sürücüleri: AT-SPI (`gui.py`), UIA (`uia.py`), AX (`ax.py`), `tmux`/PTY (`tui.py`) |
| [`core/computer_use_linux/portal_input.py`](core/computer_use_linux/portal_input.py) | Root'suz Wayland `RemoteDesktop` + `ScreenCast` / PipeWire daemon'ı |
| [`core/computer_use_linux/kwin.py`](core/computer_use_linux/kwin.py) | KWin pencere betikleri, imleç sorguları ve kalıcı izleyici |
| [`core/computer_use_linux/terminals.py`](core/computer_use_linux/terminals.py) | Canlı masaüstü terminal sürücüleri (Konsole, `tmux`, `kitty`, `wezterm`, `screen`) |
| [`core/computer_use_linux/agent_cursor.py`](core/computer_use_linux/agent_cursor.py) | Çok platformlu click-through imleç daemon'ı + `xcursor.py`, `wincursor.py`, `maccursor.py` |
| [`adapters/`](adapters) | CLI (+ sıcak servis), MCP (`stdio`), sıfır bağımlılıklı HTTP sunucusu, ajan döngüsü, skill |
| [`gnome-shell-extension/`](gnome-shell-extension) | Paket içi GNOME Shell eklentisi (`computer-use-linux@m3lonxd`) |
| [`tests/`](tests) | İzole masaüstü sandbox'ları, birim testleri ve hız bütçesi ölçümleri |

```bash
tests/run_all.sh
```

Girdi enjeksiyonu testleri gerçek masaüstüne ve farene dokunmayan izole ortamlarda koşar (`tests/sandbox.sh` ile ayrı D-Bus, sanal KWin, portal ve PipeWire; `Xvfb`; başsız Sway; başsız GNOME ve Wine 10 içinde gerçek Windows Python). Ek testler ref kaymasını ve eşzamanlı kirayı (`tests/test_snapshot.py`), Xvfb içinde gerçek GTK AT-SPI hızlı yolunu (`tests/test_atspi_fast.py`), gerçek Electron'u (`CUL_ELECTRON=/yol/electron`), sahte Quartz'ı (`tests/test_macos_logic.py`) ve hız bütçelerini (`tests/test_speed.py`) kapsar.

---

## Kaynaklar ve katkı

- **Belgeler:** [Web sitesi](https://computeruselinux.vercel.app/tr/) · [Sistem bağımlılıkları](docs/DEPENDENCIES.tr.md) · [Harness matrisi](docs/HARNESSES.tr.md) · [English README](README.md)
- **Katkı:** [CONTRIBUTING.md](CONTRIBUTING.md) dosyasını okuyabilir, [Katkıya Başla tartışmasına](https://github.com/omerdeb/computer-use-linux/discussions/93) uğrayabilir ya da [`good first issue`](https://github.com/omerdeb/computer-use-linux/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) ve [`help wanted`](https://github.com/omerdeb/computer-use-linux/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22) etiketlerine bakabilirsin. Katkılar memnuniyetle karşılanır — issue veya PR açmak için yıldız şart değil (yıldız vermek her zaman destek olur!).
- **Güvenlik:** Güvenlik açıklarını [SECURITY.md](SECURITY.md) üzerinden gizlice bildir.
- **Üçüncü parti bildirimleri:** [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — girdi kirası ve anlık görüntü ref fikirleri [`vercel-labs/agent-desktop`](https://github.com/vercel-labs/agent-desktop) (Apache-2.0) projesinden; ek compositor, terminal, AT-SPI sertleştirmesi ve arka plan girdi kanalları [`agent-sh/computer-use-linux`](https://github.com/agent-sh/computer-use-linux) (MIT) projesinden uyarlanmıştır.
- **omerdeb'in diğer projeleri:** [Zen Browser Lite](https://github.com/omerdeb/zen-browser-lite) ([site](https://zenbrowserlite.vercel.app)) · [NexGuard](https://github.com/omerdeb/nexguard) ([site](https://nexguard.duckdns.org)) · [MAD68 HE Studio](https://github.com/omerdeb/mad68-linux) · [Colab LLM Launcher](https://github.com/omerdeb/colab-llm-launcher) · [YouTube](https://www.youtube.com/@omerdeb)
- **Lisans:** [MIT](LICENSE) · Geliştiren: [omerdeb](https://github.com/omerdeb)

### Katkıda Bulunanlar

Çoğu `good first issue` **%100 başsız (headless)** çalışır (masaüstü oturumu gerekmez) ve 5 dakikadan kısa sürer — [buradan başla](https://github.com/omerdeb/computer-use-linux/discussions/93).

<a href="https://github.com/omerdeb/computer-use-linux/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=omerdeb/computer-use-linux" alt="computer-use-linux katkıda bulunanları" />
</a>
