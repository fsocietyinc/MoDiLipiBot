# MoDiLipiBot | मोडी लिपी बॉट

**v0.4.0** · [Open in Telegram · टेलिग्रामवर वापरा](https://t.me/marathiMoDiLiPibot)

`prasad` किंवा `प्रसाद` पाठवा. मोडी लिपीतला मजकूर आणि त्याचं चित्र मिळवा.

Send Marathi in English letters or Devanagari to get copyable Modi text and a macOS-style image. You can also send Hindi or Sanskrit in Devanagari.

<p align="center">
  <a href="assets/previews/telegram-night.png">
    <img src="assets/previews/telegram-night.png" width="680" alt="Telegram conversation showing /generate, the reply नमस्कार, and its Modi image with Night selected, Copy Modi and Save PNG." />
  </a>
  <br />
  <em>‘नमस्कार’ मोडी लिपीत · Night theme selected in Telegram</em>
</p>

## वापर कसा करावा

1. बॉटला तुमचं नाव, एखादं वाक्य किंवा सुविचार पाठवा. ग्रुपमध्ये इंग्रजी अक्षरांत लिहिताना `/generate prasad` वापरा.
2. इंग्रजी अक्षरांत लिहिल्यास बॉट आधी मराठी शब्दलेखन ओळखतो. उदा. `prasad` → `प्रसाद` → `𑘢𑘿𑘨𑘭𑘰𑘟`. शब्दलेखन चुकलं तर योग्य शब्द देवनागरीत पाठवा.
3. चित्राची रंगसंगती बदलण्यासाठी **Dawn**, **Tide** किंवा **Night** निवडा. **Copy Modi** दाबून मजकूर कॉपी करा किंवा **Save PNG** दाबून पूर्ण आकाराचं चित्र मिळवा.

## Try it in Telegram

In a private chat, type `prasad` or tap **Try prasad** after `/start`. In groups, use `/generate prasad` or reply to the bot’s prompt so ordinary English messages are ignored.

| Input | Marathi spelling | Modi |
| --- | --- | --- |
| `prasad` | प्रसाद | 𑘢𑘿𑘨𑘭𑘰𑘟 |
| `namaskar` | नमस्कार | 𑘡𑘦𑘭𑘿𑘎𑘰𑘨 |
| `majhe naav prasad aahe` | माझे नाव प्रसाद आहे | 𑘦𑘰𑘖𑘹 𑘡𑘰𑘪 𑘢𑘿𑘨𑘭𑘰𑘟 𑘁𑘮𑘹 |

[See the image for `prasad`](assets/previews/prasad.png)

The bot reads English letters as Marathi sounds. It shows the inferred spelling above the Modi text when the caption has room. For an exact spelling, send the word in Devanagari. If a message already contains Devanagari, Latin words in it stay as typed.

### Commands | कमांड्स

| Command | What happens |
| --- | --- |
| `/start` or `/help` | Choose **Try prasad** or **Write my own**. |
| `/generate` | Reply to the prompt with a name, line or quote. |
| `/generate नमस्कार` or `/generate namaskar` | Convert the supplied text immediately, preserving paragraph breaks. |

### Themes and downloads | रंगसंगती आणि चित्र

| Dawn | Tide | Night |
| --- | --- | --- |
| ![मराठी भाषा, माझा अभिमान in Modi on a warm pink gradient](assets/previews/dawn.png) | ![नमस्कार in Modi on a blue-green gradient](assets/previews/tide.png) | ![जुनी लिपी, नवे शब्द in Modi in a dark window](assets/previews/night.png) |

Every new image starts with **Dawn**. Tap a theme to update the same Telegram message. **Copy Modi** copies short passages. For longer ones, tap the formatted text. **Save PNG** sends the selected image as a 1920×1080 file.

If the text exceeds Telegram’s caption limit, the bot sends it separately and attaches a PNG when it fits. For passages too long to fit legibly in one image, send shorter sections.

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

The build checks RAQM text shaping, renders a sample with the packaged font and verifies that IndicXlit converts `prasad` to `प्रसाद`. Compose supplies the token at runtime. The bot generates images in memory and requires no writable output directory.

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

### Offline Marathi model

[AI4Bharat IndicXlit](https://github.com/AI4Bharat/IndicXlit) converts Romanized Marathi to Devanagari. Aksharamukha then converts the Devanagari text to Modi.

The Python package includes the [pinned INT8 ONNX export](https://huggingface.co/wasi-master/indicxlit-onnx/tree/d9399ad9426d6e78ffd9a6b1792adb91e480776c) of IndicXlit v1.0, approximately 13 MB. The CPU runtime verifies the bundled files against their SHA-256 checksums on first use. No separate model download, external transliteration API or GPU is required. Only the ONNX sessions and empty image templates persist across requests.

The model reads individual words with the Marathi token `__mr__`. Explicit diacritics, unsupported words and failures use a local ITRANS fallback. The word `modi` defaults to the script name मोडी. Send exact spellings in Devanagari when the pronunciation is ambiguous.

See [model provenance and attribution](src/modilipi_bot/assets/indicxlit/README.md) and [MIT license](src/modilipi_bot/assets/indicxlit/LICENSE).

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
