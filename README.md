# MoDiLipiBot | मोडी लिपी बॉट 

<p align="center">
  <img src="Chitra.jpg" width="400" alt="MoDiLipiBot Example" />
</p>

[👉 **Click here to use the Telegram Bot**](https://t.me/marathiMoDiLiPibot)

---

### मराठी

हा एक टेलिग्राम बॉट आहे जो देवनागरी (मराठी/हिंदी/संस्कृत) मजकूर ऐतिहासिक **मोडी लिपीत** रूपांतरित करतो आणि तो एक सुंदर, उच्च-गुणवत्तेच्या (High-Resolution) चित्राच्या रूपात परत पाठवतो. तुम्ही या बॉटचा वापर करून तुमचे विचार, वाक्ये आणि सुविचार जुन्या मोडी लिपीत जतन करून शेअर करू शकता.

**वैशिष्ट्ये:**
- देवनागरी ते मोडी लिपीत झटपट रूपांतर
- अतिशय सुबक आणि १०८०p (1080p) रिझोल्यूशनमध्ये चित्राची निर्मिती
- सहज कॉपी करता येणारा (1-tap copy) मोडी मजकूर

मजकूर एका चित्रात मावत नसेल, तर बॉट संपूर्ण मोडी मजकूर पाठवतो. चित्रासाठी मजकूर लहान भागांत विभागून पाठवा.

---

### English

This is a Telegram Bot that seamlessly transliterates Devanagari (Marathi/Hindi/Sanskrit) text into the historical **Modi script**. It then generates and returns a beautiful, high-resolution (1080p) image of the transliterated text. You can use this bot to preserve and share your thoughts, quotes, and sentences in the ancient Modi script.

**Features:**
- Instant transliteration from Devanagari to Modi Script
- Beautiful high-resolution (1920x1080) image generation
- Copyable Modi text, even when a passage is too long for one image

---

### Commands | कमांड्स

Send Devanagari text directly or use `/generate नमस्कार`. The bot sends copyable Modi text first, followed by a 1920×1080 PNG. It preserves paragraph breaks and reduces the font size for longer passages. If the passage still does not fit, the bot sends the full text and asks for a shorter passage.

- `/start` and `/help` show usage instructions.
- `/generate` prompts for a reply.
- `/generate <text>` converts the supplied text.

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

The build checks that Pillow can shape Modi text with RAQM and load the packaged font and background. Compose supplies the token at runtime. The bot generates images in memory and requires no writable output directory.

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
