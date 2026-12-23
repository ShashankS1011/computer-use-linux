# Computer Use Linux — Harness Kurulum Matrisi

<p><a href="./HARNESSES.md">English</a> · <strong>Türkçe</strong></p>

Her harness bir yetenek seviyesine göre en uygun adaptörü kullanır.
Hiçbiri diğerine bağımlı değildir — biri çalışmıyorsa diğeri devrede.

| Harness / İstemci | Adaptör | Kurulum | Not |
|---|---|---|---|
| **Claude Desktop** | MCP | `claude_desktop_config.json`'a `mcpServers.computer-use-linux` ekle | 32 araç + kaynaklar |
| **Claude Code** | Skill + CLI | bu repoyu `~/.claude/skills/`e bağla, `computer-use-linux` PATH'te | `/computer-use-linux` skill'i |
| **Cursor** | MCP | `.cursor/mcp.json` | stdio |
| **Continue / Roo** | MCP | MCP yapılandırması | stdio |
| **Aider** | CLI | `computer-use-linux` PATH'te; ajan komutu çalıştırır | metin |
| **Codex CLI / Gemini CLI** | CLI | shell erişimi yeterli | metin |
| **Özel / proxy'lenmiş CLI** | CLI | `computer-use-linux ...` komutlarını kabukta çalıştır | evrensel |
| **HTTP-tabanlı uzak ajan** | HTTP | `CUL_TOKEN=X computer-use-linux-http --port 8788` veya `deploy/install-service.sh` | stdlib |
| **Tool-calling'siz model** | Metin protokolü | `computer-use-linux-agent --model-cmd "..." --goal "..."` | ajan döngüsü |
| **Görsel model** | CLI + screenshot | `computer-use-linux screenshot /tmp/s.png` | piksel |
| **Başsız sunucu (GUI yok)** | CLI/HTTP (TUI) | sadece `run`/`screen`/`keys` | otomatik |

## MCP yapılandırma örnekleri

**Claude Desktop** (`~/.config/Claude/claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "computer-use-linux": {
      "command": "/home/KULLANICI/bin/computer-use-linux-mcp"
    }
  }
}
```

**Cursor** (`.cursor/mcp.json` proje kökünde):
```json
{ "mcpServers": { "computer-use-linux": { "command": "/home/KULLANICI/bin/computer-use-linux-mcp" } } }
```
Yolu kendi sisteminden al: `command -v computer-use-linux-mcp` (MCP istemcileri `~`'yi açmaz).

**VS Code** (`.vscode/mcp.json` proje kökünde):
```json
{ "servers": { "computer-use-linux": { "type": "stdio", "command": "/home/KULLANICI/bin/computer-use-linux-mcp" } } }
```

**Windsurf** (`~/.codeium/windsurf/mcp_config.json`):
```json
{ "mcpServers": { "computer-use-linux": { "command": "/home/KULLANICI/bin/computer-use-linux-mcp" } } }
```

**Cline / Roo Code** (Cline: MCP Servers → Configure → `cline_mcp_settings.json`; Roo Code: `.roo/mcp.json`):
```json
{ "mcpServers": { "computer-use-linux": { "command": "/home/KULLANICI/bin/computer-use-linux-mcp", "disabled": false } } }
```

**Gemini CLI** (`~/.gemini/settings.json`):
```json
{ "mcpServers": { "computer-use-linux": { "command": "/home/KULLANICI/bin/computer-use-linux-mcp" } } }
```

## Skill kurulumu (Claude Code / Claude Desktop skills)

```bash
mkdir -p ~/.claude/skills/computer-use-linux
cp computer-use-linux/adapters/skill/computer-use-linux.md ~/.claude/skills/computer-use-linux/SKILL.md
```
Ardından `computer-use-linux` komutu PATH'te olsun (`install.sh` bunu kurar).
Skill, `computer-use-linux` komutlarını ne zaman ve nasıl kullanacağını ajana anlatır.

## Metin protokolü (herhangi bir model)

Model arayüzü evrenseldir: **stdin → prompt, stdout → metin**. Yani:

```bash
# Yerel ollama
computer-use-linux-agent --model-cmd "ollama run qwen2.5" --goal "Firefox'u aç, duckduckgo'ya git"

# simonw/llm
computer-use-linux-agent --model-cmd "llm -m gpt-4o-mini" --goal "..."

# Proxy'lenmiş özel CLI
computer-use-linux-agent --model-cmd "my-internal-llm chat --quiet" --goal "..."

# Sahte/test modeli
computer-use-linux-agent --model-cmd "python3 my_mock.py" --goal "test"
```

Model, yanıtında `computer-use-linux ...` satırları yazar (ister `TOOL:` önekiyle ister
düz); wrapper ilkini çalıştırır, sonucu modele geri besler, `DONE:` görünce
durur. Böylece **tool-calling desteği olmayan modeller bile ajan olur.**

## Ortam değişkenleri

| Değişken | Etki |
|---|---|
| `CUL_BIN` | `install.sh` wrapper dizini (varsayılan `~/bin`) |
| `CUL_TOKEN` / `CUL_TOKEN_FILE` | HTTP adaptörü için Bearer token (veya onu içeren dosya) |
| `PYTHONPATH` | wrapper'lar otomatik ayarlar; elle kullanımda `core/` ekle |
| `CUL_SERVICE` | `0`: CLI arka plan servisini kullanma; `1`: macOS/Windows'ta da aç (Linux'ta varsayılan açık) |
| `CUL_SERVICE_IDLE` | servis bu kadar sn boşta kalınca kapanır (varsayılan 300; `--agent` ile adlı ajanlarda 120) |
| `CUL_STRICT` | `1`: ref hızlı yolunu kapat, her eylemde tüm ağacı oku (ikiz öğe denetimi) |
| `CUL_TRACE` | `1`: her adımın süresi stderr'e |
| `CUL_CURSOR_MS` | ajan imlecinin süzülme süresi (varsayılan 300; tık imleç varınca atılır) |
| `CUL_CURSOR_THEME` | ajan imleci görünümü: boş = kuruluysa Material Bibata renk temaları (varsayılan Mint, her ajana bir renk), değilse kendi yumuşak okumuz; `arrow` = hep kendi ok, `tint` = temanın oku boyalı, `1` = tema olduğu gibi |
| `CUL_SETTLE` | `--after` öncesi arayüzün durulma beklemesi, sn (varsayılan 0.15) |
| `CUL_TREE_NODES` / `CUL_TREE_MS` | ağaç okuma bütçesi (varsayılan 5000 düğüm / 10000 ms) |
| `CUL_KWIN_WATCH` | `0`: uzun ömürlü süreçte KWin kalıcı izleyicisini kapat |
| `CUL_LEASE_TIMEOUT` | Başka bir ajanın tuttuğu fiziksel girdi kilidini bekleme süresi, sn (varsayılan 15; `0` = tek deneme, bekleme yok) |
| `CUL_DEVTOOLS` | Tarayıcı sekmelerine arka plan klavye girdisi için DevTools portu (veya bir `DevToolsActivePort` dosyasının mutlak yolu); varsayılan tanımsız |
| `CUL_SERVICE_TIMEOUT` | CLI'nin arka plan servisinin yanıtını bekleme süresi, sn; sonra hata verir (varsayılan 600) |
| `CUL_UIA_TLB` | Wine altında Windows UIA arka ucu için UIAutomation tür kitaplığı (`.tlb`) yolu; varsayılan System32'deki `UIAutomationCore.dll` |
| `CUL_HTTP_FROM_SHOT` | `1`: HTTP adaptörü koordinatları varsayılan olarak son ekran görüntüsünün pikselleri sayar (`--from-shot-default` ile aynı; varsayılan `0` = ekran pikselleri). İsteğin kendi `from_screenshot` değeri her zaman geçerlidir |

## Sorun giderme

| Belirti | Çözüm |
|---|---|
| `computer-use-linux caps` → GUI kapalı | `sudo apt install python3-gi gir1.2-atspi-2.0` |
| `type`/`key`/`click X Y` çalışmıyor | `computer-use-linux setup` → KDE izninde Share; `computer-use-linux caps` portal durumunu gösterir |
| Electron iç butonları görünmüyor | uygulamayı kapatıp `computer-use-linux launch <program>` ile başlat |
| MCP'de araç yok | `pip install mcp`; wrapper `computer-use-linux-mcp` kullan |
| `computer-use-linux: command not found` | `export PATH="$HOME/bin:$PATH"` |
