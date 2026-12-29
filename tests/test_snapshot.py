"""確認公開範圍仍是允許清單，而且工作流程沒有排程。"""

from __future__ import annotations

import json
from pathlib import Path

from sync.project import parse_billing_include, validate_public
from sync.sync_orders import load_buyer_aliases, load_offset_notes

ROOT = Path(__file__).resolve().parents[1]
NEW_GROUP = "01a1bb0ec8207669a9dcc46e4ed9fb32"
BANNED_KEYS = {
    "costRate",
    "profit",
    "totalCost",
    "feeCostTotal",
    "selfCost",
    "costShare",
    "members",
    "payouts",
    "payout",
    "role",
    "email",
    "token",
    "password",
    "bank",
    "card",
    "cardNumber",
    "credential",
    "accessToken",
}


def test_published_snapshot_matches_the_allowlist():
    public = json.loads((ROOT / "data" / "public.json").read_text(encoding="utf-8"))
    allow = json.loads((ROOT / "sync" / "allowlist.json").read_text(encoding="utf-8"))
    validate_public(public)
    published = {group["id"] for group in public["gbs"]}
    XIANYU_GROUP = "01a1d8a326e773d9be07c6063788e9dd"
    CHIBAOBAO_GROUP = "01a1fccfa14f7686bd3220d143d1d87d"
    SAKAMOTO_GROUP = "01a1fc9c2c6277909ddb902913e68fc5"
    QIANSHOU_GROUP = "01a20860e3aa7394aad9c2e3b92bb0b9"
    HEINEKORO4_GROUP = "01a208722e4170febc1a7c29f89b9f9b"
    BIBISAMA_GROUP = "01a2088d7816720ba3738e4d29c119a6"
    KABUKI_GROUP = "01a208b44d5c70ff86a74d739fb123c5"
    ONI_A_GROUP = "01a221ca646a765ba45e71aafee72aef"
    ONI_B_GROUP = "01a221ca997a705fa76d8435a01986c9"
    YUUTSU_GROUP = "01a222039ba5751ea17bbcd84ab94727"
    GUNUMI_GINTOKI_GROUP = "01a22231897876dea2c8d59f99555c09"
    GUNUMI_HIJIKATA_GROUP = "01a22231a91d77f28c9e1ea900f38cb9"
    COASTER_GROUP = "01a227ca4a4e710889ad640076581589"
    POTEPOTTE_GROUP = "01a22d2c4e997681acc9148a2a33715f"
    KOKUHAKU_GROUP = "01a2461487a977bebeb01c8febcc5763"
    SAKATA_PONI_GROUP = "01a25587593274e1a316dfcf9f2ecbca"
    KOKUHAKU_2_GROUP = "01a269581b7b71bea726a0fd7aa394ba"
    SAUVENIR_GROUP = "01a26e6a523b7659b0d062537b456363"
    XMAS_GROUP = "01a2700b2e5d7035850ae71489ee057f"
    MUSHI_GROUP = "01a26f80d0a2708ba6c02c429872c695"
    SUMIKA_GROUP = "01a28876cb56721ab85c90f21ecf144b"
    NEW_TODAY = {ONI_A_GROUP, ONI_B_GROUP, YUUTSU_GROUP, GUNUMI_GINTOKI_GROUP, GUNUMI_HIJIKATA_GROUP}
    allow_ids = set(allow["include"])
    assert published <= allow_ids
    assert NEW_GROUP in published
    assert XIANYU_GROUP in allow_ids
    assert CHIBAOBAO_GROUP in allow_ids
    assert SAKAMOTO_GROUP in allow_ids
    assert QIANSHOU_GROUP in allow_ids
    assert HEINEKORO4_GROUP in allow_ids
    assert BIBISAMA_GROUP in allow_ids
    assert KABUKI_GROUP in allow_ids
    assert NEW_TODAY <= allow_ids
    assert COASTER_GROUP in allow_ids
    assert POTEPOTTE_GROUP in allow_ids
    assert KOKUHAKU_GROUP in allow_ids
    assert SAKATA_PONI_GROUP in allow_ids
    assert KOKUHAKU_2_GROUP in allow_ids
    assert SAUVENIR_GROUP in allow_ids
    assert XMAS_GROUP in allow_ids
    assert MUSHI_GROUP in allow_ids
    assert SUMIKA_GROUP in allow_ids
    assert "01a289972a18757cab84854c8cfcce05" in allow_ids
    FIN_GROUP = "01a2bd60f1b377b7835726b57c647cbc"
    assert FIN_GROUP in allow_ids
    kusuri = {"01a2bd9705537494925701000f88667e": 1835, "01a2bd975e8c7208a162ebbf3f1b9b57": 2040}
    assert kusuri.keys() <= allow_ids
    hayaku = "01a2c0b1bd4573dab5e1f45550b69a9f"
    assert hayaku in allow_ids
    eupa = "01a2c0ce6475745a95f24415c3ba14cf"
    assert eupa in allow_ids
    mixed = "01a2c0ea0c697310b0145dad2a2f39b5"
    assert mixed in allow_ids
    taobao_gintama = "01a2c289831b771fa3239c6762581fcd"
    assert taobao_gintama in allow_ids
    assert len(allow_ids) == 169
    if taobao_gintama in published:
        group_t = next(g for g in public["gbs"] if g["id"] == taobao_gintama)
        assert group_t["cur"] == "CNY" and group_t["rate"] == 5.25
        orders_t = group_t["o"]
        assert len(orders_t) == 11
        assert sum(i[2] for o in orders_t for i in o["it"]) == 59
        assert sum(i[2] for o in orders_t if o["self"] for i in o["it"]) == 9
        assert len({i[0] for o in orders_t for i in o["it"]}) == 16
        assert sum(o["charge"] for o in orders_t) == 6501
    if mixed in published:
        orders = next(g["o"] for g in public["gbs"] if g["id"] == mixed)
        assert len(orders) == 11
        assert sum(i[2] for o in orders for i in o["it"]) == 12
        assert {o["b"] for o in orders if o["self"]} == {"阿蝶"}
        assert sum(o["charge"] for o in orders) == 2558
    if eupa in published:
        orders = next(g["o"] for g in public["gbs"] if g["id"] == eupa)
        assert len(orders) == 8
        assert {o["b"] for o in orders if o["self"]} == {"阿蝶"}
        assert all(o["charge"] == (0 if o["self"] else 245) for o in orders)
    if hayaku in published:
        orders = next(g["o"] for g in public["gbs"] if g["id"] == hayaku)
        assert len(orders) == 4
        assert {o["b"] for o in orders} == {"淑麗", "小雯", "阿魯", "草凡"}
        assert all(not o["self"] and o["charge"] == 311 for o in orders)
    for group in public["gbs"]:
        if group["id"] in kusuri:
            assert sum(item[2] for o in group["o"] for item in o["it"]) == 10
            assert sum(o["charge"] for o in group["o"]) == kusuri[group["id"]]
    if FIN_GROUP in published:
        fin = next(group for group in public["gbs"] if group["id"] == FIN_GROUP)
        assert fin["cur"] == "JPY" and fin["rate"] == 0.23
        assert len(fin["o"]) == 10
        assert {o["b"] for o in fin["o"] if o["self"]} == {"阿蝶"}
        assert all(o["charge"] == (0 if o["self"] else 342) for o in fin["o"])
    assert allow_ids - published <= {hayaku, eupa, mixed, taobao_gintama} | set(kusuri) | NEW_TODAY | {COASTER_GROUP, POTEPOTTE_GROUP, KOKUHAKU_GROUP, SAKATA_PONI_GROUP, KOKUHAKU_2_GROUP, SAUVENIR_GROUP, XMAS_GROUP, MUSHI_GROUP, SUMIKA_GROUP, FIN_GROUP}
    if XIANYU_GROUP in published:
        xianyu = next(item for item in public["gbs"] if item["id"] == XIANYU_GROUP)
        charges = {order["b"]: order["charge"] for order in xianyu["o"]}
        assert charges["Mita"] == 4231
        assert xianyu["st"] == "settled"
        assert xianyu["cur"] == "CNY"
        assert xianyu["img"]
    if CHIBAOBAO_GROUP in published:
        chibaobao = next(item for item in public["gbs"] if item["id"] == CHIBAOBAO_GROUP)
        charges = {order["b"]: order["charge"] for order in chibaobao["o"]}
        assert charges["Mita"] == 627
        assert chibaobao["st"] == "settled"
        assert chibaobao["cur"] == "CNY"
        self_orders = [order for order in chibaobao["o"] if order["b"] == "阿蝶"]
        assert len(self_orders) == 1 and self_orders[0]["self"]
        item_names = {item[0] for order in chibaobao["o"] for item in order["it"]}
        assert any("坂田银时" in name for name in item_names)
        assert any("土方十四郎" in name for name in item_names)
        assert {item[3] for order in chibaobao["o"] for item in order["it"]} == {"completed"}
    if SAKAMOTO_GROUP in published:
        sakamoto = next(item for item in public["gbs"] if item["id"] == SAKAMOTO_GROUP)
        charges = {order["b"]: order["charge"] for order in sakamoto["o"]}
        assert charges["苦骸"] == 50
        assert sakamoto["st"] == "settled"
        assert sakamoto["cur"] == "TWD"
        item_names = {item[0] for order in sakamoto["o"] for item in order["it"]}
        assert any("坂本辰馬" in name or "辰馬色紙" in name for name in item_names)
        assert {item[3] for order in sakamoto["o"] for item in order["it"]} == {"completed"}
    if QIANSHOU_GROUP in published:
        qianshou = next(item for item in public["gbs"] if item["id"] == QIANSHOU_GROUP)
        charges = {order["b"]: order["charge"] for order in qianshou["o"]}
        assert charges["白米"] == 144
        assert charges["Mita"] == 144
        assert qianshou["st"] == "arrived"
        assert qianshou["cur"] == "CNY"
        self_orders = [order for order in qianshou["o"] if order["b"] == "阿蝶"]
        assert len(self_orders) == 1 and self_orders[0]["self"]
        item_names = {item[0] for order in qianshou["o"] for item in order["it"]}
        assert any("坂田银时" in name for name in item_names)
        assert any("土方十四郎" in name for name in item_names)
        assert {item[3] for order in qianshou["o"] for item in order["it"]} == {"completed"}
    if HEINEKORO4_GROUP in published:
        heinekoro4 = next(item for item in public["gbs"] if item["id"] == HEINEKORO4_GROUP)
        charges = {order["b"]: order["charge"] for order in heinekoro4["o"]}
        assert charges == {
            "苦骸": 824,
            "いさぎ": 824,
            "優尼": 824,
            "拿鐵": 824,
            "鹹魚": 824,
            "淑麗": 824,
            "草凡": 824,
            "Mita": 824,
            "小雯": 824,
            "白米": 824,
        }
        assert heinekoro4["st"] == "closed"
        assert heinekoro4["cur"] == "JPY"
        assert heinekoro4["img"]
        assert all(not order["self"] for order in heinekoro4["o"])
        item_names = {item[0] for order in heinekoro4["o"] for item in order["it"]}
        assert item_names == {"ハイネコロク4 銀土再録集"}
        assert {item[3] for order in heinekoro4["o"] for item in order["it"]} == {"ordered"}
    if BIBISAMA_GROUP in published:
        bibisama = next(item for item in public["gbs"] if item["id"] == BIBISAMA_GROUP)
        charges = {order["b"]: order["charge"] for order in bibisama["o"]}
        assert charges == {
            "阿蝶": 0,
            "魚魚": 5449,
            "草凡": 1998,
            "星星": 1998,
            "Mita": 5449,
            "佐佐": 2724,
            "扣咩": 2724,
        }
        assert bibisama["st"] == "arrived"
        assert bibisama["cur"] == "TWD"
        assert bibisama["img"]
        adie = next(order for order in bibisama["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        assert all(order["self"] for order in bibisama["o"] if order["b"] == "阿蝶")
        assert all(not order["self"] for order in bibisama["o"] if order["b"] != "阿蝶")
        assert "星星" in charges and "Starry Sky" not in charges
        buyer_names = {buyer["n"] for buyer in public["buyers"]}
        assert "星星" in buyer_names
        item_names = {item[0] for order in bibisama["o"] for item in order["it"]}
        assert "真選組外套（Bomber Jacket / Black / M-L）" in item_names
        assert "萬事屋外套（Bomber Jacket / White / M-L）" in item_names
        assert "定春毛衣（Sadaharu Sweater / M-L）" in item_names
        assert "雪中萬事屋毛衣（Yorozuya Snow Day Sweater / XS-S）" in item_names
        assert {item[3] for order in bibisama["o"] if not order["self"] for item in order["it"]} == {"completed", "packing"}
        assert {item[3] for order in bibisama["o"] if order["self"] for item in order["it"]} == {"completed"}
        assert all(item[5] for order in bibisama["o"] for item in order["it"])
    if KABUKI_GROUP in published:
        kabuki = next(item for item in public["gbs"] if item["id"] == KABUKI_GROUP)
        charges = {order["b"]: order["charge"] for order in kabuki["o"]}
        assert charges == {
            "白米": 416,
            "Mita": 416,
            "淑麗": 556,
            "阿辰": 416,
            "Kris": 416,
            "阿魯": 606,
            "小雯": 416,
            "草凡": 606,
            "茫狗": 416,
            "阿蝶": 0,
        }
        assert kabuki["st"] == "closed"
        assert kabuki["cur"] == "CNY"
        assert kabuki["img"]
        adie = next(order for order in kabuki["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        assert all(not order["self"] for order in kabuki["o"] if order["b"] != "阿蝶")
        item_names = {item[0] for order in kabuki["o"] for item in order["it"]}
        assert "本子（预售送亚克力+贴纸）" in item_names
        assert "明信片套组" in item_names
        assert "票根套组" in item_names
        assert {item[3] for order in kabuki["o"] for item in order["it"]} == {"ordered"}
        assert all(item[5] for order in kabuki["o"] for item in order["it"])

    if COASTER_GROUP in published:
        coaster = next(item for item in public["gbs"] if item["id"] == COASTER_GROUP)
        charges = {order["b"]: order["charge"] for order in coaster["o"]}
        assert charges == {"白米": 143}
        assert coaster["st"] == "closed"
        assert coaster["cur"] == "CNY"
        assert coaster["img"]
        assert all(not order["self"] for order in coaster["o"])
        item_names = {item[0] for order in coaster["o"] for item in order["it"]}
        assert item_names == {"银魂丸井快闪片面花柄和装亚克力杯垫"}
        assert {item[3] for order in coaster["o"] for item in order["it"]} == {"shipped"}
        assert all(item[5] for order in coaster["o"] for item in order["it"])

    if POTEPOTTE_GROUP in published:
        potepotte = next(item for item in public["gbs"] if item["id"] == POTEPOTTE_GROUP)
        charges = {order["b"]: order["charge"] for order in potepotte["o"]}
        assert charges == {"白米": 719}
        assert potepotte["st"] == "arrived"
        assert potepotte["cur"] == "CNY"
        assert potepotte["img"]
        assert all(not order["self"] for order in potepotte["o"])
        item_names = {item[0] for order in potepotte["o"] for item in order["it"]}
        assert item_names == {"【包邮出】土方隐藏款-万代potepotte银魂坐姿二弹手办"}
        assert {item[3] for order in potepotte["o"] for item in order["it"]} == {"completed"}
        assert all(item[5] for order in potepotte["o"] for item in order["it"])

    if KOKUHAKU_GROUP in published:
        kokuhaku = next(item for item in public["gbs"] if item["id"] == KOKUHAKU_GROUP)
        charges = {order["b"]: order["charge"] for order in kokuhaku["o"]}
        assert charges == {
            "小雯": 342,
            "Mita": 342,
            "佐佐": 342,
            "草凡": 342,
            "Kris": 342,
            "阿魯": 342,
            "鹹魚": 342,
            "皮卡": 342,
            "阿蝶": 0,
        }
        assert kokuhaku["st"] == "closed"
        assert kokuhaku["cur"] == "JPY"
        assert kokuhaku["img"]
        adie = next(order for order in kokuhaku["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        assert all(not order["self"] for order in kokuhaku["o"] if order["b"] != "阿蝶")
        item_names = {item[0] for order in kokuhaku["o"] for item in order["it"]}
        assert item_names == {"告白"}
        assert {item[3] for order in kokuhaku["o"] for item in order["it"]} == {"ordered"}
        assert all(item[5] for order in kokuhaku["o"] for item in order["it"])

    if SAKATA_PONI_GROUP in published:
        sakata = next(item for item in public["gbs"] if item["id"] == SAKATA_PONI_GROUP)
        charges = {order["b"]: order["charge"] for order in sakata["o"]}
        assert charges == {
            "鹹魚": 342,
            "拿鐵": 342,
            "優尼": 342,
            "Mita": 342,
            "草凡": 342,
            "Kris": 342,
            "阿魯": 342,
            "扣咩": 342,
            "苦骸": 342,
            "阿蝶": 0,
        }
        assert sakata["st"] == "closed"
        assert sakata["cur"] == "JPY"
        assert sakata["img"]
        adie = next(order for order in sakata["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        assert all(not order["self"] for order in sakata["o"] if order["b"] != "阿蝶")
        item_names = {item[0] for order in sakata["o"] for item in order["it"]}
        assert item_names == {"坂田副長と隊士ポニ方くん"}
        assert {item[3] for order in sakata["o"] for item in order["it"]} == {"ordered"}
        assert all(item[5] for order in sakata["o"] for item in order["it"])

    if KOKUHAKU_2_GROUP in published:
        kokuhaku2 = next(item for item in public["gbs"] if item["id"] == KOKUHAKU_2_GROUP)
        charges = {order["b"]: order["charge"] for order in kokuhaku2["o"]}
        assert charges == {"金玉": 485, "苦骸": 485, "窗窗": 485, "淑麗": 485}
        assert kokuhaku2["st"] == "closed"
        assert kokuhaku2["cur"] == "JPY"
        assert kokuhaku2["img"]
        assert all(not order["self"] for order in kokuhaku2["o"])
        item_names = {item[0] for order in kokuhaku2["o"] for item in order["it"]}
        assert item_names == {"告白"}
        assert all(item[5] for order in kokuhaku2["o"] for item in order["it"])

    if SAUVENIR_GROUP in published:
        sauv = next(item for item in public["gbs"] if item["id"] == SAUVENIR_GROUP)
        charges = {order["b"]: order["charge"] for order in sauv["o"]}
        assert charges == {"阿蝶": 0, "小芳": 1679, "佐佐": 1679, "1c": 1679, "茫狗": 1679}
        assert sauv["st"] == "arrived"
        assert sauv["cur"] == "JPY"
        assert sauv["img"]
        adie = next(order for order in sauv["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        item_names = {item[0] for order in sauv["o"] for item in order["it"]}
        assert item_names == {"銀魂水風呂Tシャツ（FREE）"}
        assert all(item[5] for order in sauv["o"] for item in order["it"])

    if XMAS_GROUP in published:
        xmas = next(item for item in public["gbs"] if item["id"] == XMAS_GROUP)
        charges = {order["b"]: order["charge"] for order in xmas["o"]}
        assert charges == {"阿蝶": 0, "阿魯": 131, "草凡": 131, "小雯": 131}
        assert xmas["st"] == "closed"
        assert xmas["cur"] == "JPY"
        assert xmas["img"]
        adie = next(order for order in xmas["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        item_names = {item[0] for order in xmas["o"] for item in order["it"]}
        assert item_names == {"ぎんひじくりすます!【特典付】"}
        assert all(item[5] for order in xmas["o"] for item in order["it"])

    if MUSHI_GROUP in published:
        mushi = next(item for item in public["gbs"] if item["id"] == MUSHI_GROUP)
        charges = {order["b"]: order["charge"] for order in mushi["o"]}
        assert charges == {"尼吉": 1463, "白米": 1463}
        assert mushi["st"] == "closed"
        assert mushi["cur"] == "JPY"
        assert mushi["img"]
        assert all(not order["self"] for order in mushi["o"])
        item_names = {item[0] for order in mushi["o"] for item in order["it"]}
        assert item_names == {"銀魂蒸し風呂Tシャツ（FREE）"}
        assert all(item[5] for order in mushi["o"] for item in order["it"])

    if SUMIKA_GROUP in published:
        sumika = next(item for item in public["gbs"] if item["id"] == SUMIKA_GROUP)
        charges = {order["b"]: order["charge"] for order in sumika["o"]}
        assert charges == {
            "阿蝶": 0, "Kris": 723, "阿辰": 723, "阿魯": 723, "Mita": 723,
            "草凡": 723, "白米": 723, "小雯": 723, "淑麗": 723, "窗窗": 723,
        }
        assert sumika["st"] == "closed"
        assert sumika["cur"] == "JPY"
        assert sumika["img"]
        adie = next(order for order in sumika["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        item_names = {item[0] for order in sumika["o"] for item in order["it"]}
        assert item_names == {"住処再録集"}
        assert all(item[5] for order in sumika["o"] for item in order["it"])

    if ONI_A_GROUP in published:
        oni_a = next(item for item in public["gbs"] if item["id"] == ONI_A_GROUP)
        charges = {order["b"]: order["charge"] for order in oni_a["o"]}
        assert charges == {
            "扣咩": 327, "小艾": 327, "佐佐": 327, "Mita": 327, "阿辰": 327,
            "拿鐵": 327, "優尼": 327, "阿魯": 327, "皮卡": 327, "阿蝶": 0,
        }
        assert oni_a["st"] == "closed"
        assert oni_a["cur"] == "JPY"
        assert oni_a["img"]
        adie = next(order for order in oni_a["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        assert all(not order["self"] for order in oni_a["o"] if order["b"] != "阿蝶")
        item_names = {item[0] for order in oni_a["o"] for item in order["it"]}
        assert item_names == {"鬼と怪物"}
        assert {item[3] for order in oni_a["o"] for item in order["it"]} == {"ordered"}
        assert all(item[5] for order in oni_a["o"] for item in order["it"])
        buyer_names = {buyer["n"] for buyer in public["buyers"]}
        assert "小艾" in buyer_names
    if ONI_B_GROUP in published:
        oni_b = next(item for item in public["gbs"] if item["id"] == ONI_B_GROUP)
        charges = {order["b"]: order["charge"] for order in oni_b["o"]}
        assert charges == {"草凡": 342, "苦骸": 342, "小雯": 342, "淑麗": 342, "魚魚": 342, "皮卡": 342}
        assert oni_b["st"] == "closed"
        assert oni_b["cur"] == "JPY"
        assert oni_b["img"]
        assert all(not order["self"] for order in oni_b["o"])
        item_names = {item[0] for order in oni_b["o"] for item in order["it"]}
        assert item_names == {"鬼と怪物"}
        assert {item[3] for order in oni_b["o"] for item in order["it"]} == {"ordered"}
        assert all(item[5] for order in oni_b["o"] for item in order["it"])
    if YUUTSU_GROUP in published:
        yuutsu = next(item for item in public["gbs"] if item["id"] == YUUTSU_GROUP)
        charges = {order["b"]: order["charge"] for order in yuutsu["o"]}
        assert charges == {
            "阿魯": 299, "Mita": 299, "草凡": 299, "優尼": 299, "拿鐵": 299, "小雯": 299, "阿蝶": 0,
        }
        assert yuutsu["st"] == "closed"
        assert yuutsu["cur"] == "JPY"
        assert yuutsu["img"]
        adie = next(order for order in yuutsu["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        assert all(not order["self"] for order in yuutsu["o"] if order["b"] != "阿蝶")
        item_names = {item[0] for order in yuutsu["o"] for item in order["it"]}
        assert item_names == {"その男、嫉妬につき", "Ginhiji Daily Life"}
        assert {item[3] for order in yuutsu["o"] for item in order["it"]} == {"ordered"}
        assert all(item[5] for order in yuutsu["o"] for item in order["it"])
    if GUNUMI_GINTOKI_GROUP in published:
        gintoki = next(item for item in public["gbs"] if item["id"] == GUNUMI_GINTOKI_GROUP)
        charges = {order["b"]: order["charge"] for order in gintoki["o"]}
        assert charges == {"阿蝶": 0, "Mita": 326, "白米": 326}
        assert gintoki["st"] == "closed"
        assert gintoki["cur"] == "CNY"
        assert gintoki["img"]
        adie = next(order for order in gintoki["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        assert all(not order["self"] for order in gintoki["o"] if order["b"] != "阿蝶")
        item_names = {item[0] for order in gintoki["o"] for item in order["it"]}
        assert "坂田银时" in "".join(item_names)
        assert {item[3] for order in gintoki["o"] for item in order["it"]} == {"ordered"}
        assert all(item[5] for order in gintoki["o"] for item in order["it"])
    if GUNUMI_HIJIKATA_GROUP in published:
        hijikata = next(item for item in public["gbs"] if item["id"] == GUNUMI_HIJIKATA_GROUP)
        charges = {order["b"]: order["charge"] for order in hijikata["o"]}
        assert charges == {"阿蝶": 0, "Mita": 325, "白米": 325}
        assert hijikata["st"] == "closed"
        assert hijikata["cur"] == "CNY"
        assert hijikata["img"]
        adie = next(order for order in hijikata["o"] if order["b"] == "阿蝶")
        assert adie["self"]
        assert all(not order["self"] for order in hijikata["o"] if order["b"] != "阿蝶")
        item_names = {item[0] for order in hijikata["o"] for item in order["it"]}
        assert "土方十四郎" in "".join(item_names)
        assert {item[3] for order in hijikata["o"] for item in order["it"]} == {"ordered"}
        assert all(item[5] for order in hijikata["o"] for item in order["it"])
    group = next(item for item in public["gbs"] if item["id"] == NEW_GROUP)
    charges = {order["b"]: order["charge"] for order in group["o"]}
    assert charges["草凡"] == 800
    assert charges["阿魯"] == 724
    assert group["st"] == "settled"
    assert {item[3] for order in group["o"] if order["b"] == "草凡" for item in order["it"]} == {"completed"}
    assert {item[3] for order in group["o"] if order["b"] == "阿魯" for item in order["it"]} == {"completed"}
    assert _banned_keys(public) == set()
    billing = json.loads((ROOT / "sync" / "billing_groups.json").read_text(encoding="utf-8"))
    billing_entries = parse_billing_include(billing["include"], allow_empty=False)
    billing_ids = [entry.id for entry in billing_entries]
    assert set(billing_ids) <= published
    assert NEW_GROUP in billing_ids
    midmonth_new = {
        "01a16733b03f700cadb0575d237a769b",
        "01a1673685a1748ebe08e6bbf02e1d20",
        "01a16734ac29764782c8c69f787a81ba",
        "01a16730adc8740dbdcecef6ae235252",
        "01a1672dad44761fb391eaa9391a7133",
        "01a18dfa52ec755986c1288c186ffa1a",
        "01a18de2d4fa769b97e0f7d41af981f6",
        "01a18de926a7768e900728ca44d94dfe",
        "01a18de31411704a8c2d57c775259d25",
        "01a18dcea34674aaab10cf97ed02d0c7",
        "01a18dca8773752e9c19422538f6ce3b",
        "01a1490a7e2c77ad907968ff6b9ae48e",
        "01a1929127a9765eb9545075ef43f685",
        "01a18dc5cb7a7308b34d3502a739d56c",
        "01a18dd93cdf77ff993b5df3a31fc73b",
        "01a18dd9876870089aec61448f41cbd4",
        "01a192a6aa71722ebd08bc94aee52cc1",
        "01a19620b67e762db931c3995c045968",
        NEW_GROUP,
        XIANYU_GROUP,
    }
    assert midmonth_new <= set(billing_ids)
    banpresto = next(entry for entry in billing_entries if entry.id == "01a19329f6517208831dbe5a9077520e")
    assert banpresto.buyers == ("Kris", "Mita")
    assert sum(1 for entry in billing_entries if entry.buyers is not None) == 1
    start = json.loads((ROOT / "sync" / "billing_month_start.json").read_text(encoding="utf-8"))
    start_entries = parse_billing_include(start["include"], allow_empty=True)
    start_ids = [entry.id for entry in start_entries]
    assert start["empty"] == "月初暫無款項請款"
    assert start_ids == [BIBISAMA_GROUP]
    end = json.loads((ROOT / "sync" / "billing_month_end.json").read_text(encoding="utf-8"))
    end_entries = parse_billing_include(end["include"], allow_empty=False)
    end_ids = [entry.id for entry in end_entries]
    assert end["empty"] == "月底暫無款項請款"
    assert end_ids == [
        "01a16ed8cba1708aa66f2506ad1c8ca2",
        "01a192e2ba2973d3a2169e49b1f7b5a6",
        "01a193196d5b752d87a6d8ba3e6d874b",
        "01a192996ec77608a91262c8086a0eef",
        "01a1fc9c2c6277909ddb902913e68fc5",
        KABUKI_GROUP,
    ]
    assert set(end_ids) <= published
    assert CHIBAOBAO_GROUP not in billing_ids
    assert CHIBAOBAO_GROUP not in start_ids
    assert CHIBAOBAO_GROUP not in end_ids
    assert SAKAMOTO_GROUP not in billing_ids
    assert SAKAMOTO_GROUP not in start_ids
    assert SAKAMOTO_GROUP in end_ids
    assert QIANSHOU_GROUP not in billing_ids
    assert QIANSHOU_GROUP not in start_ids
    assert QIANSHOU_GROUP not in end_ids
    assert HEINEKORO4_GROUP not in billing_ids
    assert HEINEKORO4_GROUP not in start_ids
    assert HEINEKORO4_GROUP not in end_ids
    assert BIBISAMA_GROUP not in billing_ids
    assert BIBISAMA_GROUP not in end_ids
    assert KABUKI_GROUP not in billing_ids
    assert KABUKI_GROUP not in start_ids
    assert KABUKI_GROUP in end_ids
    for group_id in NEW_TODAY | {COASTER_GROUP, POTEPOTTE_GROUP, KOKUHAKU_GROUP, SAKATA_PONI_GROUP, KOKUHAKU_2_GROUP, SAUVENIR_GROUP, XMAS_GROUP, MUSHI_GROUP, SUMIKA_GROUP, FIN_GROUP}:
        assert group_id not in billing_ids
        assert group_id not in start_ids
        assert group_id not in end_ids
    assert all(entry.buyers is None for entry in start_entries)
    assert all(entry.buyers is None for entry in end_entries)
    assert set(billing_ids).isdisjoint(end_ids)
    assert set(billing_ids).isdisjoint(start_ids)
    assert set(start_ids).isdisjoint(end_ids)
    assert "billingStart" in public
    assert set(public["billingStart"]) == {"items", "empty", "buyers"}
    assert public["billingStart"]["empty"] == "月初暫無款項請款"
    expected = {o["b"]: o["rem"] for o in bibisama["o"] if not o["self"] and o["rem"] > 0}
    forecast = public["billingStart"]
    assert {b["name"]: b["total"] for b in forecast["buyers"]} == expected
    assert len(forecast["buyers"]) == len(expected)
    assert [(row["name"], row["amount"]) for row in forecast["items"]] == (
        [(bibisama["n"], sum(expected.values()))] if expected else []
    )
    assert bool(public["billingStart"]["items"]) == bool(public["billingStart"]["buyers"])
    assert "billingEnd" in public
    assert set(public["billingEnd"]) == {"items", "empty", "buyers"}
    aliases = load_buyer_aliases(ROOT / "sync" / "buyer_aliases.json")
    assert aliases.get("苒") == "苒苒"
    notes = load_offset_notes(ROOT / "sync" / "offset_notes.json")
    assert "銀土T、銀土立牌" in notes
    assert "銀土隊服" in notes
    assert {"薩利亞晚餐錢", "抵扣婚禮紅包錢"} <= notes
    assert "壓克力展示箱" in notes
    assert "銀時辰馬歪頭$500 女裝Q立$230*4=920 土方緋Q立牌$290" in notes
    assert "全家同人、官方相卡＆韓國全家相卡＆UMA新刊場販＆1/30同樂會報名費" in notes
    names = {buyer["n"] for buyer in public["buyers"]}
    if "苒" in names and "苒苒" in names:
        pass
    else:
        assert "苒苒" in names and "苒" not in names
        merged = next(buyer for buyer in public["buyers"] if buyer["n"] == "苒苒")
        assert merged["charge"] == 1870
        assert merged["paid"] == 1870
        assert merged["rem"] == 0
        assert merged["gc"] == 2
        assert merged["q"] == 7
    caofan = next(buyer for buyer in public["buyers"] if buyer["n"] == "草凡")
    caofan_offs = [
        payment
        for group in public["gbs"]
        for order in group["o"]
        if order["b"] == "草凡"
        for payment in order["pay"]
        if payment[2] == "銀土T、銀土立牌"
    ]
    if caofan_offs and all(payment[3] for payment in caofan_offs):
        assert caofan["off"] == 2827
        assert len(caofan["offs"]) == 11
        old_offs = [row for row in caofan["offs"] if row[3] == "銀土T、銀土立牌"]
        assert [row[1] for row in old_offs] == ["2026-11-08"] * 4
        assert [row[0] for row in old_offs] == [
            "据え膳食わぬは【特典付】（123223416）",
            "《G·1010》银土合志",
            "ロマンチックドリーム、土方総受けアンソロジー 副長争奪戦",
            "銀土と犬イラストブック",
        ]
        uniform_offs = [row for row in caofan["offs"] if row[3] == "銀土隊服"]
        assert len(uniform_offs) == 7
        assert sum(row[2] for row in uniform_offs) == 1462


def test_page_loads_the_projection_instead_of_embedding_it():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    assert "data/public.json" in html
    assert "const DATA = {" not in html
    assert "含抵扣" in html
    assert "o.pay.filter(p=>p[3])" in html
    assert "function sortOffs(" in html
    assert "sortOffs(b.offs)" in html
    notice = (
        "付款注意事項：",
        "月初請款請於每月4日前付款。",
        "月中請款請於每月17日前付款。",
        "月底請款請於每月25日前付款。",
    )
    for line in notice:
        assert line in html
    static = html.split('<div id="billing"></div>', 1)[1].split("</section>", 1)[0]
    for line in notice:
        assert line in static
    assert "bl-note" in static
    assert html.count('class="panel billing"') == 1
    section = html.split('<section class="panel billing">', 1)[1].split("</section>", 1)[0]
    assert "近期請款預告" in section
    assert "<h3>月初請款</h3>" in section
    assert "<h3>月中請款</h3>" in section
    assert "<h3>月底請款</h3>" in section
    assert 'id="billingStart"' in section
    assert 'id="billing"' in section
    assert 'id="billingEnd"' in section
    assert "bl-note" in section
    assert section.index("<h3>月初請款</h3>") < section.index('id="billingStart"')
    assert section.index('id="billingStart"') < section.index("<h3>月中請款</h3>")
    assert section.index("<h3>月中請款</h3>") < section.index('id="billing"')
    assert section.index('id="billing"') < section.index("<h3>月底請款</h3>")
    assert section.index('id="billingEnd"') < section.index("付款注意事項：")
    assert "月底請款預告" not in html
    assert "月初請款預告" not in html
    assert html.count("付款注意事項：") == 1
    assert 'renderBilling("billingStart", DATA.billingStart, "月初暫無款項請款")' in html
    assert 'renderBilling("billingEnd", DATA.billingEnd, "月底暫無款項請款")' in html
    assert 'renderBilling("billing", DATA.billing, "月中暫無款項請款")' in html
    public = json.loads((ROOT / "data" / "public.json").read_text(encoding="utf-8"))
    assert "付款注意事項" not in json.dumps(public, ensure_ascii=False)
    assert "costRate" not in html
    assert "ORDERS_API_TOKEN" not in html
    assert "每天" not in html
    assert "每日" not in html
    workflow = (ROOT / ".github" / "workflows" / "sync-orders.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch" in workflow
    assert "schedule" not in workflow
    assert "cron" not in workflow


def _banned_keys(value, found=None):
    found = found if found is not None else set()
    if isinstance(value, dict):
        found.update(BANNED_KEYS.intersection(value))
        for child in value.values():
            _banned_keys(child, found)
    elif isinstance(value, list):
        for child in value:
            _banned_keys(child, found)
    return found
