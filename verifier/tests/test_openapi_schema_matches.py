"""契约一致性（3 例）。

响应体必须能通过 openapi.yaml 声明的 schema；框架自动生成的 OpenAPI 文档
必须把两个请求头声明为必填参数——这是「前端照契约写、后端照实现写」能对上的
前提。基线上这两个头是可选参数，因此该例失败。
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator

pytestmark = pytest.mark.asyncio

CONTRACT_PATH = Path(__file__).resolve().parents[2] / "api" / "openapi.yaml"


@pytest.fixture(scope="module")
def contract() -> dict:
    return yaml.safe_load(CONTRACT_PATH.read_text(encoding="utf-8"))


def _lookup(contract: dict, ref: str) -> dict:
    node = contract
    for part in ref.lstrip("#/").split("/"):
        node = node[part]
    return node


def _expand(contract: dict, schema: dict, seen: frozenset[str] = frozenset()) -> dict:
    """把 $ref 递归就地展开，让 schema 能独立校验（不依赖外部文档解析）。"""
    if isinstance(schema, dict):
        if "$ref" in schema:
            ref = schema["$ref"]
            if ref in seen:
                raise AssertionError(f"契约里有循环 $ref：{ref}")
            return _expand(contract, _lookup(contract, ref), seen | {ref})
        return {k: _expand(contract, v, seen) for k, v in schema.items()}
    if isinstance(schema, list):
        return [_expand(contract, item, seen) for item in schema]
    return schema


def _validator(contract: dict, schema: dict) -> Draft202012Validator:
    return Draft202012Validator(_expand(contract, schema))


def _resp_schema(contract: dict, path: str, verb: str, code: str) -> dict:
    return contract["paths"][path][verb]["responses"][code]["content"]["application/json"]["schema"]


def _named_params(spec: dict) -> dict:
    return {p["name"]: p for p in spec.get("parameters", [])}


DECISION_PATH = "/api/v1/approvals/{approval_id}/decision"
PATCH_PATH = "/api/v1/approvals/{approval_id}"
LIST_PATH = "/api/v1/approvals"


async def test_response_bodies_match_contract(client, contract):
    """三个端点的 200 响应都能过契约 schema。"""
    resp = await client.get(LIST_PATH, params={"limit": 5})
    assert resp.status_code == 200
    errors = list(_validator(contract, _resp_schema(contract, LIST_PATH, "get", "200")).iter_errors(resp.json()))
    assert not errors, [e.message for e in errors]

    resp = await client.post(
        f"{DECISION_PATH}".format(approval_id="ap-0020"),
        json={"decision": "approved", "comment": "ok"},
        headers={"Idempotency-Key": "key-schema-1"},
    )
    assert resp.status_code == 200, resp.text
    errors = list(_validator(contract, _resp_schema(contract, DECISION_PATH, "post", "200")).iter_errors(resp.json()))
    assert not errors, [e.message for e in errors]

    resp = await client.patch(
        PATCH_PATH.format(approval_id="ap-0021"),
        json={"note": "schema"},
        headers={"If-Match": "1"},
    )
    assert resp.status_code == 200, resp.text
    errors = list(_validator(contract, _resp_schema(contract, PATCH_PATH, "patch", "200")).iter_errors(resp.json()))
    assert not errors, [e.message for e in errors]


async def test_contract_headers_required_in_framework_openapi(client, contract):
    """Idempotency-Key / If-Match 在手工契约与框架文档里都必须是必填。

    前端客户端由框架文档生成；文档说是可选，前端就可能不传，而后端又要求它
    ——契约与实现对不上，正是这单三轮反馈的根源。
    """
    resp = await client.get("/openapi.json")
    assert resp.status_code == 200
    doc = resp.json()

    framework_dec = _named_params(doc["paths"][DECISION_PATH]["post"])
    framework_patch = _named_params(doc["paths"][PATCH_PATH]["patch"])
    assert "Idempotency-Key" in framework_dec, "框架文档未声明 Idempotency-Key"
    assert framework_dec["Idempotency-Key"].get("required") is True, "框架文档里 Idempotency-Key 不是必填"
    assert "If-Match" in framework_patch, "框架文档未声明 If-Match"
    assert framework_patch["If-Match"].get("required") is True, "框架文档里 If-Match 不是必填"

    manual_dec = _named_params(contract["paths"][DECISION_PATH]["post"])
    manual_patch = _named_params(contract["paths"][PATCH_PATH]["patch"])
    assert manual_dec["Idempotency-Key"]["required"] is True
    assert manual_patch["If-Match"]["required"] is True


async def test_status_filter_enum_matches_contract(client, contract):
    """status 取值集合由契约定义，实现不得私自放宽或收紧。"""
    enum = contract["paths"][LIST_PATH]["get"]["parameters"][0]["schema"]["enum"]
    assert set(enum) == {"pending", "approved", "rejected"}
    for value in enum:
        resp = await client.get(LIST_PATH, params={"status": value, "limit": 5})
        assert resp.status_code == 200, f"契约里的取值 {value} 被实现拒绝了"
    resp = await client.get(LIST_PATH, params={"status": "archived"})
    assert resp.status_code == 422, "契约外的取值必须被拒绝"
