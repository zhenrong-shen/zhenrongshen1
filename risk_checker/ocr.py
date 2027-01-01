"""이미지에서 텍스트를 추출하는 OCR 모듈.

기본 엔진은 오프라인/무료인 Tesseract(한국어+영어)이다. 실제 채용공고 캡쳐는
배경색·컬럼 레이아웃·낮은 화면 해상도 등으로 단순 테스트 이미지보다 인식이
훨씬 어렵기 때문에, 전처리 방식(그레이스케일/이진화)과 페이지 분할 모드(PSM)를
여러 조합으로 시도한 뒤 가장 그럴듯한(한글·영문·숫자가 많이 나온) 결과를 고른다.

추후 상용 OCR(Naver Clova, Claude API 등)로 교체할 수 있도록 인터페이스를
함수 단위로 분리해 두었다.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from PIL import Image, ImageOps

# 캡쳐 이미지의 짧은 변을 최소 이 값 이상으로 키운다. 화면 캡쳐는 겉보기엔
# 해상도가 높아도(예: 1920px) 글자 자체는 작게 렌더링된 경우가 많아, 작지
# 않은 이미지도 어느 정도 업스케일해야 인식률이 올라간다.
MIN_SHORT_SIDE = 1600
# 너무 큰 이미지를 과도하게 키워 느려지는 것을 막는 상한선.
MAX_LONG_SIDE = 4000

# 시도해 볼 페이지 분할 모드 (psm).
# 6: 문단이 밀집된 균일한 텍스트 블록(채용공고 본문)에 적합.
# 4: 사이드바/여러 컬럼이 섞인 레이아웃에 적합.
_PSM_CANDIDATES = ["--psm 6", "--psm 4"]

_USEFUL_CHAR_RE = re.compile(r"[가-힣A-Za-z0-9]")


@dataclass
class OcrResult:
    text: str
    engine: str


def _score(text: str) -> int:
    """추출된 텍스트가 얼마나 '그럴듯한지' 점수화한다 (한글/영문/숫자 개수).
    OCR이 실패하면 보통 빈 문자열이거나 기호 위주의 쓰레기 문자열이 나오므로,
    이 점수가 높은 결과를 고르면 더 나은 결과를 선택할 수 있다."""
    return len(_USEFUL_CHAR_RE.findall(text))


def _resize(image: Image.Image) -> Image.Image:
    short_side = min(image.size)
    long_side = max(image.size)
    if short_side <= 0:
        return image

    scale = 1.0
    if short_side < MIN_SHORT_SIDE:
        scale = MIN_SHORT_SIDE / short_side
    if long_side * scale > MAX_LONG_SIDE:
        scale = MAX_LONG_SIDE / long_side

    if scale != 1.0:
        new_size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
        image = image.resize(new_size, Image.LANCZOS)
    return image


def _otsu_threshold(histogram: list[int]) -> int:
    """PIL Image.histogram()(그레이스케일, 256구간) 결과로 Otsu 이진화
    임계값을 계산한다. numpy/opencv 없이 표준 Otsu 알고리즘을 그대로 구현."""
    total = sum(histogram)
    if total == 0:
        return 128

    sum_total = sum(i * h for i, h in enumerate(histogram))
    sum_b = 0
    weight_b = 0
    max_variance = -1.0
    threshold = 128

    for i, h in enumerate(histogram):
        weight_b += h
        if weight_b == 0:
            continue
        weight_f = total - weight_b
        if weight_f == 0:
            break
        sum_b += i * h
        mean_b = sum_b / weight_b
        mean_f = (sum_total - sum_b) / weight_f
        variance_between = weight_b * weight_f * (mean_b - mean_f) ** 2
        if variance_between > max_variance:
            max_variance = variance_between
            threshold = i

    return threshold


def _preprocess_variants(image: Image.Image) -> list[Image.Image]:
    """서로 다른 전처리를 거친 이미지 후보들을 만든다. 배경/글자색 조합이
    다양한 실제 캡쳐 화면에서는 어떤 전처리가 잘 맞을지 미리 알 수 없으므로
    여러 후보를 만들어 두고 OCR 결과가 가장 좋은 쪽을 고른다."""
    image = ImageOps.exif_transpose(image)
    image = image.convert("L")  # 그레이스케일
    image = _resize(image)

    autocontrast = ImageOps.autocontrast(image)

    threshold = _otsu_threshold(autocontrast.histogram())
    binarized = autocontrast.point(lambda p: 255 if p > threshold else 0)

    return [autocontrast, binarized]


def extract_text(image: Image.Image, lang: str = "kor+eng") -> OcrResult:
    """단일 이미지에서 텍스트를 추출한다.

    전처리 2종 × PSM 모드 2종, 총 4가지 조합을 시도해 한글/영문/숫자가
    가장 많이 인식된 결과를 반환한다. tesseract 자체가 실행되지 않는 경우
    (언어팩 누락 등)에는 에러 내용을 텍스트로 돌려줘 화면에서 원인을 바로
    확인할 수 있게 한다."""
    import pytesseract

    variants = _preprocess_variants(image)

    best_text = ""
    best_score = -1
    last_error: Exception | None = None

    for variant in variants:
        for psm in _PSM_CANDIDATES:
            try:
                candidate = pytesseract.image_to_string(variant, lang=lang, config=psm).strip()
            except Exception as exc:  # pytesseract.TesseractError 등
                last_error = exc
                continue
            score = _score(candidate)
            if score > best_score:
                best_score = score
                best_text = candidate

    if best_score <= 0 and last_error is not None:
        return OcrResult(
            text=f"[OCR 실패: {last_error}]",
            engine=f"tesseract:{lang}",
        )

    return OcrResult(text=best_text, engine=f"tesseract:{lang}")


def extract_text_from_images(images: list[Image.Image], lang: str = "kor+eng") -> str:
    """여러 장으로 나눠 캡쳐한 이미지를 업로드 순서대로 이어 붙여 하나의
    공고 텍스트로 합친다 (한 건이 여러 장일 때 사용)."""
    parts = [extract_text(img, lang=lang).text for img in images]
    return "\n".join(p for p in parts if p)
