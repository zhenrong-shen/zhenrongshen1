"""위험 워딩 사전(rule dictionary)을 읽고 쓰는 모듈."""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path


def _default_dict_path() -> Path:
    """기본 사전 파일 경로를 계산한다.

    PyInstaller로 만든 .exe(onefile) 안에서는 번들된 파일이 실행할 때마다
    임시 폴더에 풀렸다가 종료 시 삭제되므로, 그 안의 risk_dictionary.json에
    그대로 저장하면 앱을 껐다 켤 때마다 사용자가 수정한 내용이 사라진다.
    .exe로 실행 중일 때는 .exe 옆에 별도 복사본을 두고 그걸 읽고 쓰게 해서
    수정 내용이 계속 남아있게 한다."""
    bundled_path = Path(__file__).parent / "risk_dictionary.json"

    if getattr(sys, "frozen", False):
        external_path = Path(sys.executable).parent / "risk_dictionary.json"
        if not external_path.exists() and bundled_path.exists():
            external_path.write_text(bundled_path.read_text(encoding="utf-8"), encoding="utf-8")
        return external_path

    return bundled_path


DEFAULT_DICT_PATH = _default_dict_path()


@dataclass
class Rule:
    id: str
    category: str
    risk_level: str
    keywords: list[str]
    reason: str
    suggestion: str

    @staticmethod
    def from_dict(d: dict) -> "Rule":
        return Rule(
            id=d["id"],
            category=d["category"],
            risk_level=d["risk_level"],
            keywords=list(d.get("keywords", [])),
            reason=d.get("reason", ""),
            suggestion=d.get("suggestion", ""),
        )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "category": self.category,
            "risk_level": self.risk_level,
            "keywords": self.keywords,
            "reason": self.reason,
            "suggestion": self.suggestion,
        }


def load_rules(path: Path | str = DEFAULT_DICT_PATH) -> list[Rule]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return [Rule.from_dict(r) for r in data.get("rules", [])]


def save_rules(rules: list[Rule], path: Path | str = DEFAULT_DICT_PATH) -> None:
    payload = {"version": 1, "rules": [r.to_dict() for r in rules]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def next_rule_id(rules: list[Rule]) -> str:
    nums = []
    for r in rules:
        if r.id.startswith("R") and r.id[1:].isdigit():
            nums.append(int(r.id[1:]))
    n = (max(nums) + 1) if nums else 1
    return f"R{n:03d}"
