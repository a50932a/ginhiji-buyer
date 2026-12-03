"""請款預告支援限定買家，純 id 條目維持原本行為。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sync.errors import SchemaError
from sync.project import parse_billing_include, project_publication
from sync.sync_orders import load_billing_file, run_sync
from tests.test_project import base_group, flat, item
from tests.test_sync_run import FakeSource, site_root


GROUP_FILTER = "1" * 32
GROUP_PLAIN = "2" * 32


def test_parse_billing_include_keeps_plain_ids_and_reads_buyer_lists():
    plain = "a" * 32
    filtered = "b" * 32
    entries = parse_billing_include(
        [plain, {"id": filtered, "buyers": ["Kris", "Mita"]}],
        allow_empty=False,
    )
    assert [(entry.id, entry.buyers) for entry in entries] == [
        (plain, None),
        (filtered, ("Kris", "Mita")),
    ]


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        ({"id": "c" * 32, "buyers": []}, "買家清單不正確"),
        ({"id": "c" * 32, "buyers": ["Kris", "Kris"]}, "重複的買家"),
        ({"id": "c" * 32, "buyers": [" Kris"]}, "買家名稱不正確"),
        ({"id": "c" * 32, "exclude": ["小芳"]}, "不支援的欄位"),
        ({"id": "not-an-id", "buyers": ["Kris"]}, "不正確的 id"),
        (["a" * 32, "a" * 32], "重複 id"),
        (123, "格式不正確"),
    ],
)
def test_parse_billing_include_rejects_invalid_entries(raw, message):
    payload = raw if isinstance(raw, list) else [raw]
    with pytest.raises(SchemaError, match=message):
        parse_billing_include(payload, allow_empty=False)


def test_load_billing_file_rejects_empty_include(tmp_path: Path):
    path = tmp_path / "billing_groups.json"
    path.write_text(json.dumps({"include": [], "empty": "沒有"}), encoding="utf-8")
    with pytest.raises(SchemaError, match="沒有 id"):
        load_billing_file(path)


def test_billing_buyer_list_includes_only_named_unpaid_buyers():
    details, items, summary = _gin_group_bundle()
    public, _images = project_publication(
        details,
        items,
        summary,
        previous=None,
        billing_ids=[
            {"id": GROUP_FILTER, "buyers": ["Kris", "Mita"]},
            GROUP_PLAIN,
        ],
        fetched_at="2026-11-14 14:00",
        empty_text="月中暫無款項請款",
    )
    filtered_name = details[0]["groupBuy"]["name"]
    plain_name = details[1]["groupBuy"]["name"]
    by_group = {row["name"]: row for row in public["billing"]["items"]}
    assert by_group[filtered_name]["amount"] == 1208
    assert by_group[filtered_name]["note"] == "人民幣 ¥276"
    assert by_group[plain_name]["amount"] == 100
    buyers = {row["name"]: row for row in public["billing"]["buyers"]}
    assert buyers["Kris"]["total"] == 704
    assert buyers["Kris"]["items"] == [
        {"name": "銀时、土方", "amount": 604, "note": ""},
        {"name": "對照品", "amount": 100, "note": ""},
    ]
    assert buyers["Mita"]["total"] == 604
    assert buyers["Mita"]["items"] == [{"name": "銀时、土方", "amount": 604, "note": ""}]
    assert "小芳" not in buyers
    assert "小衛" not in buyers
    assert "白米" not in buyers
    assert "阿蝶" not in buyers
    encoded = json.dumps(public, ensure_ascii=False)
    for secret in ("costRate", "profit", "payouts", "email"):
        assert secret not in encoded


def test_billing_plain_id_still_includes_every_unpaid_non_self_buyer():
    details, items, summary = _gin_group_bundle()
    public, _images = project_publication(
        details,
        items,
        summary,
        previous=None,
        billing_ids=[GROUP_FILTER],
        fetched_at="2026-11-14 14:00",
        empty_text="月中暫無款項請款",
    )
    assert public["billing"]["items"][0]["name"] == details[0]["groupBuy"]["name"]
    assert public["billing"]["items"][0]["amount"] == 1208 + 306 + 604
    buyers = {row["name"]: row for row in public["billing"]["buyers"]}
    assert set(buyers) == {"Kris", "Mita", "小芳", "小衛"}
    assert buyers["Kris"]["items"] == [{"name": "銀时、土方", "amount": 604, "note": ""}]
    assert buyers["Mita"]["items"] == [{"name": "銀时、土方", "amount": 604, "note": ""}]
    assert buyers["小芳"]["items"] == [{"name": "土方", "amount": 306, "note": ""}]
    assert buyers["小衛"]["items"] == [{"name": "銀时、冲田", "amount": 604, "note": ""}]
    assert {row["name"]: row["total"] for row in public["billing"]["buyers"]} == {
        "Kris": 604,
        "Mita": 604,
        "小芳": 306,
        "小衛": 604,
    }


def test_billing_buyer_lines_list_only_purchased_items():
    group_id = "c" * 32
    details = [
        {
            "groupBuy": {
                **base_group(group_id),
                "name": "ロマンチックドリーム、土方総受けアンソロジー 副長争奪戦",
                "currency": "JPY",
                "chargeRate": "0.23",
            },
            "orders": [
                _order("kris", "Kris", [_item("k1", "ロマンチックドリーム", "550")], False),
                _order(
                    "mita",
                    "Mita",
                    [
                        _item("m1", "土方総受けアンソロジー 副長争奪戦【特典付】", "2420"),
                        _item("m2", "ロマンチックドリーム", "550"),
                    ],
                    False,
                ),
                _order(
                    "sasa",
                    "佐佐",
                    [_item("s1", "土方総受けアンソロジー 副長争奪戦【特典付】", "2420")],
                    False,
                ),
                _order(
                    "self",
                    "阿蝶",
                    [
                        _item("h1", "ロマンチックドリーム", "550"),
                        _item("h2", "土方総受けアンソロジー 副長争奪戦【特典付】", "2420"),
                    ],
                    True,
                ),
            ],
            "fees": [],
            "settlement": {
                "orders": [
                    _settle("kris", "127", "0", "127"),
                    _settle("mita", "683", "0", "683"),
                    _settle("sasa", "557", "0", "557"),
                    _settle("self", "0", "0", "0"),
                ]
            },
        }
    ]
    items = {
        group_id: [
            flat(row["id"], group_id, row["name"], row["unitPrice"], "") | {"status": row["status"]}
            for order in details[0]["orders"]
            for row in order["items"]
        ]
    }
    summary = [
        {"name": "Kris", "charge": "127", "paidSum": "0", "remaining": "127"},
        {"name": "Mita", "charge": "683", "paidSum": "0", "remaining": "683"},
        {"name": "佐佐", "charge": "557", "paidSum": "0", "remaining": "557"},
        {"name": "阿蝶", "charge": "0", "paidSum": "0", "remaining": "0", "isSelfOnly": True},
    ]
    public, _images = project_publication(
        details,
        items,
        summary,
        previous=None,
        billing_ids=[group_id],
        fetched_at="2026-12-04 07:01",
        empty_text="月中暫無款項請款",
        billing_start_ids=[group_id],
        empty_start_text="月初暫無款項請款",
        billing_end_ids=[group_id],
        empty_end_text="月底暫無款項請款",
    )
    group_name = details[0]["groupBuy"]["name"]
    expected_buyers = {
        "Mita": {
            "name": "Mita",
            "total": 683,
            "items": [
                {
                    "name": "土方総受けアンソロジー 副長争奪戦【特典付】、ロマンチックドリーム",
                    "amount": 683,
                    "note": "",
                }
            ],
        },
        "佐佐": {
            "name": "佐佐",
            "total": 557,
            "items": [
                {"name": "土方総受けアンソロジー 副長争奪戦【特典付】", "amount": 557, "note": ""}
            ],
        },
        "Kris": {
            "name": "Kris",
            "total": 127,
            "items": [{"name": "ロマンチックドリーム", "amount": 127, "note": ""}],
        },
    }
    for section in ("billingStart", "billing", "billingEnd"):
        payload = public[section]
        assert payload["items"] == [
            {"name": group_name, "amount": 1367, "note": "日幣 ¥5,940"}
        ]
        buyers = {row["name"]: row for row in payload["buyers"]}
        assert buyers == expected_buyers
        assert "阿蝶" not in buyers
        assert sum(row["total"] for row in payload["buyers"]) == 1367


def test_billing_missing_named_buyer_aborts():
    details, items, summary = _gin_group_bundle()
    with pytest.raises(SchemaError, match="指定的買家不在團內"):
        project_publication(
            details,
            items,
            summary,
            previous=None,
            billing_ids=[{"id": GROUP_FILTER, "buyers": ["Kris", "不存在的人"]}],
            fetched_at="2026-11-14 14:00",
            empty_text="月中暫無款項請款",
        )


def test_sync_accepts_buyer_list_entries(tmp_path: Path):
    from tests.test_sync_run import GROUP_A, GROUP_B, bundle, detail_for

    groups, items, buyers = bundle()
    groups[GROUP_A] = detail_for(GROUP_A, "Kris", "11")
    groups[GROUP_A]["orders"].append(
        {
            "id": f"{GROUP_A[:8]}-other",
            "buyerName": "小芳",
            "isSelf": False,
            "items": [item(f"{GROUP_A[:8]}-other", "測試品", "100", "")],
            "payments": [],
        }
    )
    groups[GROUP_A]["settlement"]["orders"].append(
        {
            "orderId": f"{GROUP_A[:8]}-other",
            "goodsCharge": "22",
            "feeCharge": "0",
            "charge": "22",
            "paidSum": "0",
            "remaining": "22",
        }
    )
    items[GROUP_A].append(flat(f"{GROUP_A[:8]}-other", GROUP_A, "測試品", "100", ""))
    buyers = [
        {"name": "Kris", "charge": "11", "paidSum": "0", "remaining": "11"},
        {"name": "小芳", "charge": "22", "paidSum": "0", "remaining": "22"},
        {"name": "買家乙", "charge": "22", "paidSum": "0", "remaining": "22"},
    ]
    source = FakeSource(groups, items, buyers)
    root = site_root(tmp_path, [GROUP_A, GROUP_B])
    (root / "sync" / "billing_groups.json").write_text(
        json.dumps(
            {
                "include": [
                    {"id": GROUP_A, "buyers": ["Kris"]},
                    GROUP_B,
                ],
                "empty": "月中暫無款項請款",
            }
        ),
        encoding="utf-8",
    )
    assert run_sync(root, source, dry_run=False) == "updated"
    public = json.loads((root / "data" / "public.json").read_text(encoding="utf-8"))
    names = {row["name"] for row in public["billing"]["buyers"]}
    assert names == {"Kris", "買家乙"}
    by_buyer = {row["name"]: row["total"] for row in public["billing"]["buyers"]}
    assert by_buyer["Kris"] == 11
    assert by_buyer["買家乙"] == 22
    assert public["billingEnd"] == {"items": [], "empty": "月底暫無款項請款", "buyers": []}
    assert public["billingStart"] == {"items": [], "empty": "月初暫無款項請款", "buyers": []}


def test_load_billing_file_missing_optional_returns_empty(tmp_path: Path):
    payload, entries = load_billing_file(
        tmp_path / "billing_month_end.json",
        required=False,
        allow_empty=True,
        default_empty="月底暫無款項請款",
    )
    assert payload == {"include": [], "empty": "月底暫無款項請款"}
    assert entries == []


def test_load_billing_file_missing_required_still_fails(tmp_path: Path):
    with pytest.raises(SchemaError, match="無法讀取"):
        load_billing_file(tmp_path / "billing_groups.json")


def test_month_end_billing_is_independent_of_mid_month():
    details, items, summary = _gin_group_bundle()
    public, _images = project_publication(
        details,
        items,
        summary,
        previous=None,
        billing_ids=[{"id": GROUP_FILTER, "buyers": ["Kris", "Mita"]}],
        fetched_at="2026-11-16 16:00",
        empty_text="月中暫無款項請款",
        billing_end_ids=[GROUP_PLAIN],
        empty_end_text="月底暫無款項請款",
    )
    mid = {row["name"]: row["total"] for row in public["billing"]["buyers"]}
    assert mid == {"Kris": 604, "Mita": 604}
    assert {row["name"] for row in public["billing"]["items"]} == {details[0]["groupBuy"]["name"]}
    end = {row["name"]: row["total"] for row in public["billingEnd"]["buyers"]}
    assert end == {"Kris": 100}
    assert public["billingEnd"]["empty"] == "月底暫無款項請款"
    assert public["billingEnd"]["items"][0]["name"] == details[1]["groupBuy"]["name"]
    assert public["billingEnd"]["items"][0]["amount"] == 100
    assert "billingEnd" in public
    assert public["billing"]["empty"] == "月中暫無款項請款"


def test_month_end_billing_defaults_to_empty_when_omitted():
    details, items, summary = _gin_group_bundle()
    public, _images = project_publication(
        details,
        items,
        summary,
        previous=None,
        billing_ids=[GROUP_FILTER],
        fetched_at="2026-11-16 16:00",
        empty_text="月中暫無款項請款",
    )
    assert public["billing"]["buyers"]
    assert public["billingEnd"] == {"items": [], "empty": "月底暫無款項請款", "buyers": []}
    assert public["billingStart"] == {"items": [], "empty": "月初暫無款項請款", "buyers": []}


def test_sync_writes_month_end_billing(tmp_path: Path):
    from tests.test_sync_run import GROUP_A, GROUP_B, bundle

    source = FakeSource(*bundle())
    root = site_root(tmp_path, [GROUP_A, GROUP_B])
    (root / "sync" / "billing_groups.json").write_text(
        json.dumps({"include": [GROUP_A], "empty": "月中暫無款項請款"}),
        encoding="utf-8",
    )
    (root / "sync" / "billing_month_end.json").write_text(
        json.dumps({"include": [GROUP_B], "empty": "月底暫無款項請款"}),
        encoding="utf-8",
    )
    assert run_sync(root, source, dry_run=False) == "updated"
    public = json.loads((root / "data" / "public.json").read_text(encoding="utf-8"))
    mid = {row["name"]: row["total"] for row in public["billing"]["buyers"]}
    end = {row["name"]: row["total"] for row in public["billingEnd"]["buyers"]}
    assert mid == {"買家甲": 11}
    assert end == {"買家乙": 22}
    assert public["billing"]["empty"] == "月中暫無款項請款"
    assert public["billingEnd"]["empty"] == "月底暫無款項請款"



def test_load_billing_file_missing_start_optional_returns_empty(tmp_path: Path):
    payload, entries = load_billing_file(
        tmp_path / "billing_month_start.json",
        required=False,
        allow_empty=True,
        default_empty="月初暫無款項請款",
    )
    assert payload == {"include": [], "empty": "月初暫無款項請款"}
    assert entries == []


def test_month_start_billing_is_independent_of_mid_and_end():
    details, items, summary = _gin_group_bundle()
    public, _images = project_publication(
        details,
        items,
        summary,
        previous=None,
        billing_ids=[{"id": GROUP_FILTER, "buyers": ["Kris", "Mita"]}],
        fetched_at="2026-11-16 16:00",
        empty_text="月中暫無款項請款",
        billing_end_ids=[GROUP_PLAIN],
        empty_end_text="月底暫無款項請款",
        billing_start_ids=[GROUP_PLAIN],
        empty_start_text="月初暫無款項請款",
    )
    mid = {row["name"]: row["total"] for row in public["billing"]["buyers"]}
    assert mid == {"Kris": 604, "Mita": 604}
    end = {row["name"]: row["total"] for row in public["billingEnd"]["buyers"]}
    assert end == {"Kris": 100}
    start = {row["name"]: row["total"] for row in public["billingStart"]["buyers"]}
    assert start == {"Kris": 100}
    assert public["billingStart"]["empty"] == "月初暫無款項請款"
    assert public["billingStart"]["items"][0]["name"] == details[1]["groupBuy"]["name"]
    assert public["billingStart"]["items"][0]["amount"] == 100
    assert public["billing"]["empty"] == "月中暫無款項請款"
    assert public["billingEnd"]["empty"] == "月底暫無款項請款"


def test_month_start_billing_defaults_to_empty_when_omitted():
    details, items, summary = _gin_group_bundle()
    public, _images = project_publication(
        details,
        items,
        summary,
        previous=None,
        billing_ids=[GROUP_FILTER],
        fetched_at="2026-11-16 16:00",
        empty_text="月中暫無款項請款",
        billing_end_ids=[GROUP_PLAIN],
        empty_end_text="月底暫無款項請款",
    )
    assert public["billing"]["buyers"]
    assert public["billingEnd"]["buyers"]
    assert public["billingStart"] == {"items": [], "empty": "月初暫無款項請款", "buyers": []}


def test_sync_writes_month_start_billing(tmp_path: Path):
    from tests.test_sync_run import GROUP_A, GROUP_B, bundle

    source = FakeSource(*bundle())
    root = site_root(tmp_path, [GROUP_A, GROUP_B])
    (root / "sync" / "billing_groups.json").write_text(
        json.dumps({"include": [GROUP_A], "empty": "月中暫無款項請款"}),
        encoding="utf-8",
    )
    (root / "sync" / "billing_month_end.json").write_text(
        json.dumps({"include": [], "empty": "月底暫無款項請款"}),
        encoding="utf-8",
    )
    (root / "sync" / "billing_month_start.json").write_text(
        json.dumps({"include": [GROUP_B], "empty": "月初暫無款項請款"}),
        encoding="utf-8",
    )
    assert run_sync(root, source, dry_run=False) == "updated"
    public = json.loads((root / "data" / "public.json").read_text(encoding="utf-8"))
    mid = {row["name"]: row["total"] for row in public["billing"]["buyers"]}
    start = {row["name"]: row["total"] for row in public["billingStart"]["buyers"]}
    assert mid == {"買家甲": 11}
    assert start == {"買家乙": 22}
    assert public["billing"]["empty"] == "月中暫無款項請款"
    assert public["billingStart"]["empty"] == "月初暫無款項請款"
    assert public["billingEnd"] == {"items": [], "empty": "月底暫無款項請款", "buyers": []}


def _gin_group_bundle():
    filtered = {
        "groupBuy": {
            **base_group(GROUP_FILTER),
            "name": "BANPRESTO 測試銀魂",
            "currency": "CNY",
            "status": "arrived",
            "startedAt": "2026-04-20",
            "chargeRate": "4.87607",
        },
        "orders": [
            _order("kris", "Kris", [_item("k1", "銀时", "69", "packing"), _item("k2", "土方", "69", "packing")], False),
            _order("mita", "Mita", [_item("m1", "銀时", "69", "packing"), _item("m2", "土方", "69", "packing")], False),
            _order("fang", "小芳", [_item("f1", "土方", "69", "packing")], False),
            _order("wei", "小衛", [_item("w1", "銀时", "69"), _item("w2", "冲田", "69")], False, status="completed"),
            _order("rice", "白米", [_item("r1", "銀时", "69", "packing")], False, payments=[{"amount": "306", "paidAt": "2026-11-01", "note": "測試抵扣"}]),
            _order("self", "阿蝶", [_item("s1", "土方", "69"), _item("s2", "銀时", "69")], True, status="completed"),
        ],
        "fees": [],
        "settlement": {
            "orders": [
                _settle("kris", "604", "0", "604"),
                _settle("mita", "604", "0", "604"),
                _settle("fang", "306", "0", "306"),
                _settle("wei", "604", "0", "604"),
                _settle("rice", "306", "306", "0"),
                _settle("self", "0", "0", "0"),
            ]
        },
    }
    plain = {
        "groupBuy": {**base_group(GROUP_PLAIN), "name": "對照團", "currency": "TWD"},
        "orders": [_order("plain-kris", "Kris", [_item("p1", "對照品", "100")], False)],
        "fees": [],
        "settlement": {"orders": [_settle("plain-kris", "100", "0", "100")]},
    }
    items = {
        GROUP_FILTER: [
            flat(row["id"], GROUP_FILTER, row["name"], row["unitPrice"], "")
            | {"status": row["status"]}
            for order in filtered["orders"]
            for row in order["items"]
        ],
        GROUP_PLAIN: [flat("p1", GROUP_PLAIN, "對照品", "100", "")],
    }
    summary = [
        {"name": "Kris", "charge": "704", "paidSum": "0", "remaining": "704"},
        {"name": "Mita", "charge": "604", "paidSum": "0", "remaining": "604"},
        {"name": "小芳", "charge": "306", "paidSum": "0", "remaining": "306"},
        {"name": "小衛", "charge": "604", "paidSum": "0", "remaining": "604"},
        {"name": "白米", "charge": "306", "paidSum": "306", "remaining": "0"},
        {"name": "阿蝶", "charge": "0", "paidSum": "0", "remaining": "0", "isSelfOnly": True},
    ]
    return [filtered, plain], items, summary


def _item(item_id, name, price, status="ordered"):
    row = item(item_id, name, price, "")
    row["status"] = status
    return row


def _order(order_id, buyer, items, is_self, status=None, payments=None):
    if status:
        for row in items:
            row["status"] = status
    return {
        "id": order_id,
        "buyerName": buyer,
        "isSelf": is_self,
        "items": items,
        "payments": payments or [],
    }


def _settle(order_id, charge, paid, remaining):
    return {
        "orderId": order_id,
        "goodsCharge": charge,
        "feeCharge": "0",
        "charge": charge,
        "paidSum": paid,
        "remaining": remaining,
    }
