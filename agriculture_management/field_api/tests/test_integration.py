# Copyright (c) 2026, Jafar Sidik and contributors
# For license information, please see license.txt

import unittest

from agriculture_management.agriculture_integration.engine import idempotency_key
from agriculture_management.agriculture_integration.mapping import (
    apply_field_mapping,
    find_item_code,
    parse_json,
    safe_get,
    transform,
)


class TestIntegrationMapping(unittest.TestCase):
    def test_transform_rules(self):
        self.assertEqual(transform("abc", "Uppercase"), "ABC")
        self.assertEqual(transform("ABC", "Lowercase"), "abc")
        self.assertEqual(transform("7", "Int"), 7)
        self.assertEqual(transform(3.4, "Float"), 3.4)
        self.assertEqual(transform(None, "String"), "")
        self.assertEqual(transform("x", "None"), "x")
        self.assertEqual(transform("bad", "Int"), "bad")

    def test_parse_json(self):
        self.assertEqual(parse_json('{"a": 1}'), {"a": 1})
        self.assertEqual(parse_json("not json"), {})
        self.assertEqual(parse_json(None), {})

    def test_apply_field_mapping_with_child_and_defaults(self):
        class Row:
            def __init__(self, source_field, target_field, transformation_rule="None", mandatory=0, default_value=None):
                self.source_field = source_field
                self.target_field = target_field
                self.transformation_rule = transformation_rule
                self.mandatory = mandatory
                self.default_value = default_value

        class Doc:
            supplier = "SUP-1"
            po_lines = [{"input_item": "IN-1"}]

            def get(self, key):
                return getattr(self, key, None)

        class Config:
            field_mapping = [
                Row("supplier", "supplier", "Uppercase"),
                Row("missing_field", "warehouse", "None", 0, "WH-DEFAULT"),
                Row("po_lines.input_item", "first_item"),
            ]

        mapped = apply_field_mapping(Config(), Doc())
        self.assertEqual(mapped["supplier"], "SUP-1")
        self.assertEqual(mapped["warehouse"], "WH-DEFAULT")
        self.assertEqual(mapped["first_item"], "IN-1")


class TestIdempotency(unittest.TestCase):
    def test_key_is_stable_and_unique(self):
        a = idempotency_key("R1", "Farm Purchase Order", "PO-1", "Create")
        b = idempotency_key("R1", "Farm Purchase Order", "PO-1", "Create")
        c = idempotency_key("R1", "Farm Purchase Order", "PO-2", "Create")
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(len(a), 40)

    def test_key_includes_configuration(self):
        # Two rules on the same source document must not collide.
        a = idempotency_key("R1", "Farm Sales Order", "SO-1", "Create")
        b = idempotency_key("R2", "Farm Sales Order", "SO-1", "Create")
        self.assertNotEqual(a, b)


class TestSafeGet(unittest.TestCase):
    def test_dict_and_object_and_none(self):
        self.assertIsNone(safe_get({}, "missing"))
        self.assertEqual(safe_get({"a": 1}, "a"), 1)
        self.assertEqual(safe_get({}, "missing", "d"), "d")

        class Obj:
            pass

        self.assertEqual(safe_get(Obj(), "missing", "d"), "d")
        self.assertEqual(safe_get(None, "x", 5), 5)


class TestFindItemCode(unittest.TestCase):
    ITEMS = [
        {"name": "IT-1", "item_code": "NPK", "item_name": "Pupuk NPK"},
        {"name": "IT-2", "item_code": "SEMANGKA", "item_name": "Semangka"},
    ]

    def test_match_by_code(self):
        self.assertEqual(find_item_code("npk", "", self.ITEMS), "IT-1")

    def test_match_by_name(self):
        self.assertEqual(find_item_code("", "semangka", self.ITEMS), "IT-2")

    def test_no_match(self):
        self.assertIsNone(find_item_code("x", "y", self.ITEMS))

    def test_code_preferred_over_name(self):
        items = [
            {"name": "A", "item_code": "C1", "item_name": "Shared"},
            {"name": "B", "item_code": "C2", "item_name": "C1"},
        ]
        self.assertEqual(find_item_code("C1", "Shared", items), "A")