#!/usr/bin/env python3
"""tsunagu-mcp: MCP server for Tsunagu integrated municipality data (unofficial).

Reads data/index.json + data/pref_XX.jsonl placed next to this file.
Standard library only. Speaks MCP over stdio (newline-delimited JSON-RPC).
"""
import json
import os
import sys

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
NOTICE = "非公式の個人制作データです。公式発表として表示せず、最新の一次情報を確認してください。"

_index = None
_cache = {}


def load_index():
    global _index
    if _index is None:
        with open(os.path.join(BASE, "index.json"), encoding="utf-8") as f:
            _index = json.load(f)
    return _index


def load_pref(pref):
    if pref not in _cache:
        recs = {}
        path = os.path.join(BASE, f"pref_{pref}.jsonl")
        with open(path, encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                recs[d["gov_code"]] = d
        _cache[pref] = recs
    return _cache[pref]


def find_record(code):
    idx = load_index()
    for item in idx["items"]:
        if item["code"] == code or item["lg"] == code:
            return load_pref(item["pref"]).get(item["code"])
    return None


TOOLS = [
    {
        "name": "search_municipalities",
        "description": "自治体名（漢字・かな）や都道府県名で自治体を検索し、自治体コードと名前を返す。"
                       "【非公式データ】本サーバーのデータは個人制作の非公式データです。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "検索文字列（例: 太田、横浜）"},
                "limit": {"type": "integer", "default": 20},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_municipality",
        "description": "自治体コード（5桁の団体コード、または6桁コード）を指定して1自治体分のデータ（人口・面積・インフラ・産業・土地自然・社会の公的統計由来指標と、支援制度の有無・条件）を返す。支援制度は変わりやすいため、返す際は各項目の確認日（reference_date）と公式ページでの確認を必ず添えること。"
                       "【非公式データ】個人制作の非公式データです。公式発表として表示せず、一次情報を確認してください。",
        "inputSchema": {
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "自治体コード（例: 10205）"},
                "layers": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "取得する層の絞り込み（任意）",
                },
            },
            "required": ["code"],
        },
    },
    {
        "name": "describe_dataset",
        "description": "このデータセットの説明（収録範囲・層構成・出典とクレジット・欠損の扱い・検証水準）を返す。"
                       "【非公式データ】個人制作の非公式データです。",
        "inputSchema": {"type": "object", "properties": {}},
    },
]

DATASET_INFO = {
    "name": "ツナグ統合データ（公開版 v1）",
    "unofficial": True,
    "_notice": NOTICE,
    "municipalities": 1741,
    "generated_at": "2026-12-27",
    "scope": "公的統計由来の層と、自治体公式資料から個別確認した支援層（support03）を収録。統計層（stats02）・法令参照（legal）・手続きB（procedure_b）は出典整備中のため含まない。",
    "layers": {
        "base01": "基礎・人口（全国共通項目のみ）",
        "infrastructure_F1": "インフラ（普及・担い手・古さ・維持費）",
        "industry_workplace_I1": "産業・事業所ベース（事業所数・従業者数）",
        "industry_money_I1b": "産業・金額（製造品出荷額等）",
        "industry_resident_I2": "産業・常住ベース就業者",
        "land_nature_N1": "土地と自然（土地利用・標高・気候等）",
        "society_S1": "社会（地域社会・文化・歴史の基礎指標）",
        "support03": "支援制度（子育て・医療費助成・住宅・移住等の有無と条件。確認日つき）",
    },
    "sources_and_credits": [
        "総務省統計局「国勢調査」「経済センサス」等（政府統計の総合窓口 e-Stat）",
        "このサービスは、政府統計の総合窓口(e-Stat)および総務省統計局「統計ダッシュボード」のAPI機能を使用していますが、サービスの内容は国によって保証されたものではありません。",
        "「国土数値情報（土地利用細分メッシュ・標高傾斜度・平年値メッシュ・鉄道・バス停留所・行政区域）」（国土交通省）をもとに、自治体単位への空間集計・加工を行って作成しています（原典に気象庁「メッシュ平年値2020」を含みます）。データの利用は公共データ利用規約（第1.0版）に従います。",
        "国土地理院「全国都道府県市区町村別面積調」",
        "支援層（support03）は各自治体の公式資料を個別に確認して収集した事実データ（制度の有無・対象・金額等）です。文章の転載は含みません。",
        "その他、各層の指標ごとに source（出典）と reference_date（時点）を保持しています（層単位の出典のみの指標を除く）。",
    ],
    "verification": {
        "infrastructure_F1": "検証済み（VERIFIED）。要確認（NEEDS_REVIEW）の値は公開版から除外済み",
        "industry_workplace_I1": "台帳で検証。要確認の産業区分は公開版から除外済み",
        "industry_money_I1b": "台帳で検証済み",
        "industry_resident_I2": "台帳で検証済み",
        "land_nature_N1": "検証済み（VERIFIED）。要確認（NEEDS_REVIEW）の値は公開版から除外済み",
        "society_S1": "検証済み／一次資料確認済み",
        "base01": "公的統計（国勢調査・面積調）由来の全国共通項目のみ収録",
        "support03": "自治体公式資料の個別確認。要確認と判定した項目（長文・連絡先入り等）は公開版から除外済み",
    },
    "missing_values": "空欄は0ではありません。欠損は6区分（未取得／公表なし／該当なし／計数不詳／秘匿／計数なし）で区別しています。一部指標に算出値・換算値を含みます（各指標の注記を確認してください）。",
    "data_license": "データは各元データの利用規約に従います（DATA_LICENSE.md 参照）。プログラムコードのみ MIT License です。",
}


def tool_search(args):
    q = args.get("query", "")
    limit = int(args.get("limit", 20))
    idx = load_index()
    hits = [
        {"code": it["code"], "prefecture": it["pref_name"], "name": it["name"]}
        for it in idx["items"]
        if q in it["name"] or q in it["pref_name"]
    ]
    return {"count": len(hits), "results": hits[:limit], "_notice": NOTICE}


SUPPORT_NOTICE = "支援制度は年度や予算で変わります。最新の条件は必ず自治体公式ページで確認してください。各項目の reference_date が確認日です。"


def tool_get(args):
    rec = find_record(str(args.get("code", "")))
    if rec is None:
        return {"error": "municipality not found", "_notice": NOTICE}
    layers = args.get("layers")
    if layers:
        rec = dict(rec)
        rec["layers"] = {k: v for k, v in rec["layers"].items() if k in layers}
    rec = dict(rec)
    rec["_notice"] = NOTICE
    sup = rec.get("layers", {}).get("support03")
    if sup:
        rec["_support_notice"] = SUPPORT_NOTICE
        dates = [
            str(v.get("reference_date", ""))[:10]
            for v in sup.get("indicators", {}).values()
            if isinstance(v, dict) and v.get("reference_date")
        ]
        if dates and min(dates) < "2025-12-27":
            rec["_support_stale"] = "確認日から1年を超えた項目を含みます（要再確認）"
    return rec


def tool_describe(args):
    return DATASET_INFO


HANDLERS = {
    "search_municipalities": tool_search,
    "get_municipality": tool_get,
    "describe_dataset": tool_describe,
}


def handle(msg):
    method = msg.get("method", "")
    mid = msg.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "tsunagu-mcp", "version": "1.0.0"},
        }}
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = msg.get("params", {})
        fn = HANDLERS.get(params.get("name"))
        if fn is None:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "unknown tool"}}
        try:
            result = fn(params.get("arguments", {}))
            return {"jsonrpc": "2.0", "id": mid, "result": {
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
            }}
        except Exception as e:
            return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32603, "message": str(e)}}
    if mid is not None:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": "method not found"}}
    return None


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
