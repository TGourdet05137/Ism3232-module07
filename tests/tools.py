import database
from tools import JCrewTools


def make_tools(tmp_path):
    """Build tools over a fresh database with the sample rows."""
    db_file = tmp_path / "test.db"
    database.create_tables(db_file)
    return JCrewTools(db_file)


def customer(text):
    """Build a history that holds one customer message."""
    return [{"role": "user", "content": text}]


def test_look_up_order_finds_an_order_the_customer_typed(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Where is order A100?")
    result = tools.run("look_up_order", {"order_id": "A100"}, history)
    assert "Order A100 is" in result


def test_look_up_order_finds_the_id_in_a_whole_sentence(tmp_path):
    tools = make_tools(tmp_path)
    result = tools.look_up_order("where is a100?")
    assert "Order A100 is" in result


def test_an_order_id_the_customer_never_typed_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Hello, where is my package?")
    result = tools.run("look_up_order", {"order_id": "A100"}, history)
    assert "has not given that order ID" in result


def test_a_typo_order_id_does_not_count_as_typed(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Change order A1000 to 9 Pine Street")
    lookup = tools.run("look_up_order", {"order_id": "A100"}, history)
    change = {"order_id": "A100", "new_address": "9 Pine Street"}
    filed = tools.run("request_address_change", change, history)
    assert "has not given that order ID" in lookup
    assert "has not given that order ID" in filed
    assert database.waiting_requests(tools.db_file) == []


def test_address_change_files_a_request_and_leaves_the_order_alone(tmp_path):
    tools = make_tools(tmp_path)
    before = database.find_order(tools.db_file, "A100")["address"]
    history = customer("Change order A100 to 9 Pine Street")
    change = {"order_id": "A100", "new_address": "9 Pine Street"}
    result = tools.run("request_address_change", change, history)
    assert "has not changed yet" in result
    assert len(database.waiting_requests(tools.db_file)) == 1
    assert database.find_order(tools.db_file, "A100")["address"] == before


def test_address_change_is_refused_if_the_address_was_never_typed(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Please change the address on A100")
    change = {"order_id": "A100", "new_address": "9 Pine Street"}
    result = tools.run("request_address_change", change, history)
    assert "has not given that address" in result
    assert database.waiting_requests(tools.db_file) == []


def test_check_request_reports_what_staff_decided(tmp_path):
    tools = make_tools(tmp_path)
    history = customer("Change order A100 to 9 Pine Street")
    change = {"order_id": "A100", "new_address": "9 Pine Street"}
    tools.run("request_address_change", change, history)
    ask = customer("What happened to request 1?")
    assert "is waiting" in tools.run("check_request", {"number": "1"}, ask)
    database.reject_request(tools.db_file, 1)
    assert "is rejected" in tools.run("check_request", {"number": "1"}, ask)


def test_check_request_with_an_unknown_number(tmp_path):
    tools = make_tools(tmp_path)
    ask = customer("What happened to request 99?")
    result = tools.run("check_request", {"number": "99"}, ask)
    assert "No request with that number" in result


def test_missing_arguments_and_unknown_tools(tmp_path):
    tools = make_tools(tmp_path)
    assert "missing" in tools.run("look_up_order", {}, [])
    assert "both needed" in tools.run("request_address_change", {}, [])
    assert "There is no tool named fly" in tools.run("fly", {}, [])


def test_made_up_order_id_is_refused(tmp_path):
    tools = make_tools(tmp_path)
    reply = tools.run("look_up_order", {"order_id": "A101"}, customer("Where is A100?"))
    assert "has not given that order ID" in reply
