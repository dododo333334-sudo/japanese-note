#!/usr/bin/env python3
"""Unit tests for furigana alignment."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


def _load():
    path = Path(__file__).with_name("add_note.py")
    spec = importlib.util.spec_from_file_location("add_note", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


add_note = _load()


def ruby(surface: str, reading: str) -> str:
    segments, fallback = add_note.align_reading(surface, reading)
    if fallback:
        return "FALLBACK " + add_note_format(segments)
    return add_note_format(segments)


def add_note_format(segments: list[dict]) -> str:
    parts = []
    for segment in segments:
        if segment.get("r"):
            parts.append(f"{segment['t']}({segment['r']})")
        else:
            parts.append(segment["t"])
    return "".join(parts)


class AlignReadingTest(unittest.TestCase):
    def test_compound_between_kana(self) -> None:
        self.assertEqual(
            ruby("袋はご利用ですか", "ふくろはごりようですか"),
            "袋(ふくろ)はご利用(りよう)ですか",
        )

    def test_okurigana(self) -> None:
        self.assertEqual(ruby("温めますか", "あたためますか"), "温(あたた)めますか")

    def test_honorific_prefix(self) -> None:
        self.assertEqual(ruby("お願いします", "おねがいします"), "お願(ねが)いします")

    def test_katakana_word(self) -> None:
        self.assertEqual(
            ruby("ポイントカードはお持ちですか", "ポイントカードはおもちですか"),
            "ポイントカードはお持(も)ちですか",
        )

    def test_daijoubu(self) -> None:
        self.assertEqual(ruby("大丈夫です", "だいじょうぶです"), "大丈夫(だいじょうぶ)です")

    def test_motte_imasen(self) -> None:
        self.assertEqual(ruby("持っていません", "もっていません"), "持(も)っていません")

    def test_punctuation_sentence(self) -> None:
        self.assertEqual(
            ruby("まっすぐ行って、信号を右です。", "まっすぐいって、しんごうをみぎです。"),
            "まっすぐ行(い)って、信号(しんごう)を右(みぎ)です。",
        )

    def test_anchor_also_inside_kanji_reading(self) -> None:
        self.assertEqual(ruby("聞きます", "ききます"), "聞(き)きます")

    def test_identical_kana_has_no_ruby(self) -> None:
        segments, fallback = add_note.align_reading("すみません", "すみません")
        self.assertFalse(fallback)
        self.assertEqual(segments, [{"t": "すみません"}])

    def test_wifi_reading_stays_on_the_latin_word(self) -> None:
        segments, fallback = add_note.align_reading(
            "Wi-Fiはありますか？",
            "ワイファイはありますか？",
            add_note.load_overrides(),
        )
        self.assertFalse(fallback)
        self.assertEqual(add_note_format(segments), "Wi-Fi(ワイファイ)はありますか？")

    def test_arrival_and_outfit_keep_each_reading(self) -> None:
        overrides = add_note.load_overrides()
        arrived, arrived_fallback = add_note.align_reading("今来たところ", "いまきたところ", overrides)
        outfit, outfit_fallback = add_note.align_reading(
            "その服、似合ってるね",
            "そのふく、にあってるね",
            overrides,
        )
        self.assertFalse(arrived_fallback)
        self.assertFalse(outfit_fallback)
        self.assertEqual(add_note_format(arrived), "今(いま)来(き)たところ")
        self.assertEqual(add_note_format(outfit), "その服(ふく)、似合(にあ)ってるね")

    def test_weekend_free_splits_around_the_comma(self) -> None:
        segments, fallback = add_note.align_reading(
            "今度の週末、空いてる？",
            "こんどのしゅうまつ、あいてる？",
            add_note.load_overrides(),
        )
        self.assertFalse(fallback)
        self.assertEqual(
            add_note_format(segments),
            "今度(こんど)の週末(しゅうまつ)、空(あ)いてる？",
        )

    def test_comma_between_compounds_uses_override(self) -> None:
        segments, fallback = add_note.align_reading(
            "今夜、帰りたくないな",
            "こんや、かえりたくないな",
            add_note.load_overrides(),
        )
        self.assertFalse(fallback)
        self.assertEqual(
            add_note_format(segments),
            "今夜(こんや)、帰(かえ)りたくないな",
        )

    def test_override(self) -> None:
        segments, fallback = add_note.align_reading(
            "お願いします",
            "おねがいします",
            {"お願いします": [{"t": "お"}, {"t": "願", "r": "ねが"}, {"t": "いします"}]},
        )
        self.assertFalse(fallback)
        self.assertEqual(segments[1], {"t": "願", "r": "ねが"})


class GrammarParseTest(unittest.TestCase):
    def test_explanation_keeps_internal_separators(self) -> None:
        text = """日期：2026-11-15

【主題】
結帳

【句型】
a｜a｜甲

【單字】
b｜b｜乙

【文法】
禮貌體與普通體｜對陌生人和店員句尾用「です／ます」；跟朋友多用普通體。｜持っています／もっています／禮貌；持ってる／もってる／口語
"""
        note = add_note.parse_note(text)
        item = note["grammar"][0]
        self.assertEqual(item["explanation"], "對陌生人和店員句尾用「です／ます」；跟朋友多用普通體。")
        self.assertEqual(
            [(example["jp"], example["reading"], example["zh"]) for example in item["examples"]],
            [("持っています", "もっています", "禮貌"), ("持ってる", "もってる", "口語")],
        )
        self.assertEqual(note["_warnings"], [])

    def test_optional_reading_and_chinese(self) -> None:
        text = """日期：2026-11-16

【主題】
點餐

【句型】
a｜a｜甲

【單字】
b｜b｜乙

【文法】
人數的說法｜一人讀法特殊。｜一人です／ひとりです；これ
をだけ｜只有日文，沒有漢字。｜これ
"""
        note = add_note.parse_note(text)
        first, second = note["grammar"]
        self.assertEqual(first["examples"][0]["zh"], "")
        self.assertEqual(first["examples"][0]["reading"], "ひとりです")
        self.assertEqual(second["examples"][0], {"jp": "これ", "reading": "", "zh": ""})
        self.assertEqual(note["_warnings"], [])

    def test_kanji_without_reading_warns(self) -> None:
        text = """日期：2026-11-16

【主題】
點餐

【句型】
a｜a｜甲

【單字】
b｜b｜乙

【文法】
助詞｜說明。｜水を飲む；写真を撮る/しゃしんをとる/拍照
"""
        note = add_note.parse_note(text)
        self.assertEqual(note["grammar"][0]["examples"][0]["reading"], "")
        self.assertIn("水を飲む", note["_warnings"][0])
        warnings = add_note.attach_segments(note, {})
        bare = note["grammar"][0]["examples"][0]
        self.assertEqual(bare["segments"], [{"t": "水を飲む"}])
        ruby = note["grammar"][0]["examples"][1]
        self.assertEqual(add_note_format(ruby["segments"]), "写真(しゃしん)を撮(と)る")
        self.assertFalse(any("写真" in warning for warning in warnings))

    def test_halfwidth_separators(self) -> None:
        text = """日期：2026-11-16

【主題】
點餐

【句型】
a|a|甲

【單字】
b|b|乙

【文法】
點|說明|これをください/これをください/這個;水を飲む/みずをのむ
"""
        note = add_note.parse_note(text)
        examples = note["grammar"][0]["examples"]
        self.assertEqual(examples[0]["zh"], "這個")
        self.assertEqual(examples[1]["zh"], "")
        self.assertEqual(examples[1]["reading"], "みずをのむ")

    def test_topic_on_header_line(self) -> None:
        text = """日期：2026-11-17
【主題】餐廳點餐（二）：要水、筷子、收據與離店用語
【句型】
a｜a｜甲
【單字】
b｜b｜乙
"""
        note = add_note.parse_note(text)
        self.assertEqual(note["topic"], "餐廳點餐（二）：要水、筷子、收據與離店用語")

    def test_default_situation_and_tags(self) -> None:
        text = """日期：2026-11-20
【主題】時間
【情境】時間與數字
【句型】
こんばんは｜こんばんは｜晚安 #情境:招呼用語
右｜みぎ｜右邊#情境：新情境
普通｜普通｜留在預設
【文法】
點｜說明有／和；｜水を飲む／みずをのむ／喝水 #情境:搭車與買票
【單字】
半｜はん｜半
"""
        note = add_note.parse_note(text)
        self.assertEqual(note["situation"], "時間與數字")
        self.assertEqual(note["patterns"][0]["situation"], "招呼用語")
        self.assertEqual(note["patterns"][0]["jp"], "こんばんは")
        self.assertEqual(note["patterns"][0]["zh"], "晚安")
        self.assertEqual(note["patterns"][1]["situation"], "新情境")
        self.assertEqual(note["patterns"][1]["jp"], "右")
        self.assertEqual(note["patterns"][1]["zh"], "右邊")
        self.assertEqual(note["patterns"][2]["situation"], "時間與數字")
        self.assertEqual(note["grammar"][0]["situation"], "搭車與買票")
        self.assertEqual(note["grammar"][0]["explanation"], "說明有／和；")
        self.assertEqual(note["grammar"][0]["examples"][0]["jp"], "水を飲む")
        self.assertEqual(note["vocabulary"][0]["situation"], "時間與數字")
        warnings = add_note.attach_segments(note, {})
        self.assertFalse(any("#情境" in seg.get("t", "") for seg in note["patterns"][1]["segments"]))
        self.assertEqual(warnings, [])

    def test_missing_situation_is_uncategorized(self) -> None:
        text = """日期：2026-11-14
【主題】
沒有情境
【句型】
a｜a｜甲
【單字】
b｜b｜乙
"""
        note = add_note.parse_note(text)
        self.assertEqual(note["situation"], "未分類")
        self.assertEqual(note["patterns"][0]["situation"], "未分類")

    def test_second_topic_merges_without_dropping_the_first(self) -> None:
        first = add_note.parse_note(
            "日期：2026-11-21\n【主題】問價錢\n【情境】時間與數字\n【句型】\n円です｜えんです｜日圓\n【單字】\n円｜えん｜日圓\n"
        )
        first.pop("_warnings", None)
        second = add_note.parse_note(
            "日期：2026-11-21\n【主題】道別用語\n【情境】招呼用語\n【句型】\nまた明日ね｜またあしたね｜明天見\n【錯誤訂正】\nまだ明日ね｜また明日ね｜濁點不同\n"
        )
        second.pop("_warnings", None)
        add_note.attach_segments(second, {})
        merged = add_note.merge_notes(first, second)
        self.assertEqual(merged["topics"], ["問價錢", "道別用語"])
        self.assertEqual([item["jp"] for item in merged["patterns"]], ["円です", "また明日ね"])
        self.assertEqual(merged["patterns"][1]["situation"], "招呼用語")
        ruby = "".join(
            f"{segment['t']}({segment['r']})" if segment.get("r") else segment["t"]
            for segment in merged["patterns"][1]["segments"]
        )
        self.assertEqual(ruby, "また明日(あした)ね")
        self.assertEqual(merged["corrections"][0]["wrong"], "まだ明日ね")
        again = add_note.merge_notes(merged, second)
        self.assertEqual(len(again["patterns"]), 2)

    def test_asset_version_bumps_only_when_the_hash_changes(self) -> None:
        self.assertEqual(add_note.next_asset_version(4, "abc", "abc"), 4)
        self.assertEqual(add_note.next_asset_version(4, "abc", "def"), 5)
        html = '<link href="css/style.css?v=4">\n<script>\nvar current = "4";\n</script>\n'
        updated = add_note.apply_asset_version(html, "5")
        self.assertIn('href="css/style.css?v=5"', updated)
        self.assertIn('var current = "5"', updated)
        self.assertNotIn("v=4", updated)

    def test_note_without_grammar(self) -> None:
        text = Path(__file__).resolve().parents[1].joinpath("examples/2026-11-14.txt").read_text(encoding="utf-8")
        note = add_note.parse_note(text)
        self.assertEqual(note["grammar"], [])


if __name__ == "__main__":
    unittest.main()
