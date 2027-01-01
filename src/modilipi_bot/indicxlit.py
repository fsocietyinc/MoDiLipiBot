"""Local Marathi inference for the pinned IndicXlit English-to-Indic ONNX export."""

from functools import cache
from hashlib import sha256
from pathlib import Path

import regex

MODEL_DIR = Path(__file__).with_name("assets") / "indicxlit"
SHA256 = {
    "indicxlit-encoder.int8.onnx": "c94cd7a2e048da5d6d7f3f46e00dce13a654cb4db7afdeb03d068d730da48ce8",
    "indicxlit-decoder.int8.onnx": "ba94caddf41ca54202f4a439677d7a3034f8ed9f32c3ae993d87c6cda3c3140d",
    "indicxlit-vocab.txt": "313b400545b4b08341ad10c33e2d73baaefb194c18e2d74bcdf00392efcdbea5",
}


def _verified(name: str) -> bytes:
    contents = (MODEL_DIR / name).read_bytes()
    if sha256(contents).hexdigest() != SHA256[name]:
        raise ValueError(f"IndicXlit checksum mismatch for {name}")
    return contents


class IndicXlit:
    """One encoder and decoder per process. Decoder state stays local to a word."""

    def __init__(self) -> None:
        import onnxruntime as ort

        ort.disable_telemetry_events()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.encoder, self.decoder = (
            ort.InferenceSession(
                _verified(f"indicxlit-{part}.int8.onnx"),
                options,
                providers=["CPUExecutionProvider"],
            )
            for part in ("encoder", "decoder")
        )

        vocab = _verified("indicxlit-vocab.txt").decode().splitlines()
        source = [line[2:] for line in vocab if line.startswith("s\t")]
        self.source = {token: index for index, token in enumerate(source)}
        self.target = [line[2:] for line in vocab if line.startswith("t\t")]
        self.marathi = self.source["__mr__"]
        self.eos = self.target.index("</s>")

    def predict(self, word: str) -> str | None:
        """Decode a lowercase ASCII word, falling back on invalid or runaway output."""
        import numpy as np

        if not regex.fullmatch("[a-z]{1,48}", word):
            return None

        tokens = [self.marathi, *(self.source[c] for c in word), self.source["</s>"]]
        cross_k, cross_v = self.encoder.run(None, {"src": np.array([tokens], np.int64)})
        # Six decoder layers, batch one, four heads, zero prior steps, head size 64.
        past_k = past_v = np.empty((6, 1, 4, 0, 64), dtype=np.float32)
        token = self.eos  # Fairseq uses EOS as the initial decoder token.
        chars = []
        for step in range(2 * len(word) + 6):
            logp, past_k, past_v = self.decoder.run(
                None,
                {
                    "token": np.array([[token]], np.int64),
                    "pos": np.array([step], np.int64),
                    "self_k": past_k,
                    "self_v": past_v,
                    "cross_k": cross_k,
                    "cross_v": cross_v,
                },
            )
            token = int(logp[0].argmax())
            if token == self.eos:
                result = "".join(chars)
                if regex.fullmatch(r"[\u0904-\u0939][\u0900-\u097f]*", result):
                    return result
                return None
            chars.append(self.target[token])
        return None


@cache
def model() -> IndicXlit:
    return IndicXlit()
