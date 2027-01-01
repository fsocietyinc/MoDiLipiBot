# MoDiLipiBot | मोडी लिपी बॉट

[Open in Telegram · टेलिग्रामवर वापरा](https://t.me/marathiMoDiLiPibot)

| Dawn | Tide | Night |
| --- | --- | --- |
| ![मराठी भाषा, माझा अभिमान in Modi on a warm pink gradient](assets/previews/dawn.png) | ![नमस्कार in Modi on a blue-green gradient](assets/previews/tide.png) | ![जुनी लिपी, नवे शब्द in Modi in a dark window](assets/previews/night.png) |

### मराठी

देवनागरीत तुमचं नाव, एखादं वाक्य किंवा सुविचार पाठवा. बॉट तुम्हाला मोडी लिपीतला मजकूर आणि त्याचं चित्र एकाच संदेशात पाठवतो.

- प्रत्येक नवीन चित्र macOS शैलीत **Dawn** रंगसंगतीसह तयार होतं. रंगसंगती बदलण्यासाठी **Tide** किंवा **Night** निवडा.
- **Copy Modi** दाबून मोडी मजकूर कॉपी करा. मोठ्या मजकुरासाठी चित्राखालच्या मजकुरावर टॅप करा.
- **Save PNG** दाबून पूर्ण आकाराचं चित्र फाइल म्हणून मिळवा.

### English

Send Devanagari text in Marathi, Hindi or Sanskrit. The bot transliterates it into Modi and sends a macOS-style image with a copyable caption.

- Each new image starts with the **Dawn** macOS window. Tap **Tide** or **Night** to change that image, or **Dawn** to switch back.
- Tap **Copy Modi** for short passages or tap the formatted caption for longer ones.
- **Save PNG** sends a 1920×1080 file with the selected theme, preserving the original pixels.

The bot draws the window and gradients locally. Only empty templates are cached. Theme changes and downloads use the text in the Telegram caption.

For text too long for a caption, the bot sends the full text separately and attaches a PNG if it fits. If a passage is too long to render legibly, send it in shorter sections.

### Commands | कमांड्स

- `/start` and `/help` offer **Try an example** and **Write my own**.
- `/generate` prompts for a reply.
- `/generate मराठी भाषा, माझा अभिमान` converts the supplied text, including paragraph breaks.

## Setup | स्थापना

Create a bot with `/newbot` in [@BotFather](https://t.me/BotFather). Keep its token private. Create a file named `.env` in the project root with this line, replacing the placeholder.

```dotenv
TOKEN=your_bot_token_here
```

Run only one polling instance per token.

### Docker Compose

```sh
docker compose up --build -d
docker compose logs -f modilipibot
```

The build checks that Pillow can shape Modi text with RAQM and render a sample with the packaged font. Compose supplies the token at runtime. The bot generates images in memory and requires no writable output directory.

### Local development

Use Python 3.13 and [uv](https://docs.astral.sh/uv/). Run these commands from the project root.

```sh
uv sync --locked
uv run --env-file .env bot
```

If you already export `TOKEN` in your shell, run `uv run bot` instead.

For correct rendering of vowel marks and conjuncts, check that Pillow can load RAQM.

```sh
uv run python -c 'from PIL import features; print(features.check("raqm"))'
```

If the result is `False`, the bot warns at startup and uses basic text layout. On Debian, install `libfribidi0`. On macOS with Homebrew, run the following before starting the bot and repeat the check.

```sh
brew install fribidi
export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix fribidi)/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
```

### Tests and packaging

The tests use real transliteration and rendering with mocked Telegram replies. They need no bot token.

```sh
uv run --locked python -m unittest discover -v
uv run --locked ruff check .
uv run --locked ruff format --check .
uv build
```

Edit direct dependencies in `pyproject.toml`. After dependency changes, run `uv lock` and regenerate the runtime requirements for pip users.

```sh
uv export --locked --no-dev --no-emit-project --no-hashes --output-file requirements.txt
```
