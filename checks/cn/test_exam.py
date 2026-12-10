"""神経内科学 1 章「神経学的診察と局在診断」の講義の主張の検算。"""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from localization_toy import rank  # noqa: E402


# ---------------- 1 項：神経学的診察 ----------------


def test_gcs_range_and_combinations():
    """GCS は E1〜4、V1〜5、M1〜6 の和で 3〜15 点。組み合わせは 4×5×6 = 120 通りだが合計は 13 通りしかない。合計 10 点になる組は 17 通り（E2V3M5 はその一つ）。"""
    combos = list(itertools.product(range(1, 5), range(1, 6), range(1, 7)))
    totals = [sum(c) for c in combos]
    assert len(combos) == 120 and (min(totals), max(totals)) == (3, 15)
    assert len(set(totals)) == 13
    assert totals.count(10) == 17 and 2 + 3 + 5 == 10


def post_prob(pre, lr):
    odds = pre / (1 - pre) * lr
    return odds / (1 + odds)


def test_likelihood_ratio_update():
    """感度 0.8、特異度 0.9 の所見：LR⁺ = 8、LR⁻ = 0.222。検査前確率 0.2 なら、陽性で 0.667、陰性で 0.053。検査前確率 0.02 なら陽性でも 0.140。"""
    sens, spec = 0.8, 0.9
    lrp, lrn = sens / (1 - spec), (1 - sens) / spec
    assert round(lrp, 6) == 8 and round(lrn, 3) == 0.222
    assert round(post_prob(0.2, lrp), 3) == 0.667
    assert round(post_prob(0.2, lrn), 3) == 0.053
    assert round(post_prob(0.02, lrp), 3) == 0.140


# ---------------- 2 項：局在診断 ----------------


def test_crossed_hemiplegia_brainstem():
    """左顔面麻痺＋右上下肢麻痺（交叉性片麻痺）を説明できるのは左橋底部だけ。"""
    assert rank({"左顔面麻痺", "右上肢麻痺", "右下肢麻痺"}) == ["左橋底部"]


def test_pure_motor_vs_cortex():
    """右の顔面・上肢・下肢の麻痺だけなら左内包後脚。右顔面・上肢の麻痺に失語が加われば左大脳皮質。"""
    assert rank({"右顔面麻痺", "右上肢麻痺", "右下肢麻痺"}) == ["左内包後脚"]
    assert rank({"右顔面麻痺", "右上肢麻痺", "失語"}) == ["左大脳皮質（外側）"]


def test_dissociated_sensory_loss():
    """右半身の温痛覚障害だけでは、左延髄外側と頸髄左半側の 2 か所が候補に残る。左顔面の温痛覚障害が加われば延髄に絞られる。"""
    assert rank({"右半身の温痛覚障害"}) == ["左延髄外側", "頸髄左半側"]
    assert rank({"右半身の温痛覚障害", "左顔面の温痛覚障害"}) == ["左延髄外側"]


def test_no_single_site():
    """右上肢麻痺と右母指球の筋力低下の両方を説明する単一の部位は模型にない（空のリスト）。"""
    assert rank({"右上肢麻痺", "右母指球の筋力低下"}) == []
