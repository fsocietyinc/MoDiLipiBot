# IndicXlit v1.0 · Roman to Indic

[AI4Bharat IndicXlit](https://github.com/AI4Bharat/IndicXlit) by AI4Bharat. See [LICENSE](LICENSE) for the MIT notice. The source model was trained on Aksharantar. See Madhani et al., [Aksharantar](https://arxiv.org/abs/2205.03018), 2022.

This directory contains the unmodified English-to-Indic INT8 ONNX encoder, incremental decoder and vocabulary from [wasi-master/indicxlit-onnx at d9399ad9426d6e78ffd9a6b1792adb91e480776c](https://huggingface.co/wasi-master/indicxlit-onnx/tree/d9399ad9426d6e78ffd9a6b1792adb91e480776c). The `indicxlit-latin-*` files are for the reverse direction and are excluded.

The loader verifies each file against the SHA-256 digests in `src/modilipi_bot/indicxlit.py` before inference. If updating the model, check the model card and license, replace the files together, update the revision and hashes, then run the prediction tests.
