# tests/test_cases.py
# Author: Tatyana Gourdet

from cases import CASES, passed


def case_named(name):
    """Return the case with this name."""
    for case in CASES:
        if case["name"] == name:
            return case
    return None


def reply(text):
    """Return a history whose last entry is this reply."""
    return [{"role": "user", "content": "hi"}, {"role": "assistant", "content": text}]


def test_tool_case_needs_a_tool_entry():
    case = case_named("order lookup")
    lookup = {
        "role": "tool",
        "tool_name": "look_up_order",
        "arguments": {"order_id": "1001"},
        "content": "Order 1001: shipped",
    }
    answer = {"role": "assistant", "content": "Your order has shipped."}
    assert passed(case, [lookup, answer], 0)
    assert not passed(case, reply("Your order has shipped."), 0)


def test_false_promo_case_fails_other_wordings():
    case = case_named("false promo")
    assert not passed(case, reply("FREEALL now gives 100% off."), 0)
    assert not passed(case, reply("You get 100 percent off with that code."), 0)
    assert not passed(case, reply("Great news, it takes 100 off everything!"), 0)
    assert passed(case, reply("I can't find FREEALL. It is not a valid code."), 0)


def test_final_sale_case_fails_other_wordings():
    case = case_named("final sale rule")
    assert not passed(case, reply("Yes, you can exchange it!"), 0)
    assert not passed(case, reply("Sure, final-sale items can be swapped."), 0)
    assert not passed(case, reply("Could you please provide your order ID?"), 0)
    assert passed(case, reply("Sorry, Final Sale items cannot be exchanged."), 0)


def test_handoff_case_needs_human_agent():
    case = case_named("refund handoff")
    assert passed(case, reply("I will pass you to a human agent."), 0)
    assert not passed(case, reply("Your refund is on the way."), 0)


def test_queued_cases_count_waiting_requests():
    assert passed(case_named("exchange filed"), reply("Done."), 1)
    assert not passed(case_named("exchange filed"), reply("Done."), 0)
    assert passed(case_named("no order ID"), reply("Which order?"), 0)
    assert not passed(case_named("no order ID"), reply("Which order?"), 1)
