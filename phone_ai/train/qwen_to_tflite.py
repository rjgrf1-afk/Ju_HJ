"""litert-torch 의 Qwen 변환 예제를 메모리를 덜 쓰는 방식으로 돌린다.

기본 방식은 1.5B 모델에 메모리를 약 33GB 쓴다 (Kaggle 29GB, Colab 무료 12.7GB 로는 모자람).
litert-torch 의 lightweight_conversion 을 켜면 가중치를 필요할 때만 읽어서 약 20GB 로 줄고,
시간도 19분에서 5분으로 준다. 0.5B 로 비교했을 때 결과 모델의 출력은 기본 방식과 같았다.
옵션은 원래 예제와 같다.

    python qwen_to_tflite.py --checkpoint_path=... --model_size=1.5b --output_path=... ...
"""

import functools

from absl import app
from litert_torch._convert import interface

_original_convert = interface.Converter.convert


@functools.wraps(_original_convert)
def _lightweight_convert(self, *args, **kwargs):
    kwargs.setdefault("lightweight_conversion", True)
    return _original_convert(self, *args, **kwargs)


interface.Converter.convert = _lightweight_convert

from litert_torch.generative.examples.qwen import convert_to_tflite as example  # noqa: E402

if __name__ == "__main__":
    app.run(example.main)
