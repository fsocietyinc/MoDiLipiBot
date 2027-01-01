# MoDiLipiBot | मोडी लिपी बॉट

[Open in Telegram · टेलिग्रामवर वापरा](https://t.me/marathiMoDiLiPibot)

| Dawn | Tide | Night |
| --- | --- | --- |
| ![मराठी भाषा, माझा अभिमान in Modi on a warm pink gradient](assets/previews/dawn.png) | ![नमस्कार in Modi on a blue-green gradient](assets/previews/tide.png) | ![जुनी लिपी, नवे शब्द in Modi in a dark window](assets/previews/night.png) |

### मराठी

तुमचं नाव, एखादं वाक्य किंवा सुविचार देवनागरीत किंवा इंग्रजी अक्षरांत पाठवा. बॉट तुम्हाला मोडी लिपीतला मजकूर आणि त्याचं चित्र एकाच संदेशात पाठवतो.

- उदाहरणार्थ, `prasad` पाठवल्यावर बॉट आधी `प्रसाद` आणि मग त्याचं मोडी रूप तयार करतो. मराठी शब्दलेखन चुकलं तर योग्य शब्द देवनागरीत पाठवा.
- प्रत्येक नवीन चित्र macOS शैलीत **Dawn** रंगसंगतीसह तयार होतं. रंगसंगती बदलण्यासाठी **Tide** किंवा **Night** निवडा.
- **Copy Modi** दाबून मोडी मजकूर कॉपी करा. मोठ्या मजकुरासाठी चित्राखालच्या मजकुरावर टॅप करा.
- **Save PNG** दाबून पूर्ण आकाराचं चित्र फाइल म्हणून मिळवा.

### English

Send Marathi in English letters or send Devanagari text in Marathi, Hindi or Sanskrit. The bot returns a macOS-style image with a copyable Modi caption.

| Input | Marathi spelling | Modi |
| --- | --- | --- |
| `prasad` | प्रसाद | 𑘢𑘿𑘨𑘭𑘰𑘟 |
| `namaskar` | नमस्कार | 𑘡𑘦𑘭𑘿𑘎𑘰𑘨 |
| `majhe naav prasad aahe` | माझे नाव प्रसाद आहे | 𑘦𑘰𑘖𑘹 𑘡𑘰𑘪 𑘢𑘿𑘨𑘭𑘰𑘟 𑘁𑘮𑘹 |

Roman input is read phonetically as Marathi. The bot runs [AI4Bharat IndicXlit](https://github.com/AI4Bharat/IndicXlit) locally to infer Marathi, then Aksharamukha converts Devanagari to Modi. It does not translate the meaning of English sentences. Check the inferred Marathi spelling above the Modi caption when space permits. Send the correct Devanagari form for an exact spelling. If a message already contains Devanagari, Latin words in it are left as typed.

- Each new image starts with the **Dawn** macOS window. Tap **Tide** or **Night** to change that image, or **Dawn** to switch back.
- Tap **Copy Modi** for short passages or tap the formatted caption for longer ones.
- **Save PNG** sends a 1920×1080 file with the selected theme, preserving the original pixels.

The bot draws the window and gradients locally. The image cache holds only empty templates. Theme changes and downloads use the text in the Telegram caption.

For text too long for a caption, the bot sends the full text separately and attaches a PNG if it fits. If a passage is too long to render legibly, send it in shorter sections.

[Preview the result for `prasad`](assets/previews/prasad.png)

### Commands | कमांड्स

- `/start` and `/help` offer **Try prasad** and **Write my own**.
- `/generate` prompts for a reply.
- Type `prasad` directly in a private chat. In groups, use `/generate prasad` or reply to the bot’s prompt so ordinary English messages are ignored.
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

### Offline Marathi model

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
