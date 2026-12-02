# -*- coding: utf-8 -*-
"""pron_guard 的回歸測試（不載模型、不用音檔）：
  ① 每條規則的正規式能編譯、有 src 與 char；
  ② apply_tts 預設不自動換字（只套用標了 "auto": true 的規則），所以下面這些跨詞的句子一律維持原樣；
  ③ 標了 "auto": true（布林）的規則，換字鍵要完整落在命中範圍裡才換；重疊的鍵取靠前較長的（用測試自己造的規則驗證，不改規則檔）。
改 pron_guard_rules.json 或 apply_tts 之後跑：python tools/pron_guard_selftest.py（回傳 0＝全過）"""
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("pron_guard", HERE / "pron_guard.py")
pg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pg)

# ② 這些句子裡都含有某條規則的換字鍵，但不是那個詞；預設不自動換字，必須原樣輸出
UNCHANGED = [
    "你先待在車上，請善待在這裡等候的人", "他負責接待在場來賓", "音量調到三", "我只吃了一碗飯",
    "獲得了冠軍，但我受不了", "把那卷畫和那卷宗拿來", "我來協調包車事宜", "延長安全期限", "把顧客運送到門口",
    "申請假日加班", "失落跑道上的球", "公正取消資格", "延長出發時間", "他背了個書包", "這一行人走了",
    "合作業務", "NVIDIA Isaac Sim", "他背書包去上學", "注重寫作", "沉重拍打", "MVP 球員", "他左傳球給隊友",
    "神秘魯莽的人", "先背書包", "靠著椅背書寫", "從馬背下來", "考試教材", "請教這一科", "每一行人", "描寫四行倉庫",
    "元首幀間位移", "制裁併購", "凹凸向外", "依傍晚清大臣", "答案依序是 A I", "揭穿幫派", "探秘魯班鎖",
    "不甘蔗價下跌", "神聖筊杯", "在唐朝聞道士誦經", "關門閂窗", "單槓桿身", "引用不著名作者", "開採購置的礦區",
    "那卷入弊案的人", "馬拉松柏林站", "周柏樹立榜樣", "周柏油畫展", "薪資優渥", "十一月那場",
    "靠著椅背誦讀", "椅背熟睡", "多一行人", "多了一行人", "標的幀間位移", "凹凸出現", "凹凸起伏", "探祕魯班鎖", "球往左傳",
]

# ③ 測試用的 auto 規則：命中範圍內換、同一句別處同樣的字不動、重疊的鍵取靠前較長的
AUTO_RULES = [
    {"match": "(?<![接善看期等對虧苛款優招])待在家", "char": "待", "tts": {"待在家": "呆在家"}, "auto": True, "src": "測試"},
    {"match": "門閂", "char": "閂", "tts": {"門閂": "門栓", "閂": "拴"}, "auto": True, "src": "測試"},
    {"match": "(先|要)背", "char": "背", "tts": {"背書": "備書", "先背": "先備"}, "auto": True, "src": "測試"},
    {"match": "字元", "char": "元", "tts": {"字元": "字圓"}, "auto": "true", "src": "測試：auto 不是布林 true 不套用"},
    {"match": "字串", "char": "串", "tts": {"字串": "字竄"}, "auto": 1, "src": "測試：auto 不是布林 true 不套用"},
]
AUTO_CASES = {
    "我要待在家，他去接待在家長會的人": "我要呆在家，他去接待在家長會的人",
    "關上門閂": "關上門栓",
    "沒有門的閂": "沒有門的閂",
    "先背書包": "先備書包",  # 鍵「背書」沒有完整落在命中範圍「先背」裡 → 不換；「先背」完整落在裡面 → 換
    "這是字串": "這是字串",
    "這是字元": "這是字元",
    "要背書包": "要背書包",  # 「背書」跟命中範圍「要背」只相交、沒有完整落在裡面 → 不換（退回相交判斷就會被換成「要備書包」）
}


def main():
    fails = []
    rules = json.loads((HERE / "pron_guard_rules.json").read_text(encoding="utf-8"))["rules"]
    for i, r in enumerate(rules):
        try:
            re.compile(r["match"])
        except re.error as e:
            fails.append(f"規則 {i} 正規式錯：{r['match']}（{e}）")
        for k in ("src", "char"):
            if not r.get(k):
                fails.append(f"規則 {i} 沒有 {k}：{r['match']}")
    autos = [r["match"] for r in rules if r.get("auto") is True]
    if autos:
        print("注意：規則檔有標 auto 的規則，下面 ② 的句子可能被換：", autos)
    for text in UNCHANGED:
        got = pg.apply_tts(text)
        if got != text:
            fails.append(f"② apply_tts「{text}」→「{got}」，應維持原樣")
    saved = pg.RULES
    try:
        pg.RULES = AUTO_RULES
        for text, want in AUTO_CASES.items():
            got = pg.apply_tts(text)
            if got != want:
                fails.append(f"③ apply_tts「{text}」→「{got}」，應為「{want}」")
    finally:
        pg.RULES = saved
    for f in fails:
        print("✗", f)
    print(f"{len(rules)} 條規則、{len(UNCHANGED)} 句不換字、{len(AUTO_CASES)} 句 auto 換字：" + ("全部通過" if not fails else f"{len(fails)} 項失敗"))
    return 1 if fails else 0


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    sys.exit(main())
